from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # Slide / directive constructs
    SLIDE_DIVIDER = auto()
    NOTE = auto()
    LAYOUT_DIRECTIVE = auto()

    # Code blocks
    CODE_BLOCK_START = auto()
    CODE_FENCE_END = auto()

    # Base Markdown elements (optional, for a token-based front-end)
    HEADING = auto()
    BULLET = auto()

    # Generic text chunks (fallback)
    TEXT = auto()

    # End of input
    EOF = auto()


@dataclass(frozen=True)
class Token:
    type: TokenType
    value: str
    line: int
    column: int

