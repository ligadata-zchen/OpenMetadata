#  Copyright 2026 Collate
#  Licensed under the Collate Community License, Version 1.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#  https://github.com/open-metadata/OpenMetadata/blob/main/ingestion/LICENSE
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#  Copied from ligameta-poc/bsllineage/bsllineage/lineage.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Pass 2: walk pipelines and produce column lineage.

Model: every stage is a table whose columns are the attributes that stage
defines.  A stage receives the attributes "in flight" from its DAG
predecessors, each statement may add/rename/drop attributes, and a destination
stage writes whatever is in flight (or an explicit `send` list) into the
destination's columns.  Lineage edges always point source -> derived.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence

from metadata.generated.antlr.liga.bsl.DIDSLParser import DIDSLParser as P
from .definitions import DefinitionResult, PendingPipeline
from .exprs import Ref, collect_refs, find_selects, select_parts
from .model import (KIND_CACHE, KIND_DESTINATION, KIND_ENTITY, KIND_ENTITY_TABLE,
                    KIND_ORIGIN, KIND_PIPELINE, KIND_SCHEMA, KIND_SEGMENT,
                    KIND_STAGE, KIND_SYSTEM, Catalog, Column, ColumnEdge,
                    ColumnRef, Location, Table)
from .parse import alias_of, loc, plain_name as _plain_name, text_of, unquote

SYSTEM_TABLE = "_sys"


@dataclass
class FlowEntry:
    """One attribute currently in flight, and where it came from."""
    name: str
    refs: List[ColumnRef] = field(default_factory=list)
    obj_table: Optional[str] = None     # set when bound to a cache/entity object
    local: bool = False                 # `local`/`temp`: not visible downstream

    def copy(self) -> "FlowEntry":
        return FlowEntry(self.name, list(self.refs), self.obj_table, self.local)


Flow = Dict[str, FlowEntry]


@dataclass
class StageInfo:
    name: str
    kind: str                            # origins | compute | destination
    ctx: object
    location: Optional[Location]
    origins: List[str] = field(default_factory=list)
    branch_targets: List[str] = field(default_factory=list)
    table: Optional[Table] = None
    flow_out: Flow = field(default_factory=dict)


def analyse_pipelines(catalog: Catalog, defs: DefinitionResult) -> None:
    segments = {}
    for pending in defs.segments:
        seg = SegmentAnalyzer(catalog, pending).run()
        segments[seg.name.lower()] = seg
    for pending in defs.pipelines:
        PipelineAnalyzer(catalog, pending, segments).run()
    analyse_bsl_statements(catalog, defs)


def analyse_bsl_statements(catalog: Catalog, defs: DefinitionResult) -> None:
    """BSL's two top-level data-movement statements (no pipeline involved)."""
    for pending in defs.entity_updates:
        BslStatementAnalyzer(catalog, pending).entity_update()
    for pending in defs.cache_populates:
        BslStatementAnalyzer(catalog, pending).cache_populate()
    resolve_destination_selects(catalog)


def resolve_destination_selects(catalog: Catalog) -> None:
    """BSL: `define hdfs destination D as select a, b from entity E ... end`.

    The DI DSL form of a destination select has no `from`: the destination is
    fed by a pipeline stage, and send_to_destination() resolves it against what
    is in flight.  BSL names the source entity on the destination itself and has
    no pipeline, so nothing else would ever link the two.
    """
    for dest in catalog.tables_of(KIND_DESTINATION):
        source_name = dest.properties.get("_fromTable")
        select_ctx = dest.properties.get("_selectCtx")
        if not source_name or select_ctx is None:
            continue
        source = _table_by_fqn(catalog, source_name)
        if source is None:
            catalog.add_diagnostic(
                "warning",
                f"destination '{dest.fqn}' selects from unknown '{source_name}'",
                dest.location)
            continue
        for e in select_ctx.exprAsID():
            name = alias_of(e) or _plain_name(text_of(e.anyExpression()))
            if not name:
                continue
            col = dest.column(name) or dest.add_column(
                Column(name=name, location=dest.location))
            target = ColumnRef(dest.key, col.name)
            for ref in collect_refs(e.anyExpression(), skip_selects=False):
                name = ref.tail or ref.head
                owner, src_col = source, source.column(name)
                if src_col is None and source.kind == KIND_ENTITY_TABLE:
                    # a `table attribute` row carries its entity's identity
                    # columns (primary key, partition key), so a destination may
                    # select those even though the sub-table does not declare them
                    parent = catalog.table(source.parent) if source.parent else None
                    if parent is not None and parent.column(name) is not None:
                        owner, src_col = parent, parent.column(name)
                if src_col is None:
                    continue
                catalog.add_edge(ColumnEdge(
                    ColumnRef(owner.key, src_col.name), target,
                    op="destSelect", location=dest.location,
                    expr=_flat(text_of(e.anyExpression()))))


def _table_by_fqn(catalog: Catalog, fqn: str):
    """Resolve a fully qualified DSL name, preferring the table-like kinds.

    An entity sub-table is named `<Entity>.<Table>`, so its trailing component
    is not its name and Catalog.find_table cannot match it.
    """
    want = fqn.lower()
    for kind in (KIND_ENTITY_TABLE, KIND_ENTITY, KIND_CACHE, KIND_SCHEMA):
        for t in catalog.tables_of(kind):
            if t.fqn.lower() == want:
                return t
    return None


# ---------------------------------------------------------------- helpers

