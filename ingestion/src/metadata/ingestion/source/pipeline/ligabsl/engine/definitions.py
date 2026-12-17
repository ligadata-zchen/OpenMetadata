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
#  Copied from ligameta-poc/bsllineage/bsllineage/definitions.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Pass 1: turn DSL definitions into packages, tables and columns.

Handles `define schema / origin / destination / cache / entity / type`, the
package headers, and `extend environment` blocks.  Pipelines and pipeline
segments are only collected here (their bodies need every definition in every
input file to be known first) and processed by lineage.py.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from metadata.generated.antlr.liga.bsl.DIDSLParser import DIDSLParser as P
from .model import (KIND_CACHE, KIND_DESTINATION, KIND_ENTITY, KIND_ENTITY_TABLE,
                    KIND_ORIGIN, KIND_SCHEMA, KIND_TYPE, Catalog, Column, Location,
                    Package, Table)
from .parse import ParseResult, alias_of, loc, text_of, unquote

# Implicit columns the compiler adds to every origin of a given type.
# Ported from Compiler/src/main/scala/.../DiDslObjsOrigins.scala (DiFSOrginDef,
# RecAttrRegistrar) - keep in sync when origin types are added there.
_FS_COLUMNS = [
    ("_fs_fileName", "String"), ("_fs_filePath", "String"), ("_fs_fileId", "Long"),
    ("_fs_fileModDateTime", "Long"), ("_fs_filePos", "Long"),
    ("_fs_fileSize", "Long"), ("_fs_isFileCompressed", "Boolean"),
]
_REC_COMMON = [
    ("_rec_msgRecordNum", "Long"), ("_rec_msgSrcName", "String"), ("_rec_msgSrcPos", "Long"),
]
_REC_FILE_LIKE = [("_rec_msgSrcId", "Long"), ("_rec_srcDate", "Int")]

# json config keys lifted out of `properties.config` onto the table itself, so a
# metadata consumer sees where an origin reads from and where a destination
# writes to without having to understand the whole config blob.
# `lzFolders` is the DI DSL spelling; BSL DSLs say `dataFolders` (the UCL
# corpus under bsls/ uses it exclusively).  Both name where an origin reads
# from, and both decide that an fs origin is a landing zone - see target_of()
# in emit.py, which routes those to a storage container rather than a table.
ORIGIN_INFO_KEYS = ("schemaName", "lzFolders", "dataFolders", "feedSrcName")
DEST_INFO_KEYS = ("saveDataFolder", "tableName", "connName", "hiveConnectionName")
# of those, the ones holding paths: duplicate separators left behind by ${VAR}
# substitution are collapsed
PATH_INFO_KEYS = frozenset({"lzFolders", "dataFolders", "saveDataFolder"})

ORIGIN_SYSTEM_COLUMNS: Dict[str, List[tuple]] = {
    "fs": _FS_COLUMNS + _REC_COMMON + _REC_FILE_LIKE,
    "hdfs": _REC_COMMON + _REC_FILE_LIKE,
    "adls2": _REC_COMMON + _REC_FILE_LIKE,
    "jdbc": _REC_COMMON, "postgresql": _REC_COMMON, "oracle": _REC_COMMON,
    "mysql": _REC_COMMON, "teradata": _REC_COMMON, "api": _REC_COMMON,
    "eh": _REC_COMMON, "ps": _REC_COMMON, "kafka": _REC_COMMON,
}


@dataclass
class PendingPipeline:
    ctx: object
    package: str
    filename: str
    kind: str                      # event | batch | dimension | cache | segment


@dataclass
class DefinitionResult:
    """What pass 1 leaves for the lineage pass."""
    pipelines: List[PendingPipeline] = field(default_factory=list)
    segments: List[PendingPipeline] = field(default_factory=list)
    # origin/destination/cache definitions whose columns come from a schema
    schema_refs: List[tuple] = field(default_factory=list)   # (table, schema name, loc)
    imports: Dict[str, str] = field(default_factory=dict)    # alias -> package fqn
    # BSL-only top-level forms, resolved in pass 2 once every table is known
    entity_updates: List[PendingPipeline] = field(default_factory=list)
    cache_populates: List[PendingPipeline] = field(default_factory=list)


