from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .ast_nodes import (
    BulletItem,
    BulletList,
    CodeBlock,
    Deck,
    Heading,
    LayoutDirective,
    Slide,
    SpeakerNote,
)
from .errors import ParseError
from .lexer import Lexer
from .tokens import Token, TokenType


class Parser:
    """Recursive-descent parser for MarkPresent.

    This parser consumes the token stream produced by markpresent.lexer.Lexer.
    It builds a Deck AST containing Slide nodes.

    Parsing is intentionally conservative: unknown sequences are represented as TEXT-like
    structures where possible.
    """

    def __init__(self, tokens: List[Token]):
        self.tokens = tokens
        self.pos = 0

        # Slide context
        self._current_slide_blocks: List[object] = []
        self._current_slide_note: Optional[SpeakerNote] = None

    @classmethod
    def from_text(cls, text: str) -> Deck:
        tokens = Lexer().tokenize(text)
        return cls(tokens).parse()

    # --- token helpers ---

    def _peek(self) -> Token:
        if self.pos >= len(self.tokens):
            # Should not happen because lexer emits EOF.
            return self.tokens[-1]
        return self.tokens[self.pos]

    def _advance(self) -> Token:
        tok = self._peek()
        self.pos += 1
        return tok

    def _match(self, ttype: TokenType) -> bool:
        if self._peek().type == ttype:
            self._advance()
            return True
        return False

    def _expect(self, ttype: TokenType) -> Token:
        tok = self._peek()
        if tok.type != ttype:
            raise ParseError(
                f"Expected {ttype.name}, got {tok.type.name}",
                line=tok.line,
                column=tok.column,
            )
        return self._advance()

    # --- parsing entry ---

    def parse(self) -> Deck:
        slides: List[Slide] = []

        # Initialize with an implicit slide until the first explicit divider.
        self._current_slide_blocks = []
        self._current_slide_note = None
        saw_any_content = False

        while self._peek().type != TokenType.EOF:
            tok = self._peek()

            if tok.type == TokenType.SLIDE_DIVIDER:
                # finalize current slide
                slides.append(
                    Slide(blocks=self._current_slide_blocks, speaker_note=self._current_slide_note)
                )
                self._current_slide_blocks = []
                self._current_slide_note = None
                saw_any_content = True
                self._advance()
                continue

            # Disallow bullet-like items outside a slide context.
            # Since we always have an implicit slide, this only applies if empty document rules
            # are enforced later. For now, we allow empty slides.

            block = self._parse_block()
            if block is not None:
                saw_any_content = True
                if isinstance(block, SpeakerNote):
                    self._current_slide_note = block
                    continue
                # type: ignore[arg-type]
                self._current_slide_blocks.append(block)

        # finalize last slide
        if saw_any_content or self._current_slide_blocks or self._current_slide_note is not None:
            slides.append(
                Slide(blocks=self._current_slide_blocks, speaker_note=self._current_slide_note)
            )

        return Deck(slides=slides)

    def _parse_block(self):
        tok = self._peek()

        if tok.type == TokenType.NOTE:
            return self._parse_speaker_note()

        if tok.type == TokenType.LAYOUT_DIRECTIVE:
            return self._parse_layout_directive()

        if tok.type == TokenType.CODE_BLOCK_START:
            return self._parse_code_block()

        if tok.type == TokenType.HEADING:
            return self._parse_heading()

        if tok.type == TokenType.BULLET:
            return self._parse_bullet_list_item_as_list()

        if tok.type == TokenType.TEXT:
            # Base Markdown is not fully implemented in this stage.
            # We treat consecutive TEXT tokens as separate TEXT-like blocks? For now, we ignore them
            # unless we can classify as bullet list or heading.
            # Represent as a Heading? No.
            # We'll consume a run of TEXT and drop it (renderer stage can rework).
            return self._consume_text_placeholder()

        # Should not happen
        raise ParseError(
            f"Unexpected token: {tok.type.name}", line=tok.line, column=tok.column
        )

    # --- specific constructs ---

    def _parse_heading(self) -> Heading:
        tok = self._expect(TokenType.HEADING)
        # lexer stores heading text in value, but level is not currently provided by lexer.
        # default to level 1.
        return Heading(level=1, text=tok.value, line=tok.line, column=tok.column)

    def _parse_bullet_list_item_as_list(self) -> BulletList:
        # Consecutive BULLET tokens become a nested list based on indentation column.
        flat_items: list[BulletItem] = []
        while self._peek().type == TokenType.BULLET:
            t = self._advance()
            flat_items.append(BulletItem(text=t.value, line=t.line, column=t.column))

        if not flat_items:
            raise ParseError("Expected bullet item", line=self._peek().line, column=self._peek().column)

        items: list[BulletItem] = []
        stack: list[BulletItem] = []
        for item in flat_items:
            while stack and (item.column or 1) <= (stack[-1].column or 1):
                stack.pop()

            if stack:
                stack[-1].children.append(item)
            else:
                items.append(item)

            stack.append(item)

        first = flat_items[0]
        return BulletList(items=items, line=first.line, column=first.column)

    def _parse_code_block(self) -> CodeBlock:
        start = self._expect(TokenType.CODE_BLOCK_START)
        lang = start.value

        # Lexer emits CODE_FENCE_END then resumes.
        code_lines: List[str] = []
        while True:
            tok = self._peek()
            if tok.type == TokenType.CODE_FENCE_END:
                self._advance()
                break
            if tok.type == TokenType.EOF:
                raise ParseError("Unterminated code block", line=tok.line, column=tok.column)

            # We treat everything inside code as raw text tokens.
            if tok.type == TokenType.TEXT:
                inside = self._advance().value
                code_lines.append(inside)
            else:
                # If lexer produces other tokens inside code, treat as error.
                raise ParseError(
                    f"Unexpected token inside code block: {tok.type.name}",
                    line=tok.line,
                    column=tok.column,
                )

        # Join with newlines (fidelity).
        code = "\n".join(code_lines)
        return CodeBlock(language=lang, code=code, line=start.line, column=start.column)

    def _parse_layout_directive(self) -> LayoutDirective:
        tok = self._expect(TokenType.LAYOUT_DIRECTIVE)
        # Keep raw; later stages can parse layout_key/spec.
        return LayoutDirective(raw=tok.value, line=tok.line, column=tok.column)

    def _parse_speaker_note(self) -> SpeakerNote:
        # Lexer emits NOTE marker as a NOTE token, then subsequent TEXT tokens until it exits note.
        marker = self._expect(TokenType.NOTE)
        lines: List[str] = []

        # Collect until we hit a token that is not TEXT.
        while self._peek().type == TokenType.TEXT:
            t = self._advance()
            # In lexer, note body lines are emitted as TEXT tokens; keep raw.
            lines.append(t.value)

        note = SpeakerNote(lines=lines, line=marker.line, column=marker.column)
        # Attach note to current slide context by caller.
        # However _parse_block is responsible for adding to blocks list; we will
        # special-case in parse() to attach note instead.
        return note

    def _consume_text_placeholder(self):
        # Consume one TEXT token and do not add a structured node.
        t = self._expect(TokenType.TEXT)
        # Attach speaker note / layout handled elsewhere.
        # Return None to skip adding placeholder nodes.
        if self._current_slide_note is not None:
            # no-op
            pass
        return None