class _Analyzer:
    """Shared attribute resolution + statement handling."""

    def __init__(self, catalog: Catalog, package: str, filename: str):
        self.catalog = catalog
        self.package = package
        self.file = filename
        self.pipeline_name: Optional[str] = None

    # -- tables ---------------------------------------------------------
    def system_table(self) -> Table:
        return self.catalog.add_table(
            Table(name=SYSTEM_TABLE, kind=KIND_SYSTEM, package=""))

    def _named_table(self, name: str, kinds: Sequence[str]) -> Optional[Table]:
        for kind in kinds:
            hit = self.catalog.find_table(name, kind, self.package)
            if hit is not None:
                return hit
        return None

    # -- resolution -----------------------------------------------------
    def resolve(self, ref: Ref, flow: Flow, warn: bool = True) -> List[ColumnRef]:
        """Map a name used in an expression onto catalog columns."""
        name = ref.name
        if name.startswith("_sys_"):
            sys_tbl = self.system_table()
            col = sys_tbl.add_column(Column(name=name, description="system attribute"))
            return [ColumnRef(sys_tbl.key, col.name)]
        if name.startswith("$$"):
            return []                           # environment key, not a column
        head, tail = ref.head, ref.tail
        if tail is None:
            entry = flow.get(head.lower())
            if entry is not None:
                return list(entry.refs)
            if self._named_table(head, (KIND_CACHE, KIND_ENTITY)) is not None:
                return []                       # `x IN SomeCache`: table, not column
            if warn:
                self.catalog.add_diagnostic(
                    "warning", f"unresolved attribute '{name}'", ref.location)
            return []
        # dotted: object attribute, or a fully qualified function/class - ignore those
        entry = flow.get(head.lower())
        if entry is not None and entry.obj_table:
            table = self.catalog.table(entry.obj_table)
            col = table.column(tail) if table else None
            if col is not None:
                return [ColumnRef(table.key, col.name)]
            return []
        table = self._named_table(head, (KIND_CACHE, KIND_ENTITY))
        if table is not None:
            col = table.column(tail)
            if col is not None:
                return [ColumnRef(table.key, col.name)]
        return []

    def resolve_expr(self, ctx, flow: Flow, warn: bool = True) -> List[ColumnRef]:
        """Every column an expression reads, including nested cache selects."""
        out: List[ColumnRef] = []
        for ref in collect_refs(ctx, self.file):
            out.extend(self.resolve(ref, flow, warn))
        for sel in find_selects(ctx):
            out.extend(self.resolve_select(sel, flow))
        return _dedup(out)

    def resolve_select(self, sel, flow: Flow) -> List[ColumnRef]:
        """`select <cols> from <cache> where <cond>` reads cache and local columns."""
        parts = select_parts(sel)
        if not parts:
            return []
        source = parts.get("source")
        table = self._named_table(source, (KIND_CACHE, KIND_ENTITY)) if source else None
        out: List[ColumnRef] = []
        if table is not None:
            for proj in parts["projections"]:
                for ref in collect_refs(proj, self.file):
                    col = table.column(ref.head) if ref.tail is None else table.column(ref.tail)
                    if col is not None:
                        out.append(ColumnRef(table.key, col.name))
                    else:
                        # names the cache does not have come from the pipeline,
                        # e.g. `select (profit/Quantity)/baseCost from Cache`
                        out.extend(self.resolve(ref, flow, warn=False))
            if parts["filter"] is not None:
                for ref in collect_refs(parts["filter"], self.file):
                    col = table.column(ref.name)
                    if col is not None:
                        out.append(ColumnRef(table.key, col.name))
                    else:
                        out.extend(self.resolve(ref, flow, warn=False))
        else:
            for proj in parts["projections"]:
                out.extend(self.resolve_expr(proj, flow, warn=False))
            if parts["filter"] is not None:
                out.extend(self.resolve_expr(parts["filter"], flow, warn=False))
        return _dedup(out)

    # -- defining attributes --------------------------------------------
    def define(self, table: Table, flow: Flow, name: str, sources: Iterable[ColumnRef],
               op: str, location: Optional[Location], data_type: Optional[str] = None,
               local: bool = False, stage: Optional[str] = None) -> ColumnRef:
        col = table.add_column(Column(name=name, data_type=data_type,
                                      location=location, local=local))
        if data_type and not col.data_type:
            col.data_type = data_type
        col.local = col.local or local
        target = ColumnRef(table.key, col.name)
        for src in _dedup(list(sources)):
            self.catalog.add_edge(ColumnEdge(src, target, pipeline=self.pipeline_name,
                                             stage=stage, op=op, location=location))
        flow[name.lower()] = FlowEntry(col.name, [target], local=local)
        return target

    # -- statements ------------------------------------------------------
    def run_stmts(self, stmts: Iterable, table: Table, flow: Flow,
                  stage: Optional[str] = None) -> None:
        for stmt in stmts:
            self.run_stmt(stmt, table, flow, stage)

    def run_stmt(self, stmt, table: Table, flow: Flow, stage: Optional[str]) -> None:
        if stmt is None:
            return
        handlers = (
            ("varAssignStmt", self._assign),
            ("selectStgStmt", self._select_stmt),
            ("splitStmt", self._split),
            ("jsonExtractStmt", self._json_extract),
            ("renameAttribStmt", self._rename),
            ("removeAttribStmt", self._remove),
            ("convertTypeStmt", self._convert),
            ("validateStmt", self._validate),
            ("processStmt", self._process),
            ("entityCreateOrSelectStmt", self._entity_create_or_select),
            ("entityCreateOrUpdStmt", self._entity_update),
            ("sendMsgStmt", self._send),
            ("ifStgStmt", self._if),
            ("caseStgStmt", self._case),
            ("loopStgStmt", self._loop),
            ("logicalKeysSCD2Stmt", self._scd_meta),
            ("trackingFldsSCD2Stmt", self._scd_meta),
            ("fldsToDetectChangesSCD2Stmt", self._scd_meta),
        )
        for attr, handler in handlers:
            getter = getattr(stmt, attr, None)
            if getter is None:
                continue
            sub = getter()
            if sub is not None:
                handler(sub, table, flow, stage)
                return

    # -- individual statement kinds --------------------------------------
    def _assign(self, ctx, table: Table, flow: Flow, stage) -> None:
        local = ctx.LOCAL() is not None or ctx.TEMP() is not None
        expr = ctx.assignmentExpr()
        rslt = expr.assignmentExprRslt()
        # BSL moved `select ...` out of exprRslt and onto the assignment itself
        body = rslt.exprRslt() or rslt.entitySelectExpr()
        targets = [s.getText() for s in expr.scopedIdentifier()]
        accumulating = (rslt.INCRAssign() or rslt.DECRAssign()
                        or rslt.MULTIPLYAssign() or rslt.DIVIDEAssign()) is not None

        sources, obj_table = self._value_sources(body, flow)
        for target in targets:
            location = loc(expr, self.file)
            srcs = list(sources)
            if accumulating:
                prev = flow.get(target.lower())
                if prev is not None:
                    srcs.extend(prev.refs)
            if "." in target:
                self._assign_dotted(target, srcs, flow, location, stage)
                continue
            ref = self.define(table, flow, target, srcs, "assign", location,
                              local=local, stage=stage)
            if obj_table:
                flow[target.lower()] = FlowEntry(target, [ref], obj_table=obj_table,
                                                 local=local)

    def _assign_dotted(self, target: str, sources: List[ColumnRef], flow: Flow,
                       location, stage) -> None:
        """`obj.attr = expr` - writes into a cache/entity object held in flight."""
        head, tail = target.split(".", 1)
        entry = flow.get(head.lower())
        obj = self.catalog.table(entry.obj_table) if entry and entry.obj_table else None
        if obj is None:
            obj = self._named_table(head, (KIND_ENTITY, KIND_CACHE))
        if obj is None:
            self.catalog.add_diagnostic(
                "warning", f"cannot resolve assignment target '{target}'", location)
            return
        col = obj.add_column(Column(name=tail, location=location))
        tgt = ColumnRef(obj.key, col.name)
        for src in _dedup(sources):
            self.catalog.add_edge(ColumnEdge(src, tgt, pipeline=self.pipeline_name,
                                             stage=stage, op="assign", location=location))

    def _value_sources(self, body, flow: Flow):
        """Sources of an `exprRslt`, plus the object table when it is a cache object."""
        if body is None:
            return [], None
        js = body.jsonSingleAttrib() if hasattr(body, "jsonSingleAttrib") else None
        if js is not None:
            return self._json_source(js, flow), None
        sel = body.simpleSelect() if hasattr(body, "simpleSelect") else None
        if sel is None and isinstance(body, P.EntitySelectExprContext):
            sel = body.simpleSelect()
        if sel is not None:
            parts = select_parts(sel)
            sources = self.resolve_select(sel, flow)
            if parts.get("cache_object"):
                table = self._named_table(parts.get("source") or "",
                                          (KIND_CACHE, KIND_ENTITY))
                return sources, (table.key if table else None)
            return sources, None
        return self.resolve_expr(body, flow), None

    def _json_source(self, js, flow: Flow) -> List[ColumnRef]:
        """`json attribute:int @attr/path` reads the attribute named after the @."""
        sid = js.SysIdentifier()
        if sid is None:
            return []
        return self.resolve(Ref(sid.getText()[1:], loc(js, self.file)), flow)

    def _select_stmt(self, ctx, table: Table, flow: Flow, stage) -> None:
        sel = ctx.simpleSelectExprAsIDs()
        sources = self.resolve_select(sel, flow)
        for e in sel.exprAsIDs().exprAsID():
            name = alias_of(e) or _plain_name(text_of(e.anyExpression()))
            if name:
                self.define(table, flow, name, sources, "select", loc(e, self.file),
                            stage=stage)

    def _split(self, ctx, table: Table, flow: Flow, stage) -> None:
        sources = self.resolve_expr(ctx.expression(), flow)
        for sid in ctx.splitIdList().splitId():
            dtype = text_of(sid.baseType()) if sid.baseType() else None
            self.define(table, flow, sid.Identifier().getText(), sources, "split",
                        loc(sid, self.file), data_type=dtype, stage=stage)

    def _json_extract(self, ctx, table: Table, flow: Flow, stage) -> None:
        sources = self.resolve_expr(ctx.scopedIdentifier(), flow)
        lst = ctx.jsonExtractAttribList()
        for at in lst.jsonExtractAttrib():
            dtype = text_of(at.baseType()) if at.baseType() else None
            self.define(table, flow, at.identifierOrKW().getText(), sources,
                        "jsonExtract", loc(at, self.file), data_type=dtype, stage=stage)

    def _rename(self, ctx, table: Table, flow: Flow, stage) -> None:
        for ra in ctx.renameAttrib():
            ids = _listify(ra.identifierOrKW())
            old, new = ids[0].getText(), ids[1].getText()
            entry = flow.get(old.lower())
            sources = list(entry.refs) if entry else []
            if entry is None:
                self.catalog.add_diagnostic(
                    "warning", f"rename of unknown attribute '{old}'", loc(ra, self.file))
            self.define(table, flow, new, sources, "rename", loc(ra, self.file),
                        stage=stage)
            flow.pop(old.lower(), None)

    def _remove(self, ctx, table: Table, flow: Flow, stage) -> None:
        names = []
        if ctx.identifierOrKW() is not None:
            names.append(ctx.identifierOrKW().getText())
        if ctx.identifierList() is not None:
            names.extend(i.getText() for i in ctx.identifierList().identifierOrKW())
        for name in names:
            if flow.pop(name.lower(), None) is None:
                self.catalog.add_diagnostic(
                    "warning", f"remove of unknown attribute '{name}'", loc(ctx, self.file))

    def _convert(self, ctx, table: Table, flow: Flow, stage) -> None:
        conv = ctx.convertIdentifier()
        name = conv.Identifier().getText()
        entry = flow.get(name.lower())
        sources = list(entry.refs) if entry else []
        dtype = text_of(conv.typeConvertDef().baseType())
        self.define(table, flow, name, sources, "cast", loc(conv, self.file),
                    data_type=dtype, stage=stage)

    def _validate(self, ctx, table: Table, flow: Flow, stage) -> None:
        sources: List[ColumnRef] = []
        for le in ctx.logicalExp():
            sources.extend(self.resolve_expr(le, flow))
        self.define(table, flow, ctx.Identifier().getText(), sources, "validate",
                    loc(ctx, self.file), data_type="Boolean", stage=stage)

    def _process(self, ctx, table: Table, flow: Flow, stage) -> None:
        """`process Pkg.Segment with p = expr ... returns out as alias`."""
        seg_name = ctx.qualifiedId().getText()
        segment = self.catalog.find_table(seg_name, KIND_SEGMENT, self.package)
        location = loc(ctx, self.file)
        bound: Dict[str, List[ColumnRef]] = {}
        if ctx.paramExprs() is not None:
            for assign in ctx.paramExprs().assignmentExpr():
                sources = self.resolve_expr(assign.assignmentExprRslt(), flow)
                for target in assign.scopedIdentifier():
                    bound[target.getText().lower()] = sources
        if segment is None:
            self.catalog.add_diagnostic(
                "warning", f"unknown pipeline segment '{seg_name}'", location)
        else:
            for pname, sources in bound.items():
                col = segment.column(pname)
                if col is None:
                    continue
                tgt = ColumnRef(segment.key, col.name)
                for src in sources:
                    self.catalog.add_edge(ColumnEdge(
                        src, tgt, pipeline=self.pipeline_name, stage=stage,
                        op="segmentInput", location=location))
        if ctx.exprAsIDs() is None:
            return
        for e in ctx.exprAsIDs().exprAsID():
            out_name = _plain_name(text_of(e.anyExpression()))
            alias = alias_of(e) or out_name
            if not alias:
                continue
            sources: List[ColumnRef] = []
            if segment is not None and out_name:
                col = segment.column(out_name)
                if col is not None:
                    sources = [ColumnRef(segment.key, col.name)]
            self.define(table, flow, alias, sources, "segmentOutput", location,
                        stage=stage)

    def _entity_create_or_select(self, ctx, table: Table, flow: Flow, stage) -> None:
        create = ctx.entityCreateOrSelect()
        entity = self.catalog.find_table(create.scopedIdentifier().getText(),
                                         KIND_ENTITY, self.package)
        ids = _listify(create.identifierOrKW())
        target = ids[0].getText() if ids else None
        location = loc(create, self.file)
        if entity is None:
            self.catalog.add_diagnostic(
                "warning",
                f"unknown entity '{create.scopedIdentifier().getText()}'", location)
            return
        for cond in create.entityKeyCond():
            key_name = cond.identifierOrKW().getText()
            col = entity.column(key_name)
            if col is None:
                continue
            tgt = ColumnRef(entity.key, col.name)
            for src in self.resolve_expr(cond.expression(), flow):
                self.catalog.add_edge(ColumnEdge(
                    src, tgt, pipeline=self.pipeline_name, stage=stage,
                    op="entityKey", location=location))
        if target:
            flow[target.lower()] = FlowEntry(target, [], obj_table=entity.key)

    def _entity_update(self, ctx, table: Table, flow: Flow, stage) -> None:
        upd = ctx.entityUpdate()
        name = upd.identifierOrKW().getText()
        entry = flow.get(name.lower())
        entity = None
        if entry is not None and entry.obj_table:
            entity = self.catalog.table(entry.obj_table)
        if entity is None:
            entity = self.catalog.find_table(name, KIND_ENTITY, self.package)
        location = loc(upd, self.file)
        if entity is None:
            self.catalog.add_diagnostic(
                "warning", f"update of unknown entity '{name}'", location)
            return
        attribs = upd.entityUpdateAttribs()
        exprs = attribs.entityUpdParamExprs() if attribs is not None else None
        if exprs is None:
            return
        lst = exprs.entityUpdParamExprList() or exprs
        for pe in lst.entityParamExpr():
            param = pe.identifierOrKW().getText()
            col = entity.column(param)
            if col is None:
                col = entity.add_column(Column(name=param, location=location,
                                               description="parameter"))
            tgt = ColumnRef(entity.key, col.name)
            value = pe.anyExpression()
            sources = (self.resolve_expr(value, flow) if value is not None
                       else self.resolve(Ref(param, location), flow, warn=False))
            for src in sources:
                self.catalog.add_edge(ColumnEdge(
                    src, tgt, pipeline=self.pipeline_name, stage=stage,
                    op="entityParameter", location=location))

    def _send(self, ctx, table: Table, flow: Flow, stage) -> None:
        for sub in _send_substmts(ctx):
            self.send_to_destination(sub, table, flow, stage)

    def send_to_destination(self, sub, table: Table, flow: Flow, stage) -> None:
        """`send [a, b as c] to destination D`.

        The compiler turns the send list into ordinary stage assignments (see
        processSendMsgSubStmt -> exprAsIDsToStgStmts in
        DiDslDefinitionExtractor.scala); what the destination actually writes is
        its own `select` list if it has one, otherwise every non-system
        attribute in flight, narrowed to the destination schema when one is
        configured (getAttribsForDest in DiDslObjsDestinations.scala).
        """
        location = loc(sub, self.file)
        explicit = sub.exprAsIDs()
        if explicit is not None:
            for e in explicit.exprAsID():
                name = alias_of(e) or _plain_name(text_of(e.anyExpression()))
                if not name:
                    continue
                self.define(table, flow, name,
                            self.resolve_expr(e.anyExpression(), flow), "sendAlias",
                            location, stage=stage)
        if sub.NULL() is not None or sub.Identifier() is None:
            return
        dest_name = sub.Identifier().getText()
        dest = self.catalog.find_table(dest_name, KIND_DESTINATION, self.package)
        if dest is None:
            self.catalog.add_diagnostic(
                "warning", f"unknown destination '{dest_name}'", location)
            return
        # `partition by <expr> as tbl_dt` etc. also become attributes of the
        # destination stage and columns of the destination
        for e in _exprs_of(dest.properties.get("_partitionCtx")):
            alias = alias_of(e)
            name = alias or _plain_name(text_of(e.anyExpression()))
            if not name:
                continue
            if alias is None and name.lower() in flow:
                # `partition by SubCategory` just reuses the attribute in flight
                self._dest_column(dest, name, flow[name.lower()].refs, location, stage)
                continue
            ref = self.define(table, flow, name,
                              self.resolve_expr(e.anyExpression(), flow, warn=False),
                              "partition", location, stage=stage)
            self._dest_column(dest, name, [ref], location, stage)

        select_ctx = dest.properties.get("_selectCtx")
        if select_ctx is not None:
            for e in select_ctx.exprAsID():
                name = alias_of(e) or _plain_name(text_of(e.anyExpression()))
                if not name:
                    continue
                # the destination's select list is evaluated in the destination
                # stage, so the aliased attribute exists there first
                ref = self.define(table, flow, name,
                                  self.resolve_expr(e.anyExpression(), flow),
                                  "destSelect", location, stage=stage)
                self._dest_column(dest, name, [ref], location, stage)
            return
        schema_columns = self._dest_schema_columns(dest)
        for entry in flow.values():
            if entry.local or entry.name.startswith("_sys_"):
                continue
            if schema_columns is not None and entry.name.lower() not in schema_columns:
                continue
            self._dest_column(dest, entry.name, entry.refs, location, stage)

    def _dest_schema_columns(self, dest: Table) -> Optional[set]:
        schema_fqn = dest.properties.get("schema")
        if not schema_fqn:
            return None
        schema = self.catalog.table(f"schema:{schema_fqn}") or self.catalog.table(schema_fqn)
        if schema is None:
            return None
        return set(schema.columns.keys())

    def _dest_column(self, dest: Table, name: str, sources: Iterable[ColumnRef],
                     location, stage) -> None:
        col = dest.add_column(Column(name=name, location=location))
        tgt = ColumnRef(dest.key, col.name)
        for src in _dedup(list(sources)):
            self.catalog.add_edge(ColumnEdge(src, tgt, pipeline=self.pipeline_name,
                                             stage=stage, op="send", location=location))

    # -- control flow: lineage is may-flow, so visit every branch ---------
    def _if(self, ctx, table: Table, flow: Flow, stage) -> None:
        self.resolve_expr(ctx.logicalExp(), flow, warn=False)
        if ctx.thenStgStmt():
            self.run_stmts(ctx.thenStgStmt().stageStmt(), table, flow, stage)
        if ctx.elseStgStmt():
            self.run_stmts(ctx.elseStgStmt().stageStmt(), table, flow, stage)

    def _case(self, ctx, table: Table, flow: Flow, stage) -> None:
        for wt in ctx.whenThenStgStmt():
            self.resolve_expr(wt.logicalExp(), flow, warn=False)
            self.run_stmts(wt.stageStmt(), table, flow, stage)
        if ctx.elseStgStmt():
            self.run_stmts(ctx.elseStgStmt().stageStmt(), table, flow, stage)

    def _loop(self, ctx, table: Table, flow: Flow, stage) -> None:
        for ls in ctx.loopStmt():
            self.run_stmt(ls.stageStmt(), table, flow, stage)

    def _scd_meta(self, ctx, table: Table, flow: Flow, stage) -> None:
        table.properties.setdefault("scd", []).append(text_of(ctx))