class DefinitionExtractor:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.result = DefinitionResult()

    # -- entry point ----------------------------------------------------
    def add(self, parsed: ParseResult) -> None:
        self.file = parsed.filename
        for d in parsed.errors:
            self.catalog.diagnostics.append(d)
        if parsed.tree is None:
            return
        tree = parsed.tree
        base = ""
        if tree.packageBase():
            base = tree.packageBase().scopedIdentifier().getText()
        # file-level package: definitions written outside any `... package X as`
        file_pkg = self.catalog.add_package(
            Package(name=base or _basename(self.file), base="", kind="file",
                    files=[self.file]))
        for child in tree.getChildren():
            if isinstance(child, P.DiPackageDefContext):
                self._di_package(child, base)
            elif isinstance(child, P.GeneralPackageDefContext):
                self._general_package(child, base)
            elif isinstance(child, P.GeneralDefContext):
                self._general_def(child, file_pkg.fqn)

    # -- packages -------------------------------------------------------
    def _di_package(self, ctx, base: str) -> None:
        pkg = self.catalog.add_package(Package(
            name=ctx.Identifier().getText(), base=base,
            kind="dataIntegration", files=[self.file]))
        for stmt in ctx.diStmts():
            self._di_stmt(stmt, pkg.fqn)

    def _general_package(self, ctx, base: str) -> None:
        if ctx.packageBase():
            base = ctx.packageBase().scopedIdentifier().getText()
        kind = "function" if ctx.FUNCTION() else "cache" if ctx.CACHE() \
            else "entity" if ctx.ENTITY() else "general"
        pkg = self.catalog.add_package(Package(
            name=ctx.Identifier().getText(), base=base, kind=kind, files=[self.file]))
        for d in ctx.generalDef():
            self._general_def(d, pkg.fqn)

    def _general_def(self, ctx, pkg: str) -> None:
        if ctx.schemaDef():
            self._schema(ctx.schemaDef(), pkg)
        elif ctx.entityDef():
            self._entity(ctx.entityDef(), pkg)
        elif ctx.envExtend():
            self._env_extend(ctx.envExtend(), pkg)
        elif ctx.importPkg():
            self._import(ctx.importPkg())

    def _di_stmt(self, ctx, pkg: str) -> None:
        if ctx.schemaDef():
            self._schema(ctx.schemaDef(), pkg)
        elif ctx.originDef():
            self._origin(ctx.originDef(), pkg)
        elif ctx.destDef():
            self._destination(ctx.destDef(), pkg)
        elif ctx.cacheDestDef():
            self._cache_destination(ctx.cacheDestDef(), pkg)
        elif ctx.cacheDef():
            self._cache(ctx.cacheDef(), pkg)
        elif ctx.entityDef():
            self._entity(ctx.entityDef(), pkg)
        elif ctx.typeDefStmt():
            self._type_def(ctx.typeDefStmt(), pkg)
        elif ctx.envExtend():
            self._env_extend(ctx.envExtend(), pkg)
        elif ctx.importPkg():
            self._import(ctx.importPkg())
        elif ctx.pipeLineDef():
            self._pipeline(ctx.pipeLineDef(), pkg)
        elif ctx.topLvlEntityUpdStmt():
            self.result.entity_updates.append(
                PendingPipeline(ctx.topLvlEntityUpdStmt(), pkg, self.file, "entityUpdate"))
        elif ctx.cachePopulateStmt():
            self.result.cache_populates.append(
                PendingPipeline(ctx.cachePopulateStmt(), pkg, self.file, "cachePopulate"))

    def _env_extend(self, ctx, pkg: str) -> None:
        for c in ctx.cacheDef():
            self._cache(c, pkg)
        for s in ctx.schemaDef():
            self._schema(s, pkg)
        for t in ctx.typeDefStmt():
            self._type_def(t, pkg)

    def _import(self, ctx) -> None:
        self.result.imports[ctx.identifier().getText()] = ctx.scopedIdentifier().getText()

    # -- schema ---------------------------------------------------------
    def _named(self, ctx, what: str) -> Optional[str]:
        """Name of a definition, or None when the parser could not read one."""
        node = ctx.Identifier() if hasattr(ctx, "Identifier") else None
        if node is None:
            self.catalog.add_diagnostic(
                "error",
                f"{what} definition without a usable name "
                "(a reserved word cannot be used as a name)", loc(ctx, self.file))
            return None
        return node.getText()

    def _schema(self, ctx, pkg: str) -> Table:
        name = self._named(ctx, "schema")
        if name is None:
            return None
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_SCHEMA, package=pkg,
            subtype=ctx.schemaType().getText().lower(), location=loc(ctx, self.file)))
        if ctx.extendIdentifier():
            table.properties["extends"] = ctx.extendIdentifier().scopedIdentifier().getText()
        for ad in ctx.schemaAttribDef():
            self._schema_attrib(table, ad)
        for sc in ctx.schemaConstraintDef():
            self._schema_constraint(table, sc)
        return table

    def _schema_attrib(self, table: Table, ad) -> Column:
        sp = ad.sparseIdentifierWithOptType()
        ordinal = None
        if sp.ordinalSpec():
            ordinal = int(sp.ordinalSpec().IntegerLiteral().getText())
        col = Column(
            name=sp.identifierOrKW().getText(),
            data_type=text_of(sp.typeSpec()) if sp.typeSpec() else None,
            ordinal=ordinal, location=loc(sp, self.file))
        if ad.attribFormatSpec():
            col.description = f"format {unquote(ad.attribFormatSpec().StringLiteral().getText())}"
        acd = ad.attribConstraintDefs()
        if acd is not None and any(c.primaryKey() for c in acd.attribConstraintDef()):
            col.primary_key = True
        return table.add_column(col)

    def _schema_constraint(self, table: Table, sc) -> None:
        for clause in sc.schemaConstraintClause():
            pk = clause.primaryKeyDef()
            if pk is not None:
                spec = pk.primaryKeySpec()
                table.properties["primaryKey"] = text_of(spec)
                if spec.expressionList():
                    for expr in spec.expressionList().anyExpression():
                        col = table.column(expr.getText())
                        if col is not None:
                            col.primary_key = True
                continue
            ets = clause.eventTSConstraint()
            if ets is not None:
                table.properties["eventTimestamp"] = text_of(ets.expression())
                continue
            if clause.Identifier() is not None:
                checks = table.properties.setdefault("checks", {})
                checks[clause.Identifier().getText()] = text_of(clause)

    # -- origin / destination -------------------------------------------
    def _origin(self, ctx, pkg: str) -> Table:
        name = self._named(ctx, "origin")
        if name is None:
            return None
        subtype = ctx.originDestType().getText().lower()
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_ORIGIN, package=pkg,
            subtype=subtype, location=loc(ctx, self.file)))
        cfg = config_dict(ctx.origStmts().simplifiedJsonConfig()) if ctx.origStmts() else {}
        table.properties["config"] = cfg
        _promote(table, cfg, ORIGIN_INFO_KEYS)
        for name, dtype in ORIGIN_SYSTEM_COLUMNS.get(subtype, []):
            table.add_column(Column(name=name, data_type=dtype,
                                    location=loc(ctx, self.file),
                                    description="origin system attribute"))
        schema_name = _cfg_str(cfg, "schemaName")
        if schema_name:
            self.result.schema_refs.append((table, schema_name, loc(ctx, self.file)))
        if ctx.originPartDef():
            table.properties["partitionBy"] = [
                p.Identifier().getText() for p in ctx.originPartDef().originPartExprDef()]
        return table

    def _destination(self, ctx, pkg: str) -> Table:
        name = self._named(ctx, "destination")
        if name is None:
            return None
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_DESTINATION, package=pkg,
            subtype=ctx.originDestType().getText().lower(), location=loc(ctx, self.file)))
        cfg = config_dict(ctx.destStmts().simplifiedJsonConfig()) if ctx.destStmts() else {}
        table.properties["config"] = cfg
        _promote(table, cfg, DEST_INFO_KEYS)
        if ctx.rejectedUse():
            table.properties["rejectDestination"] = True
        if ctx.destDeDupDef():
            table.properties["dedup"] = text_of(ctx.destDeDupDef())
        if ctx.destPartDef():
            part = ctx.destPartDef()
            table.properties["partitionBy"] = text_of(part.exprAsIDs())
            table.properties["_partitionCtx"] = part
        # `select a as b, ...` in the destination definition names its columns.
        # Two forms: the DI DSL one takes whatever the pipeline sends it, while
        # BSL names the source on the destination itself -
        # `select ... from entity <E>` - and has no pipeline at all.
        sel = ctx.selectExprIDs() or ctx.simpleSelectExprAsIDs()
        if sel is not None:
            table.properties["_selectCtx"] = sel.exprAsIDs()
            source = getattr(sel, "anyIdentifier", None)
            if source is not None and source() is not None:
                table.properties["_fromTable"] = source().getText()
            for e in sel.exprAsIDs().exprAsID():
                name = alias_of(e) or _simple_name(text_of(e.anyExpression()))
                if name:
                    table.add_column(Column(name=name, location=loc(e, self.file)))
        schema_name = _cfg_str(cfg, "schemaName")
        if schema_name:
            self.result.schema_refs.append((table, schema_name, loc(ctx, self.file)))
        return table

    def _cache_destination(self, ctx, pkg: str) -> Table:
        ids = ctx.Identifier()
        name = ids[0].getText()
        cache_name = ids[-1].getText()
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_DESTINATION, package=pkg, subtype="cache",
            location=loc(ctx, self.file)))
        table.properties["cache"] = cache_name
        self.result.schema_refs.append((table, cache_name, loc(ctx, self.file)))
        return table

    # -- cache ----------------------------------------------------------
    def _cache(self, ctx, pkg: str) -> Table:
        name = self._named(ctx, "cache")
        if name is None:
            return None
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_CACHE, package=pkg,
            location=loc(ctx, self.file)))
        based = ctx.cacheDefBasedOnSchema()
        if based is not None:
            self.result.schema_refs.append(
                (table, based.scopedIdentifier().getText(), loc(ctx, self.file)))
            return table
        body = ctx.cacheDefBody()
        if body is None:
            table.properties["values"] = text_of(ctx.cacheDefAsSimpleSet())
            return table
        stmts = body.cacheDefBodyStmts()
        sch = stmts.cacheSchemaDef()
        if sch is not None:
            self.result.schema_refs.append(
                (table, sch.Identifier().getText(), loc(ctx, self.file)))
        attribs = stmts.cacheAttribsDefinition()
        if attribs is not None:
            for iwt in attribs.attribsListDef().identifierWithOptType():
                table.add_column(_col_from_identifier_with_type(iwt, self.file))
        key = stmts.cacheKeyDef()
        if key is not None:
            for k in key.identifierOrKW():
                col = table.column(k.getText())
                if col is not None:
                    col.primary_key = True
            table.properties["cacheKey"] = [k.getText() for k in key.identifierOrKW()]
        return table

    # -- entity ---------------------------------------------------------
    def _entity(self, ctx, pkg: str) -> Table:
        name = ctx.scopedIdentifier().getText()
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_ENTITY, package=pkg, location=loc(ctx, self.file)))
        if ctx.EXTERNALLY():
            table.properties["externallyPartitioned"] = True
        exprs: List[tuple] = []          # (column, expression ctx) for pass 1.5
        for stmt in ctx.entityBodyDef().entityStmt():
            self._entity_stmt(stmt, table, pkg, exprs)
        table.properties["_attribExprs"] = exprs
        return table

    def _entity_stmt(self, stmt, table: Table, pkg: str, exprs: List[tuple]) -> None:
        if stmt.entityParams():
            for iwt in stmt.entityParams().identifierWithOptType():
                col = _col_from_identifier_with_type(iwt, self.file)
                col.description = "parameter"
                table.add_column(col)
        elif stmt.entityPrimaryKeyDef():
            keys = stmt.entityPrimaryKeyDef().entityPrimaryKeys()
            for iwt in _all_identifier_with_opt_type(keys):
                col = table.add_column(_col_from_identifier_with_type(iwt, self.file))
                col.primary_key = True
        elif stmt.entityMultiLevelPartDef():
            parts = []
            for pd in stmt.entityMultiLevelPartDef().entityPartDef():
                for iwt in pd.identifierWithOptType():
                    col = table.add_column(_col_from_identifier_with_type(iwt, self.file))
                    col.description = "partition key"
                    parts.append(col.name)
            table.properties["partitionBy"] = parts
        elif stmt.entityAttribsDef():
            self._entity_attribs(stmt.entityAttribsDef(), table, exprs)
        elif stmt.entityLocalAttribsDef():
            d = stmt.entityLocalAttribsDef()
            for la in ([d.entityLocalAttrib()] if d.entityLocalAttrib()
                       else (d.entityLocalAttribList().entityLocalAttrib()
                             if d.entityLocalAttribList() else [])):
                col = Column(name=la.identifierOrKwWithOptType().identifierOrKW().getText(),
                             location=loc(la, self.file), local=True,
                             description="local")
                table.add_column(col)
                exprs.append((table, col, la.exprRslt() or la.entitySelectExpr()))
        elif stmt.entityCollectionDef():
            self._entity_collection(stmt.entityCollectionDef(), table, exprs)

    def _entity_attribs(self, ctx, table: Table, exprs: List[tuple]) -> None:
        singles = []
        if ctx.entitySingleAttribDef():
            singles.append(ctx.entitySingleAttribDef())
        if ctx.entityAttribDefsSimpleList():
            singles.extend(ctx.entityAttribDefsSimpleList().entitySingleAttribDef())
        if ctx.entityAttribDefsGroup():
            singles.extend(ctx.entityAttribDefsGroup()
                           .entityAttribDefsSimpleList().entitySingleAttribDef())
        for s in singles:
            col = _col_from_identifier_with_type(s.identifierWithOptType(), self.file)
            if ctx.LAZY():
                col.description = "lazy"
            elif ctx.RETAINED():
                col.description = "retained"
            table.add_column(col)
            exprs.append((table, col, s))
        multi = ctx.entityMultiAttribDef()
        if multi is not None:
            for idc in multi.identifierWithPercentdOrKW():
                col = Column(name=idc.getText(), location=loc(idc, self.file))
                table.add_column(col)
                exprs.append((table, col, multi))
        # BSL: `<aggr> as X, <expr> as Y from <table> where ...` - attributes
        # sourced from another entity table rather than from the record in flight
        for grp in (ctx.aggrFnExprOrExprAsIDWithCond(), ctx.aggrFnExprOrExprAsIDList()):
            if grp is not None:
                self._aggr_from_table(grp, table, exprs)

    def _aggr_from_table(self, grp, table: Table, exprs: List[tuple]) -> None:
        """`sum(x) as tot, y as z from OtherTable where ...` (BSL).

        The trailing `from <table>` names where the values are read from, so the
        expressions resolve against that table first - record it on the owner so
        entities.py can widen the resolution scope.
        """
        source = grp.identifierOrKW()
        if source is not None:
            froms = table.properties.setdefault("_fromTables", [])
            name = source.getText()
            if name not in froms:
                froms.append(name)
        for item in _listify(grp.aggrFnExprOrExprAsID()):
            afe = item.aggregateFuncExprAsID()
            if afe is not None:
                name = afe.identifierOrKW().getText()
                value = afe.aggregateFuncExpr()
            else:
                e = item.exprAsID()
                if e is None:
                    continue
                name = alias_of(e) or _simple_name(text_of(e.anyExpression()))
                value = e.anyExpression()
            if not name:
                continue
            col = table.add_column(Column(name=name, location=loc(item, self.file)))
            exprs.append((table, col, value))
        for filt in (grp.filterExpression(), grp.keyFilterExpression()):
            if filt is not None:
                table.properties.setdefault("filters", []).append(text_of(filt))

    def _entity_collection(self, ctx, parent: Table, exprs: List[tuple]) -> None:
        sub = self.catalog.add_table(Table(
            name=f"{parent.name}.{ctx.Identifier().getText()}", kind=KIND_ENTITY_TABLE,
            package=parent.package, parent=parent.key, location=loc(ctx, self.file)))
        sub.properties["collectionType"] = _table_type(ctx.tableType())
        # BSL: `table attribute X from <table> [left|inner] join <table> on (...)`
        frm = ctx.fromEntityCollectionDef()
        if frm is not None:
            froms = sub.properties.setdefault("_fromTables", [])
            froms.append(frm.Identifier().getText())
            join = frm.joinClause()
            if join is not None:
                froms.append(join.Identifier().getText())
                sub.properties["join"] = {
                    "type": "left" if join.LEFT() else "inner",
                    "table": join.Identifier().getText(),
                    "on": [text_of(c) for c in join.joinCond()],
                }
        if ctx.optimizeKeys() is not None:
            sub.properties["optimizeKeys"] = text_of(ctx.optimizeKeys())
        pk = ctx.tblAttribPrimKeyDef()
        if pk is not None:
            for iwt in _all_identifier_with_opt_type(pk.entityPrimaryKeys()):
                col = sub.add_column(_col_from_identifier_with_type(iwt, self.file))
                col.primary_key = True
        if ctx.updateTblAttrCond():
            sub.properties["updateWhen"] = text_of(ctx.updateTblAttrCond().logicalExp())
        for ad in ctx.entityAttribsDef():
            self._entity_attribs(ad, sub, exprs)

    # -- type definitions ------------------------------------------------
    def _type_def(self, ctx, pkg: str) -> Table:
        name = self._named(ctx, "type")
        if name is None:
            return None
        table = self.catalog.add_table(Table(
            name=name, kind=KIND_TYPE, package=pkg,
            location=loc(ctx, self.file)))
        for ad in ctx.attribDefList().attribDef():
            simple = ad.simpleAttribDef()
            if simple is not None:
                table.add_column(Column(name=simple.Identifier().getText(),
                                        data_type=text_of(simple.baseType()),
                                        location=loc(simple, self.file)))
            else:
                table.add_column(Column(name=text_of(ad.complexAttribDef()),
                                        location=loc(ad, self.file)))
        table.properties["serializedFormat"] = text_of(ctx.typeSerialiedFormatDef())
        return table

    # -- pipelines (deferred) -------------------------------------------
    def _pipeline(self, ctx, pkg: str) -> None:
        if ctx.noStagePipeLineSegDef():
            self.result.segments.append(
                PendingPipeline(ctx.noStagePipeLineSegDef(), pkg, self.file, "segment"))
            return
        # BSL dropped the standalone `define batch pipeline` form; dimension and
        # cache pipelines lost their optional BATCH keyword with it.
        for kind, sub in (("event", ctx.eventPipeLine()),
                          ("dimension", ctx.dimPipeLine()), ("cache", ctx.cachePipeline())):
            if sub is not None:
                self.result.pipelines.append(PendingPipeline(sub, pkg, self.file, kind))
                return


