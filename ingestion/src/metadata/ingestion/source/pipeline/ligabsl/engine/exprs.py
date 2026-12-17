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
#  Copied from ligameta-poc/bsllineage/bsllineage/exprs.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""Pulling attribute references out of DSL expression trees.

Everything downstream of an `=` in a stage, an entity attribute definition or a
`where` clause is an expression; lineage is "which named things does this
expression read".  collect_refs() answers that, deliberately ignoring:

  * function names (`SimpleFuncs.concat(...)` reads its arguments, not itself)
  * nested `select ... from <cache>` - the caller resolves those against the
    cache's own columns, not the in-flight attributes
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from antlr4.tree.Tree import TerminalNode

from metadata.generated.antlr.liga.bsl.DIDSLLexer import DIDSLLexer
from metadata.generated.antlr.liga.bsl.DIDSLParser import DIDSLParser
from .model import Location
from .parse import token_location


@dataclass(frozen=True)
class Ref:
    """A name used inside an expression, as written."""
    name: str                      # e.g. "Sales", "prod.baseCost", "_sys_errorInfo"
    location: Optional[Location] = None

    @property
    def head(self) -> str:
        return self.name.split(".", 1)[0]

    @property
    def tail(self) -> Optional[str]:
        parts = self.name.split(".", 1)
        return parts[1] if len(parts) > 1 else None


def collect_refs(ctx, default_file: str = "", skip_selects: bool = True) -> List[Ref]:
    """All attribute-ish names read by an expression subtree, in source order."""
    out: List[Ref] = []
    _walk(ctx, out, default_file, skip_selects)
    # de-dup keeping first occurrence
    seen, uniq = set(), []
    for r in out:
        if r.name.lower() not in seen:
            seen.add(r.name.lower())
            uniq.append(r)
    return uniq


def _walk(node, out: List[Ref], default_file: str, skip_selects: bool) -> None:
    if node is None:
        return
    if isinstance(node, TerminalNode):
        tok = node.symbol
        if tok.type == DIDSLLexer.SysIdentifier:
            out.append(Ref("_sys_" + tok.text[1:], token_location(tok, default_file)))
        elif tok.type == DIDSLLexer.EnvKeyIdentifier:
            out.append(Ref(tok.text, token_location(tok, default_file)))
        return

    if skip_selects and isinstance(node, (DIDSLParser.SimpleSelectContext,
                                          DIDSLParser.SimpleSelectExprAsIDsContext,
                                          DIDSLParser.SelectOrderedTopNContext,
                                          DIDSLParser.SelectAggregateTopNContext)):
        return

    if isinstance(node, DIDSLParser.ScopedIdentifierContext):
        out.append(Ref(node.getText(), token_location(node.start, default_file)))
        return

    if isinstance(node, DIDSLParser.WindowFuncExprContext):
        # BSL window functions (`sum(x) over (partition by k order by t desc)`)
        # name their columns with bare identifierOrKW, which is not a
        # scopedIdentifier - every such position here is a column read.
        _walk_window(node, out, default_file)
        return

    if isinstance(node, DIDSLParser.FunctionCallContext):
        # read the arguments, not the callee
        args = node.funcArgs()
        if args is not None:
            _walk(args, out, default_file, skip_selects)
        return

    for i in range(node.getChildCount()):
        _walk(node.getChild(i), out, default_file, skip_selects)


def _walk_window(node, out: List[Ref], default_file: str) -> None:
    if isinstance(node, TerminalNode):
        return
    if isinstance(node, DIDSLParser.IdentifierOrKWContext):
        out.append(Ref(node.getText(), token_location(node.start, default_file)))
        return
    if isinstance(node, DIDSLParser.ScopedIdentifierContext):
        out.append(Ref(node.getText(), token_location(node.start, default_file)))
        return
    for i in range(node.getChildCount()):
        _walk_window(node.getChild(i), out, default_file)


def select_parts(ctx) -> dict:
    """Split a `select ... from X where ...` into projection / source / filter."""
    if isinstance(ctx, DIDSLParser.SimpleSelectContext):
        projections = list(ctx.anyExpression())
        cache_object = ctx.CACHE() is not None
    elif isinstance(ctx, DIDSLParser.SimpleSelectExprAsIDsContext):
        projections = [e for e in (ctx.exprAsIDs().exprAsID() if ctx.exprAsIDs() else [])]
        cache_object = False
    else:
        return {}
    return {
        "projections": projections,
        "source": ctx.anyIdentifier().getText() if ctx.anyIdentifier() else None,
        "filter": ctx.filterExpression(),
        "cache_object": cache_object,
    }


def find_selects(ctx) -> List[object]:
    """Every `select ... from ...` nested anywhere in a subtree."""
    found: List[object] = []

    def rec(node):
        if node is None or isinstance(node, TerminalNode):
            return
        if isinstance(node, (DIDSLParser.SimpleSelectContext,
                             DIDSLParser.SimpleSelectExprAsIDsContext)):
            found.append(node)
            return
        for i in range(node.getChildCount()):
            rec(node.getChild(i))

    rec(ctx)
    return found