# ------------------------------------------------------- BSL top-level stmts

class BslStatementAnalyzer(_Analyzer):
    """`update entity E from schema S using (a = x, ...)` and
    `populate cache destination C from origin O` - BSL moves these out of a
    pipeline and up to package level, so there is no stage and no flow to
    inherit: the named schema/origin *is* the flow."""

    def __init__(self, catalog: Catalog, pending: PendingPipeline):
        super().__init__(catalog, pending.package, pending.filename)
        self.ctx = pending.ctx

    def _flow_of(self, table: Optional[Table]) -> Flow:
        """Every column of `table`, presented as attributes in flight."""
        flow: Flow = {}
        if table is None:
            return flow
        for col in table.columns.values():
            flow[col.name.lower()] = FlowEntry(col.name, [ColumnRef(table.key, col.name)])
        return flow

    def entity_update(self) -> None:
        ctx = self.ctx
        location = loc(ctx, self.file)
        entity_name = ctx.scopedIdentifier().getText()
        entity = self.catalog.find_table(entity_name, KIND_ENTITY, self.package)
        if entity is None:
            self.catalog.add_diagnostic(
                "warning", f"update of unknown entity '{entity_name}'", location)
            return
        schema_name = ctx.identifierOrKW().getText()
        schema = self.catalog.find_table(schema_name, KIND_SCHEMA, self.package)
        if schema is None:
            self.catalog.add_diagnostic(
                "warning",
                f"entity update reads unknown schema '{schema_name}'", location)
        flow = self._flow_of(schema)

        attribs = ctx.entityUpdateAttribs()
        exprs = attribs.entityUpdParamExprs() if attribs is not None else None
        if exprs is not None:
            lst = exprs.entityUpdParamExprList() or exprs
            for pe in lst.entityParamExpr():
                param = pe.identifierOrKW().getText()
                col = entity.column(param) or entity.add_column(
                    Column(name=param, location=location, description="parameter"))
                tgt = ColumnRef(entity.key, col.name)
                value = pe.anyExpression()
                sources = (self.resolve_expr(value, flow, warn=False) if value is not None
                           else self.resolve(Ref(param, location), flow, warn=False))
                for src in sources:
                    self.catalog.add_edge(ColumnEdge(
                        src, tgt, op="entityUpdate", location=location,
                        expr=_flat(text_of(value)) if value is not None else None))
        # `where <entity col> == <schema expr>` binds the entity's key columns,
        # which nothing in the parameter list covers
        for where in _listify(ctx.extendedEntityUpdStmtWhereCluase()):
            for cond in _key_conds(where):
                name = cond.identifierOrKW().getText()
                col = entity.column(name) or entity.add_column(
                    Column(name=name, location=location, description="key"))
                tgt = ColumnRef(entity.key, col.name)
                for src in self.resolve_expr(cond.expression(), flow, warn=False):
                    self.catalog.add_edge(ColumnEdge(
                        src, tgt, op="entityKey", location=location))
            self.resolve_expr(where, flow, warn=False)
        crit = ctx.entityUpdHashPartitionCriteria()
        if crit is not None:
            entity.properties["updatePartitioning"] = text_of(crit)

    def cache_populate(self) -> None:
        ctx = self.ctx
        location = loc(ctx, self.file)
        ids = _listify(ctx.scopedIdentifier())
        if len(ids) < 2:
            return
        target_name, source_name = ids[0].getText(), ids[-1].getText()
        target = (self.catalog.find_table(target_name, KIND_DESTINATION, self.package)
                  or self.catalog.find_table(target_name, KIND_CACHE, self.package))
        source_kind = KIND_ORIGIN if ctx.ORIGIN() is not None else KIND_SCHEMA
        source = self.catalog.find_table(source_name, source_kind, self.package)
        if target is None or source is None:
            missing = target_name if target is None else source_name
            self.catalog.add_diagnostic(
                "warning", f"populate cache references unknown '{missing}'", location)
            return
        # The populating origin says where the cache's data physically lives
        # (`dataFolders` in *.populate.cache.dsl); a cache definition on its own
        # carries only attributes and a lookup key, so lift the location onto it.
        for key in ("dataFolders", "lzFolders"):
            value = source.properties.get(key)
            if value and key not in target.properties:
                target.properties[key] = value
        if source.properties.get("schema") and "schema" not in target.properties:
            target.properties["schema"] = source.properties["schema"]
        target.properties["populatedFrom"] = source.fqn

        # A populate copies like-named columns across.  The origin's own
        # `_fs_*`/`_rec_*` bookkeeping attributes are not part of the feed, and
        # a cache that already declares a schema defines exactly which columns
        # it holds - only invent columns when the target has none.
        open_target = not target.columns
        for col in source.columns.values():
            if col.description == "origin system attribute":
                continue
            tgt_col = target.column(col.name)
            if tgt_col is None:
                if not open_target:
                    continue
                tgt_col = target.add_column(Column(
                    name=col.name, data_type=col.data_type, location=location))
            self.catalog.add_edge(ColumnEdge(
                ColumnRef(source.key, col.name), ColumnRef(target.key, tgt_col.name),
                op="populateCache", location=location))


