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
#  Copied from ligameta-poc/bsllineage/bsllineage/parse.py by scripts/liga/sync_from_poc.py; edit the POC and re-sync.
"""ANTLR front end: lex + parse a DI DSL file into a parse tree.

Two things the generated parser does not give us for free:

* `include "other.dsl"` - the Java grammar splices the included file inside the
  lexer's nextToken() (see the @lexer::members block in Compiler's DIDSLLex.g4,
  which gen_parser.py strips).  IncludingLexer below does the same, and tags
  every token with the file it came from so locations stay meaningful.
* `didslStart` has no EOF at the end of the rule, so ANTLR happily stops at the
  first construct it cannot parse and reports success.  parse_text() checks that
  the token stream was consumed and reports the leftovers as an error.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import List, Optional

from antlr4 import CommonTokenStream, InputStream, Token
from antlr4.error.ErrorListener import ErrorListener

from metadata.generated.antlr.liga.bsl.DIDSLLexer import DIDSLLexer
from metadata.generated.antlr.liga.bsl.DIDSLParser import DIDSLParser
from .model import Diagnostic, Location


class IncludingLexer(DIDSLLexer):
    """DIDSLLexer that resolves `include "path"` by switching input streams."""

    def __init__(self, input_stream: InputStream, filename: str):
        super().__init__(input_stream)
        self.filename = filename
        self._stack: List[tuple] = []
        self.included_files: List[str] = []

    def nextToken(self) -> Token:
        token = super().nextToken()
        if token.type == DIDSLLexer.INCLUDE:
            token = self._do_include(token)
        while token.type == Token.EOF and self._stack:
            stream, filename = self._stack.pop()
            self.inputStream = stream
            self.filename = filename
            token = super().nextToken()
        token.filename = self.filename
        return token

    def _do_include(self, include_token: Token) -> Token:
        path_token = super().nextToken()
        if path_token.type != DIDSLLexer.StringLiteral:
            path_token.filename = self.filename
            return path_token
        rel = path_token.text.strip('"')
        base = os.path.dirname(self.filename) if self.filename else "."
        target = rel if os.path.isabs(rel) else os.path.join(base, rel)
        try:
            with open(target, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            # unresolvable include: skip it, the caller sees a diagnostic later
            nxt = super().nextToken()
            nxt.filename = self.filename
            return nxt
        self.included_files.append(target)
        self._stack.append((self.inputStream, self.filename))
        self.inputStream = InputStream(text)
        self.filename = target
        return self.nextToken()


class _CollectingErrorListener(ErrorListener):
    def __init__(self, filename: str):
        super().__init__()
        self.filename = filename
        self.errors: List[Diagnostic] = []

    def syntaxError(self, recognizer, offendingSymbol, line, column, msg, e):
        file = getattr(offendingSymbol, "filename", None) or self.filename
        self.errors.append(Diagnostic("error", f"syntax: {msg} (col {column})",
                                      Location(file, line)))


@dataclass
class ParseResult:
    tree: Optional[DIDSLParser.DidslStartContext]
    filename: str
    errors: List[Diagnostic] = field(default_factory=list)
    included_files: List[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors


def parse_text(text: str, filename: str = "<string>") -> ParseResult:
    lexer = IncludingLexer(InputStream(text), filename)
    listener = _CollectingErrorListener(filename)
    lexer.removeErrorListeners()
    lexer.addErrorListener(listener)
    stream = CommonTokenStream(lexer)
    parser = DIDSLParser(stream)
    parser.removeErrorListeners()
    parser.addErrorListener(listener)
    tree = parser.didslStart()

    leftover = parser.getCurrentToken()
    if leftover is not None and leftover.type != Token.EOF:
        listener.errors.append(Diagnostic(
            "error",
            f"unparsed input starting at {leftover.text!r} - "
            "the rest of the file was ignored",
            token_location(leftover, filename)))
    return ParseResult(tree, filename, listener.errors, lexer.included_files)


def parse_file(path: str) -> ParseResult:
    with open(path, encoding="utf-8") as fh:
        return parse_text(fh.read(), path)


# -- small helpers shared by the extractors --------------------------------

def token_location(token: Token, default_file: str = "") -> Location:
    return Location(getattr(token, "filename", None) or default_file, token.line)


def loc(ctx, default_file: str = "") -> Optional[Location]:
    """Location of a parse tree node (or token)."""
    if ctx is None:
        return None
    if isinstance(ctx, Token):
        return token_location(ctx, default_file)
    token = getattr(ctx, "start", None)
    if token is None and hasattr(ctx, "symbol"):
        token = ctx.symbol
    return token_location(token, default_file) if token is not None else None


def text_of(ctx) -> str:
    """Source text of a node, with original spacing restored where possible."""
    if ctx is None:
        return ""
    start = getattr(ctx, "start", None)
    stop = getattr(ctx, "stop", None)
    if start is not None and stop is not None and start.start <= stop.stop:
        try:
            return start.getInputStream().getText(start.start, stop.stop)
        except Exception:      # different streams after an include splice
            pass
    return ctx.getText()


def alias_of(expr_as_id) -> Optional[str]:
    """The `as <name>` alias of an `exprAsID`, or None when it is unaliased.

    BSL narrowed the rule to `anyExpression (AS Identifier)?` - the DI DSL it
    forked from allowed any keyword there (`AS identifierOrKW`).  Accept both so
    the extractors do not have to care which grammar generated the parser.
    """
    if expr_as_id is None:
        return None
    for accessor in ("Identifier", "identifierOrKW"):
        node = getattr(expr_as_id, accessor, None)
        if node is None:
            continue
        got = node()
        if got is not None:
            return got.getText()
    return None


def plain_name(text: str) -> Optional[str]:
    """`Sales` -> Sales, `foo(x)` -> None: only bare names can name a column."""
    if text and all(ch.isalnum() or ch == "_" for ch in text):
        return text
    return None


def unquote(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value