# -- helpers ------------------------------------------------------------

def _basename(path: str) -> str:
    import os
    return os.path.splitext(os.path.basename(path))[0]


def _listify(value) -> List:
    """ANTLR returns a context for single occurrences and a list for repeats."""
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _table_type(tt) -> str:
    """`collection` / `[lazy] table` / `multi dimensional` -> a stable label."""
    if tt is None:
        return "collection"
    if tt.TABLE():
        return "table"
    if tt.COLLECTION():
        return "collection"
    return "multiDimensional"


def _simple_name(text: str) -> Optional[str]:
    """`Sales` -> Sales, `foo(x)` -> None: only plain names become column names."""
    if text and all(ch.isalnum() or ch == "_" for ch in text):
        return text
    return None


def _col_from_identifier_with_type(iwt, file: str) -> Column:
    name = iwt.identifierOrKW().getText()
    dtype = None
    if getattr(iwt, "identifier", None) and iwt.identifier():
        dtype = iwt.identifier().getText()
    elif getattr(iwt, "arrayAttribDef", None) and iwt.arrayAttribDef():
        dtype = text_of(iwt.arrayAttribDef())
    return Column(name=name, data_type=dtype, location=loc(iwt, file))


def _all_identifier_with_opt_type(ctx) -> List[object]:
    """Flatten the several shapes an entity key list can take."""
    out: List[object] = []

    def rec(node):
        if node is None or not hasattr(node, "getChildCount"):
            return
        if isinstance(node, P.IdentifierWithOptTypeContext):
            out.append(node)
            return
        for i in range(node.getChildCount()):
            rec(node.getChild(i))

    rec(ctx)
    return out