# ---------------------------------------------------------------- segments

class SegmentAnalyzer(_Analyzer):
    """`define pipeline segment X as requires ... <stmts> select ... end`"""

    def __init__(self, catalog: Catalog, pending: PendingPipeline):
        super().__init__(catalog, pending.package, pending.filename)
        self.ctx = pending.ctx

    def run(self) -> Table:
        ctx = self.ctx
        table = self.catalog.add_table(Table(
            name=ctx.Identifier().getText(), kind=KIND_SEGMENT, package=self.package,
            location=loc(ctx, self.file)))
        flow: Flow = {}
        if ctx.argDefs() is not None:
            for arg in ctx.argDefs().argDef():
                name = arg.identifierOrKW().getText()
                col = table.add_column(Column(name=name,
                                             data_type=text_of(arg.typeUsage()),
                                             location=loc(arg, self.file),
                                             description="input"))
                flow[name.lower()] = FlowEntry(col.name, [ColumnRef(table.key, col.name)])
        self.run_stmts(ctx.stageStmt(), table, flow, stage=table.name)
        outputs = []
        if ctx.selectExprIDs() is not None:
            for e in ctx.selectExprIDs().exprAsIDs().exprAsID():
                name = alias_of(e) or _plain_name(text_of(e.anyExpression()))
                if not name:
                    continue
                sources = self.resolve_expr(e.anyExpression(), flow, warn=False)
                self.define(table, flow, name, sources, "segmentSelect",
                            loc(e, self.file), stage=table.name)
                outputs.append(name)
        table.properties["outputs"] = outputs
        return table


