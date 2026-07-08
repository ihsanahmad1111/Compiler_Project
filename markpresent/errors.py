from __future__ import annotations


class MarkPresentError(Exception):
    """Base class for MarkPresent-related errors."""


class LexError(MarkPresentError):
    """Raised when the lexer encounters invalid or unsupported token sequences."""

    def __init__(self, message: str, *, line: int | None = None, column: int | None = None):
        loc = []
        if line is not None:
            loc.append(f"line={line}")
        if column is not None:
            loc.append(f"column={column}")
        suffix = f" ({', '.join(loc)})" if loc else ""
        super().__init__(f"{message}{suffix}")
        self.line = line
        self.column = column


class ParseError(MarkPresentError):
    """Raised when the parser finds an invalid token sequence / structure."""

    def __init__(self, message: str, *, line: int | None = None, column: int | None = None):
        loc = []
        if line is not None:
            loc.append(f"line={line}")
        if column is not None:
            loc.append(f"column={column}")
        suffix = f" ({', '.join(loc)})" if loc else ""
        super().__init__(f"{message}{suffix}")
        self.line = line
        self.column = column

