from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


# --- Core document model ---


@dataclass(frozen=True)
class Deck:
    slides: List["Slide"]


@dataclass(frozen=True)
class Slide:
    # Blocks that should be rendered on this slide (excluding speaker notes).
    blocks: List["AstNode"] = field(default_factory=list)
    # Speaker notes attached to this slide (optional)
    speaker_note: Optional["SpeakerNote"] = None


# --- Base type (for typing only) ---


class AstNode:
    pass


# --- Content nodes ---


@dataclass(frozen=True)
class Heading(AstNode):
    level: int
    text: str
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass(frozen=True)
class BulletList(AstNode):
    items: List["BulletItem"]
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass(frozen=True)
class BulletItem(AstNode):
    text: str
    children: List["BulletItem"] = field(default_factory=list)
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass(frozen=True)
class CodeBlock(AstNode):
    language: str
    code: str
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass(frozen=True)
class SpeakerNote(AstNode):
    # Raw lines or a single string; lexer/parser can decide.
    lines: List[str]
    line: Optional[int] = None
    column: Optional[int] = None


@dataclass(frozen=True)
class LayoutDirective(AstNode):
    # Example raw value:
    #   ::layout:title-content:
    # ...::
    # or include mapping parts after title-content.
    raw: str

    # Optional parsed details (can be filled later by a layout parser).
    layout_key: Optional[str] = None
    spec: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None