# --------------------------------------------------------------- pipelines

class PipelineAnalyzer(_Analyzer):
    def __init__(self, catalog: Catalog, pending: PendingPipeline,
                 segments: Dict[str, Table]):
        super().__init__(catalog, pending.package, pending.filename)
        self.ctx = pending.ctx
        self.kind = pending.kind
        self.segments = segments

    def run(self) -> Table:
        ctx = self.ctx
        name = ctx.Identifier().getText()
        self.pipeline_name = name
        pipeline = self.catalog.add_table(Table(
            name=name, kind=KIND_PIPELINE, package=self.package,
            subtype=self.kind, location=loc(ctx, self.file)))
        if ctx.verName() is not None:
            pipeline.properties["version"] = unquote(ctx.verName().getText())

        stages = self._collect_stages(ctx.stagesDef())
        order, preds = self._stage_order(stages, ctx.dagDef())
        pipeline.properties["stages"] = [s.name for s in stages.values()]
        pipeline.properties["order"] = order

        for stage_name in order:
            stage = stages[stage_name.lower()]
            flow = self._incoming_flow(stage, preds, stages)
            self._run_stage(stage, flow, pipeline)
        return pipeline

    # -- stage collection -------------------------------------------------
    def _collect_stages(self, stages_def) -> Dict[str, StageInfo]:
        out: Dict[str, StageInfo] = {}
        if stages_def is None:
            return out
        for sd in stages_def.stageDef():
            if sd.originStmt() is not None:
                o = sd.originStmt()
                origins = ([i.getText() for i in o.identifierList().identifierOrKW()]
                           if o.identifierList() is not None else [])
                ids = _listify(o.Identifier())
                if not ids:
                    self.catalog.add_diagnostic(
                        "warning", "origins stage without a usable label",
                        loc(o, self.file))
                    continue
                label = ids[0].getText()
                if not origins and len(ids) > 1:
                    origins = [ids[1].getText()]
                info = StageInfo(label, "origins", o, loc(o, self.file), origins)
            elif sd.destStgStmt() is not None:
                d = sd.destStgStmt()
                if d.Identifier() is None:      # label lexed as a keyword
                    self.catalog.add_diagnostic(
                        "warning", "destination stage without a usable label "
                        "(is the label a reserved word?)", loc(d, self.file))
                    continue
                info = StageInfo(d.Identifier().getText(), "destination", d,
                                 loc(d, self.file))
            elif sd.stageLabel() is not None:
                lbl = sd.stageLabel()
                if lbl.Identifier() is None:
                    self.catalog.add_diagnostic(
                        "warning", "stage without a usable label "
                        "(is the label a reserved word?)", loc(lbl, self.file))
                    continue
                info = StageInfo(lbl.Identifier().getText(), "compute", sd,
                                 loc(lbl, self.file),
                                 branch_targets=_branch_targets(sd))
            else:
                continue
            out[info.name.lower()] = info
        return out

    # -- dag --------------------------------------------------------------
    def _stage_order(self, stages: Dict[str, StageInfo], dag_ctx):
        edges: List[tuple] = []
        # `branch to stage when ... then to stage X` is control flow the dag does
        # not repeat, but attributes still flow along it
        for info in stages.values():
            for target in info.branch_targets:
                edges.append((info.name, target))
        if dag_ctx is not None and dag_ctx.flowControlDef() is not None:
            for st in dag_ctx.flowControlDef().dagStgStmt():
                ids = _listify(st.Identifier())
                heads = [i.getText() for i in ids]
                for chain in _dag_chains(st):
                    prev = heads
                    for nxt in chain:
                        for h in prev:
                            edges.append((h, nxt))
                        prev = [nxt]
        source_order = list(stages.keys())
        if not edges:
            return [stages[k].name for k in source_order], {}

        preds: Dict[str, List[str]] = {k: [] for k in stages}
        succs: Dict[str, List[str]] = {k: [] for k in stages}
        for src, dst in edges:
            s, d = src.lower(), dst.lower()
            if s not in stages or d not in stages:
                if s not in stages and not _is_sys_name(src):
                    self.catalog.add_diagnostic(
                        "warning", f"dag references unknown stage '{src}'", None)
                if d not in stages and not _is_sys_name(dst):
                    self.catalog.add_diagnostic(
                        "warning", f"dag references unknown stage '{dst}'", None)
                continue
            if d not in [p for p in preds[d]]:
                preds[d].append(s)
            succs[s].append(d)

        # Kahn over the dag, source order as the tie-break, cycles appended last
        indeg = {k: len(set(preds[k])) for k in stages}
        ready = [k for k in source_order if indeg[k] == 0]
        order: List[str] = []
        seen = set()
        while ready:
            node = ready.pop(0)
            if node in seen:
                continue
            seen.add(node)
            order.append(node)
            for nxt in succs[node]:
                indeg[nxt] -= 1
                if indeg[nxt] <= 0 and nxt not in seen and nxt not in ready:
                    ready.append(nxt)
            ready.sort(key=source_order.index)
        leftover = [k for k in source_order if k not in seen]
        if leftover:
            self.catalog.add_diagnostic(
                "warning",
                "dag does not reach stage(s): " + ", ".join(stages[k].name for k in leftover),
                None)
            order.extend(leftover)
        return [stages[k].name for k in order], preds

    def _incoming_flow(self, stage: StageInfo, preds: Dict[str, List[str]],
                       stages: Dict[str, StageInfo]) -> Flow:
        flow: Flow = {}
        for pred in preds.get(stage.name.lower(), []):
            for key, entry in stages[pred].flow_out.items():
                if entry.local:
                    continue
                existing = flow.get(key)
                if existing is None:
                    flow[key] = entry.copy()
                else:
                    for ref in entry.refs:
                        if ref not in existing.refs:
                            existing.refs.append(ref)
        return flow

    # -- stage execution ---------------------------------------------------
    def _run_stage(self, stage: StageInfo, flow: Flow, pipeline: Table) -> None:
        table = self.catalog.add_table(Table(
            name=stage.name, kind=KIND_STAGE, package=self.package,
            pipeline=pipeline.name, subtype=stage.kind, location=stage.location))
        stage.table = table

        if stage.kind == "origins":
            self._run_origins(stage, table, flow)
        elif stage.kind == "destination":
            for sub in _send_substmts(stage.ctx.sendMsgStmt()):
                self.send_to_destination(sub, table, flow, stage.name)
        else:
            lbl = stage.ctx.stageLabel()
            if lbl.stgPreCond() is not None:
                self.resolve_expr(lbl.stgPreCond().logicalExp(), flow, warn=False)
            if lbl.stgOfType() is not None:
                table.properties["stageType"] = text_of(lbl.stgOfType())
            self.run_stmts(stage.ctx.stageStmt(), table, flow, stage.name)
        stage.flow_out = flow

    # Record-level attribute the runtime stamps on every message
    # (DiPipeLineDef.recCreatedTime, isSys = false so it reaches destinations).
    PIPELINE_RECORD_COLUMNS = (("_rec_msgProcessedTime", "Long"),)

    def _run_origins(self, stage: StageInfo, table: Table, flow: Flow) -> None:
        names = []
        sys_tbl = self.system_table()
        for col_name, dtype in self.PIPELINE_RECORD_COLUMNS:
            sys_col = sys_tbl.add_column(Column(name=col_name, data_type=dtype,
                                                description="record attribute"))
            self.define(table, flow, col_name, [ColumnRef(sys_tbl.key, sys_col.name)],
                        "origin", stage.location, data_type=dtype, stage=stage.name)
        for origin_name in stage.origins:
            origin = self.catalog.find_table(origin_name, KIND_ORIGIN, self.package)
            if origin is None:
                self.catalog.add_diagnostic(
                    "warning", f"unknown origin '{origin_name}'", stage.location)
                continue
            names.append(origin.fqn)
            for col in origin.columns.values():
                self.define(table, flow, col.name,
                            [ColumnRef(origin.key, col.name)], "origin",
                            stage.location, data_type=col.data_type, stage=stage.name)
        table.properties["origins"] = names


