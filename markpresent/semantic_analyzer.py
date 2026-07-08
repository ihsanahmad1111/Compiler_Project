from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Set

from .ast_nodes import (
    BulletList,
    CodeBlock,
    Deck,
    LayoutDirective,
    Slide,
    SpeakerNote,
    AstNode,
    Heading,
)
from .errors import MarkPresentError


class SemanticError(MarkPresentError):
    """Raised when AST fails semantic validation."""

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


@dataclass
class SemanticIssue:
    message: str


class SemanticAnalyzer:
    """Walks the AST and validates MarkPresent-specific semantic constraints."""

    def __init__(
        self,
        *,
        allowed_layout_names: Optional[Set[str]] = None,
        max_bullet_list_depth: int = 4,
        recognized_languages: Optional[Set[str]] = None,
        default_recognized_languages: Optional[bool] = True,
    ) -> None:
        self.allowed_layout_names = allowed_layout_names or {
            "title-content",
            "two-column",
            "full-image",
        }
        self.max_bullet_list_depth = max_bullet_list_depth

        # If recognized_languages is not provided, accept a conservative set; otherwise
        # validate against it.
        if recognized_languages is None and default_recognized_languages:
            self.recognized_languages = {
                "python",
                "js",
                "javascript",
                "ts",
                "java",
                "c",
                "cpp",
                "c++",
                "rust",
                "go",
                "bash",
                "sh",
                "html",
                "css",
                "json",
                "sql",
                "text",
            }
        else:
            self.recognized_languages = recognized_languages

    def analyze(self, deck: Deck) -> None:
        # (3) no duplicate slide IDs
        # AST currently does not model slide IDs; enforce placeholder rule:
        # if slides are ever extended with ids, validate here.
        self._validate_no_duplicate_slide_ids(deck)

        for idx, slide in enumerate(deck.slides):
            self._validate_slide(slide, slide_index=idx)

    def _validate_slide(self, slide: Slide, *, slide_index: int) -> None:
        self._validate_layouts(slide)
        self._validate_code_blocks(slide)
        self._validate_bullet_depth(slide)

    def _validate_layouts(self, slide: Slide) -> None:
        for block in slide.blocks:
            if isinstance(block, LayoutDirective):
                # We only have raw directive now; attempt to extract layout name.
                # Expected raw starts with "::layout:" and includes ":" after key.
                key = self._extract_layout_key(block.raw)
                if key is None:
                    raise SemanticError(
                        "Invalid layout directive syntax; missing layout key",
                        line=block.line,
                        column=block.column,
                    )
                if key not in self.allowed_layout_names:
                    raise SemanticError(
                        f"Unknown layout '{key}'. Allowed: {sorted(self.allowed_layout_names)}",
                        line=block.line,
                        column=block.column,
                    )

    def _validate_code_blocks(self, slide: Slide) -> None:
        for block in slide.blocks:
            if isinstance(block, CodeBlock):
                if not block.language:
                    raise SemanticError(
                        "Code block missing language tag",
                        line=block.line,
                        column=block.column,
                    )
                if self.recognized_languages is not None:
                    lang = block.language.strip().lower()
                    if lang not in self.recognized_languages:
                        raise SemanticError(
                            f"Unrecognized code language '{block.language}'. Recognized: {sorted(self.recognized_languages)}",
                            line=block.line,
                            column=block.column,
                        )

    def _validate_bullet_depth(self, slide: Slide) -> None:
        # Parser currently produces flat BulletList nodes without nesting.
        # Still validate depth by recursively checking nested BulletList nodes.
        def depth(node: object, current: int) -> int:
            if isinstance(node, BulletList):
                maxd = current
                for item in node.items:
                    maxd = max(maxd, item_depth(item, current))
                return maxd
            return current

        def item_depth(item: object, current: int) -> int:
            children = getattr(item, "children", [])
            if not children:
                return current
            return max(item_depth(child, current + 1) for child in children)

        for block in slide.blocks:
            if isinstance(block, BulletList):
                d = depth(block, 1)
                if d > self.max_bullet_list_depth:
                    raise SemanticError(
                        f"Bullet list nesting too deep (depth={d}, max={self.max_bullet_list_depth})",
                        line=block.line,
                        column=block.column,
                    )

    def _validate_no_duplicate_slide_ids(self, deck: Deck) -> None:
        # Placeholder: no slide IDs in current AST.
        return

    def _extract_layout_key(self, raw: str) -> Optional[str]:
        # raw examples:
        #   ::layout:title-content::
        #   ::layout:title-content:title=...;content=...::
        if not raw.startswith("::layout:"):
            return None
        # Between ::layout: and the next :
        rest = raw[len("::layout:") :]
        if ":" not in rest:
            return None
        key, _ = rest.split(":", 1)
        # In ::layout:title-content:: the split gives "title-content" and trailing ":"...
        # but sometimes raw might end with :: directly; handle that.
        key = key.strip()
        if key.endswith(":"):
            key = key[:-1]
        return key or None

