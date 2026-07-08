from __future__ import annotations

from pathlib import Path
import re
from typing import Optional

from markpresent.ast_nodes import (
    AstNode,
    BulletList,
    CodeBlock,
    Deck,
    Heading,
    LayoutDirective,
    Slide,
    SpeakerNote,
)


def _escape_html(s: str) -> str:
    # Basic escaping for safe HTML output.
    return (
        s.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


class HTMLGenerator:
    """Traverse a validated MarkPresent AST and emit HTML."""

    def __init__(self, *, base_template_path: Optional[str] = None):
        if base_template_path is None:
            base_template_path = str(
                Path(__file__).resolve().parents[2]
                / "markpresent"
                / "templates"
                / "base.html"
            )
        self.base_template_path = base_template_path

    def generate_deck_html(self, deck: Deck, *, title: str = "MarkPresent") -> str:
        template = self._load_base_template()
        slides_html = "\n".join(
            self._render_slide(slide, index=i)
            for i, slide in enumerate(deck.slides)
        )
        return (
            template.replace("{{title}}", _escape_html(title))
            .replace("{{slides}}", slides_html)
        )

    def write_deck_html(
        self, deck: Deck, *, output_path: str, title: str = "MarkPresent"
    ) -> None:
        html = self.generate_deck_html(deck, title=title)
        out = Path(output_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html, encoding="utf-8")

    def _render_slide(self, slide: Slide, *, index: int) -> str:
        blocks_html = "\n".join(self._render_node(b) for b in slide.blocks)
        classes = ["slide"]
        layout_class = self._layout_class(slide)
        if layout_class:
            classes.append(layout_class)

        note_html = ""
        if slide.speaker_note is not None:
            note_lines = "\n".join(slide.speaker_note.lines)
            note_html = (
                f"<aside class=\"speaker-notes\" aria-label=\"Speaker notes\">"
                f"<pre><code>{_escape_html(note_lines)}</code></pre>"
                f"</aside>"
            )

        return (
            f"<section class=\"{' '.join(classes)}\" data-slide-index=\"{index}\">"
            f"{blocks_html}"
            f"{note_html}"
            f"</section>"
        )

    def _render_node(self, node: AstNode) -> str:
        if isinstance(node, Heading):
            level = max(1, min(6, int(node.level)))
            return f"<h{level}>{_escape_html(node.text)}</h{level}>"

        if isinstance(node, BulletList):
            items_html = "\n".join(self._render_bullet_item(it) for it in node.items)
            return f"<ul>{items_html}</ul>"

        if isinstance(node, CodeBlock):
            lang = _escape_html(node.language or "")
            code = _escape_html(node.code)
            return f"<pre><code class=\"language-{lang}\">{code}</code></pre>"

        if isinstance(node, LayoutDirective):
            # Layout is applied by a later layout/template step; emit placeholder comment.
            return f"<!-- layout directive: {_escape_html(node.raw)} -->"

        if isinstance(node, SpeakerNote):
            note_lines = "\n".join(node.lines)
            return (
                "<aside class=\"speaker-notes\" aria-label=\"Speaker notes\">"
                f"<pre><code>{_escape_html(note_lines)}</code></pre>"
                "</aside>"
            )

        return ""

    def _layout_class(self, slide: Slide) -> str:
        for block in slide.blocks:
            if isinstance(block, LayoutDirective):
                match = re.search(r"::layout:([^:]+)::", block.raw)
                if match:
                    normalized = re.sub(r"\s+", "-", match.group(1).strip().lower())
                    if normalized:
                        return f"layout-{_escape_html(normalized)}"
        return ""

    def _render_bullet_item(self, item) -> str:
        children_html = ""
        if item.children:
            children_html = "<ul>" + "\n".join(
                self._render_bullet_item(child) for child in item.children
            ) + "</ul>"
        return f"<li>{_escape_html(item.text)}{children_html}</li>"

    def _load_base_template(self) -> str:
        path = Path(self.base_template_path)
        if path.exists():
            return path.read_text(encoding="utf-8")

        # Minimal HTML5 skeleton.
        return (
            "<!doctype html>\n"
            "<html lang=\"en\">\n"
            "<head>\n"
            "  <meta charset=\"utf-8\" />\n"
            "  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />\n"
            "  <title>{{title}}</title>\n"
            "</head>\n"
            "<body>\n"
            "  <main>\n"
            "    {{slides}}\n"
            "  </main>\n"
            "</body>\n"
            "</html>\n"
        )

