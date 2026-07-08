from __future__ import annotations

from dataclasses import dataclass
import re
from typing import List

from .errors import LexError
from .tokens import Token, TokenType


_SLIDE_DIVIDER = "---slide---"
_NOTE_MARKER = "??note"
_LAYOUT_PREFIX = "::layout:"


@dataclass
class _Line:
    text: str
    line_no: int


class Lexer:
    """A simple line-based lexer for MarkPresent custom Markdown extensions.

    It emits a flat sequence of tokens representing:
    - slide dividers
    - speaker note blocks
    - layout directives
    - fenced code blocks with language tags (start token + raw content + end)

    Other Markdown constructs are tokenized minimally as HEADING / BULLET / TEXT.
    """

    def __init__(self) -> None:
        # Regexes for common Markdown-ish constructs (kept intentionally conservative)
        self._heading_re = re.compile(r"^(#{1,6})\s+(.*)$")
        self._bullet_re = re.compile(r"^\s*[-*]\s+(.*)$")
        self._fence_start_re = re.compile(r"^```\s*(?P<lang>[A-Za-z_][A-Za-z0-9_.-]*)\s*$")
        self._fence_end_re = re.compile(r"^```\s*$")

    def tokenize(self, text: str) -> List[Token]:
        # Normalize newlines while preserving line count.
        text = text.replace("\r\n", "\n").replace("\r", "\n")
        lines = text.split("\n")

        tokens: List[Token] = []
        in_code_block = False
        code_lang: str | None = None

        i = 0
        while i < len(lines):
            line = lines[i]
            line_no = i + 1
            col = 1  # 1-based

            # EOF at end: if last line is empty due to trailing newline, it's fine.
            if not in_code_block:
                stripped = line.strip()

                # Slide divider: exact match for delimiter line.
                if stripped == _SLIDE_DIVIDER:
                    tokens.append(Token(TokenType.SLIDE_DIVIDER, _SLIDE_DIVIDER, line_no, col))
                    i += 1
                    continue

                # Layout directive: starts with ::layout: and ends with :: on same line.
                if stripped.startswith(_LAYOUT_PREFIX):
                    start_col = self._find_nonspace_column(line)
                    tokens.append(
                        self._lex_layout_directive(line, line_no, start_col)
                    )
                    i += 1
                    continue

                # Speaker notes: marker line begins with ??note (allow leading whitespace).
                if stripped.startswith(_NOTE_MARKER):
                    start_col = self._find_nonspace_column(line)
                    # capture marker token
                    tokens.append(Token(TokenType.NOTE, _NOTE_MARKER, line_no, start_col))
                    i += 1
                    # capture note body as TEXT lines until delimiter directive/code start/another note/EOF
                    body_start = i
                    while i < len(lines):
                        cur = lines[i]
                        cur_stripped = cur.strip()
                        cur_no = i + 1

                        # termination conditions
                        if cur_stripped == _SLIDE_DIVIDER:
                            break
                        if cur_stripped.startswith(_LAYOUT_PREFIX):
                            break
                        if self._fence_start_re.match(cur):
                            break
                        if cur_stripped.startswith(_NOTE_MARKER):
                            break
                        # If we hit an EOF (i == last line), body ends naturally.

                        # emit as TEXT (preserve original line)
                        body_col = 1
                        if cur:
                            body_col = self._find_nonspace_column(cur)
                        tokens.append(Token(TokenType.TEXT, cur, cur_no, body_col))
                        i += 1

                    # Add an explicit end marker? Not required by feedback; keep simple.
                    continue

                # Code fence start
                m = self._fence_start_re.match(line)
                if m:
                    start_col = self._find_nonspace_column(line)
                    code_lang = m.group("lang")
                    tokens.append(Token(TokenType.CODE_BLOCK_START, code_lang or "", line_no, start_col))
                    in_code_block = True
                    i += 1
                    continue

                # Minimal Markdown-ish tokenization
                hm = self._heading_re.match(line)
                if hm:
                    start_col = self._find_nonspace_column(line)
                    tokens.append(Token(TokenType.HEADING, hm.group(2).strip(), line_no, start_col))
                    i += 1
                    continue

                bm = self._bullet_re.match(line)
                if bm:
                    start_col = self._find_nonspace_column(line)
                    tokens.append(Token(TokenType.BULLET, bm.group(1).strip(), line_no, start_col))
                    i += 1
                    continue

                # Generic TEXT for all other lines
                if line != "":
                    text_col = self._find_nonspace_column(line)
                    tokens.append(Token(TokenType.TEXT, line, line_no, text_col))
                i += 1
                continue

            # In code block: look for closing ``` fence.
            if in_code_block:
                if self._fence_end_re.match(line):
                    end_col = self._find_nonspace_column(line)
                    tokens.append(Token(TokenType.CODE_FENCE_END, "```", line_no, end_col))
                    in_code_block = False
                    code_lang = None
                    i += 1
                    continue

                # otherwise emit code line as TEXT
                if line != "":
                    code_col = self._find_nonspace_column(line)
                    tokens.append(Token(TokenType.TEXT, line, line_no, code_col))
                else:
                    # keep blank lines as TEXT too for fidelity
                    tokens.append(Token(TokenType.TEXT, "", line_no, 1))
                i += 1
                continue

        if in_code_block:
            # Unclosed code fence.
            raise LexError("Unterminated code block: missing closing ```", line=len(lines), column=1)

        tokens.append(Token(TokenType.EOF, "", len(lines) if lines else 1, 1))
        return tokens

    def _lex_layout_directive(self, line: str, line_no: int, col: int) -> Token:
        # Layout syntax is currently line-based and must end with ::
        # Example: ::layout:title-content::
        # Example: ::layout:title-content:title=first_heading;content=all_paragraphs::
        stripped = line.strip()
        if not stripped.endswith("::"):
            raise LexError("Invalid layout directive: expected trailing '::'", line=line_no, column=col)

        # Keep full raw value (without leading/trailing whitespace) to let parser interpret later.
        return Token(TokenType.LAYOUT_DIRECTIVE, stripped, line_no, col)

    def _find_nonspace_column(self, line: str) -> int:
        # 1-based
        for idx, ch in enumerate(line):
            if ch not in (" ", "\t"):
                return idx + 1
        return 1