# ---------------------------------------------------------------- utilities

def _exprs_of(part_ctx) -> List:
    """Every exprAsID of a `partition by ... with path ... with name ...`."""
    if part_ctx is None:
        return []
    out = list(part_ctx.exprAsIDs().exprAsID()) if part_ctx.exprAsIDs() else []
    # `with path <expr>`: labelled pathExpr/nameExpr in DI DSL, an unlabelled
    # trailing exprAsID in BSL
    for extra in (getattr(part_ctx, "pathExpr", None), getattr(part_ctx, "nameExpr", None)):
        if callable(extra):
            extra = extra()
        if extra is not None and extra not in out:
            out.append(extra)
    for extra in _listify(part_ctx.exprAsID() if hasattr(part_ctx, "exprAsID") else None):
        if extra not in out:
            out.append(extra)
    return out


def _flat(raw: Optional[str]) -> Optional[str]:
    """Collapse DSL source text to a single line for a lineage annotation."""
    if not raw:
        return None
    flat = " ".join(raw.split())
    return flat[:497] + "..." if len(flat) > 500 else flat


def _key_conds(ctx) -> List:
    """Every `<entity column> == <expr>` predicate inside a where clause."""
    out: List = []

    def rec(node):
        if node is None or not hasattr(node, "getChildCount"):
            return
        if isinstance(node, P.EntityKeyCondContext):
            out.append(node)
            return
        for i in range(node.getChildCount()):
            rec(node.getChild(i))

    rec(ctx)
    return out