def config_dict(ctx) -> dict:
    """`json config X as k: v ... end` -> plain dict (values as python scalars)."""
    if ctx is None:
        return {}
    out: dict = {}
    stmts = ctx.configStmts() if hasattr(ctx, "configStmts") else None
    if stmts is None and hasattr(ctx, "structConfigVal") and ctx.structConfigVal():
        stmts = ctx.structConfigVal().configStmts()
    if stmts is None:
        return out
    for st in stmts.configStmt():
        key, value = _config_stmt(st)
        if key is not None:
            out[key] = value
    return out


def _config_stmt(st):
    key_node = st.Identifier() or st.StringLiteral() or st.anyValidToken()
    if key_node is None:
        return None, None
    key = unquote(key_node.getText())
    return key, _config_val(st.configVal())


def _config_val(cv):
    if cv is None:
        return None
    if cv.simpleConfigVal() is not None:
        return _simple_val(cv.simpleConfigVal())
    if cv.arrayConfigVal() is not None:
        vals = cv.arrayConfigVal().configVals()
        return [_config_val(v) for v in vals.configVal()] if vals else []
    if cv.structConfigVal() is not None:
        inner = cv.structConfigVal().configStmts()
        out = {}
        if inner is not None:
            for st in inner.configStmt():
                k, v = _config_stmt(st)
                if k is not None:
                    out[k] = v
        return out
    if cv.configStmt() is not None:
        k, v = _config_stmt(cv.configStmt())
        return {k: v}
    return None


def _simple_val(scv):
    if scv.StringLiteral():
        return unquote(scv.StringLiteral().getText())
    if scv.BooleanLiteral():
        return scv.BooleanLiteral().getText().lower() == "true"
    if scv.intLiteral():
        return int(scv.intLiteral().getText())
    if scv.longLiteral():
        return int(scv.longLiteral().getText().rstrip("Ll"))
    if scv.floatLiteral():
        return float(scv.floatLiteral().getText().rstrip("FfDd"))
    return scv.getText()


def _promote(table: Table, cfg: dict, keys) -> None:
    """Copy selected config keys onto the table (case-insensitive, skip blanks).

    Path values are normalised - `properties.config` keeps the raw text.
    """
    from .envvars import normalize_path

    lowered = {k.lower(): v for k, v in cfg.items()}
    for key in keys:
        value = lowered.get(key.lower())
        if value in (None, "", [], {}):
            continue
        table.properties[key] = normalize_path(value) if key in PATH_INFO_KEYS else value


def _cfg_str(cfg: dict, key: str) -> Optional[str]:
    """Config keys are matched case-insensitively, values may be quoted."""
    for k, v in cfg.items():
        if k.lower() == key.lower() and isinstance(v, str):
            return unquote(v)
    return None