def _listify(value) -> List:
    """ANTLR returns a context for single occurrences and a list for repeats."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _dedup(refs: List[ColumnRef]) -> List[ColumnRef]:
    seen, out = set(), []
    for r in refs:
        key = str(r)
        if key not in seen:
            seen.add(key)
            out.append(r)
    return out


def _is_sys_name(name: str) -> bool:
    return name.startswith("@") or name.lower() in ("final", "_sys_ignore")


def _send_substmts(ctx) -> List:
    """Flatten `send ... to dest` statements, including the if/then/else form."""
    out: List = []

    def rec(node):
        if node is None:
            return
        if isinstance(node, P.SendMsgSubStmtContext):
            out.append(node)
            return
        if not hasattr(node, "getChildCount"):
            return
        for i in range(node.getChildCount()):
            rec(node.getChild(i))

    rec(ctx)
    return out


def _branch_targets(stage_ctx) -> List[str]:
    """Stage names reachable through `branch to stage` inside a stage body."""
    out: List[str] = []

    def rec(node):
        if node is None or not hasattr(node, "getChildCount"):
            return
        if isinstance(node, P.BranchSelectContext):
            out.extend(i.getText() for i in _listify(node.Identifier()))
            return
        for i in range(node.getChildCount()):
            rec(node.getChild(i))

    rec(stage_ctx)
    return out


def _dag_chains(stmt) -> List[List[str]]:
    """`a: -> b -> c` and the if/then/else form both yield chains of stage names."""
    chains: List[List[str]] = []

    def collect(node, current: List[str]):
        if node is None:
            return
        if isinstance(node, P.DagSubStmtsContext):
            chain = [s.Identifier().getText() for s in node.dagSubStmt()]
            if chain:
                chains.append(chain)
            return
        if not hasattr(node, "getChildCount"):
            return
        for i in range(node.getChildCount()):
            collect(node.getChild(i), current)

    collect(stmt, [])
    return chains
