from __future__ import annotations

import re
from pathlib import Path
from typing import Dict, List, Optional

from markpresent.ast_nodes import LayoutDirective


def _stable_hash(s: str) -> str:
    # Simple deterministic hash for generating CSS class names.
    h = 0
    for ch in s:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return hex(h)[2:]


def _load_base_css(path: str) -> str:
    p = Path(path)
    if p.exists():
        return p.read_text(encoding="utf-8")
    return ""


def _layout_key_from_directive(raw: str) -> str:
    # Expected form:
    #   ::layout:title-content::
    # or with extra mapping parts
    # If parser hasn't filled in layout_key, extract from raw.
    # Keep it permissive.
    m = re.search(r"::layout:([^:]+)::", raw)
    if not m:
        return "unknown"
    return m.group(1).strip()


class CSSGenerator:
    """Generate theme CSS for MarkPresent decks.

    This generator is intentionally conservative: it derives a set of
    layout-specific CSS blocks from LayoutDirective nodes.

    Output is responsive (uses fluid sizing + media queries).
    """

    def __init__(
        self,
        *,
        base_css_path: Optional[str] = None,
        breakpoints: Optional[List[int]] = None,
    ) -> None:
        if base_css_path is None:
            base_css_path = str(
                Path(__file__).resolve().parents[2]
                / "markpresent"
                / "templates"
                / "theme_default.css"
            )
        self.base_css_path = base_css_path
        self.breakpoints = breakpoints or [480, 768, 1024]

    def generate_css(
        self,
        *,
        layout_directives: List[LayoutDirective],
        deck_class: str = "markpresent-deck",
    ) -> str:
        base_css = _load_base_css(self.base_css_path)

        # Collect layout keys.
        keys: List[str] = []
        for d in layout_directives:
            if d.layout_key:
                keys.append(d.layout_key)
            else:
                keys.append(_layout_key_from_directive(d.raw))

        # Deduplicate while preserving order.
        seen = set()
        unique_keys = []
        for k in keys:
            if k not in seen:
                unique_keys.append(k)
                seen.add(k)

        layout_css_blocks = []
        for k in unique_keys:
            layout_css_blocks.append(
                self._css_for_layout(layout_key=k, deck_class=deck_class)
            )

        responsive_css = self._responsive_css(deck_class=deck_class)

        # If no directives, still provide basic responsive scaling.
        return "\n".join(
            [base_css.strip(), responsive_css.strip(), *[b.strip() for b in layout_css_blocks if b.strip()]]
        ).strip() + "\n"

    def _responsive_css(self, *, deck_class: str) -> str:
        bp1, bp2, bp3 = self.breakpoints
        # Uses CSS variables for scalable typography.
        return f"""
:root {{
  --mp-scale: 1;
  --mp-font-base: calc(16px * var(--mp-scale));
  --mp-slide-pad: calc(48px * var(--mp-scale));
}}

{deck_class} .slide {{
  padding: var(--mp-slide-pad) !important;
}}

{deck_class} .slide h1,
{deck_class} .slide h2,
{deck_class} .slide h3,
{deck_class} .slide h4,
{deck_class} .slide h5,
{deck_class} .slide h6 {{
  line-height: 1.15;
}}

@media (max-width: {bp1}px) {{
  :root {{ --mp-scale: 0.85; }}
}}
@media (min-width: {bp1 + 1}px) and (max-width: {bp2}px) {{
  :root {{ --mp-scale: 0.95; }}
}}
@media (min-width: {bp2 + 1}px) and (max-width: {bp3}px) {{
  :root {{ --mp-scale: 1; }}
}}
@media (min-width: {bp3 + 1}px) {{
  :root {{ --mp-scale: 1.1; }}
}}
"""

    def _css_for_layout(self, *, layout_key: str, deck_class: str) -> str:
        # Map layout keys to class names / styling.
        # In a complete implementation, HTML generation would tag sections
        # with these classes. Here we only emit the CSS blocks.
        normalized = re.sub(r"\s+", "-", layout_key.strip().lower())
        scope = f"{deck_class} .layout-{normalized}" if normalized else deck_class

        if layout_key == "title-content":
            return f"""
{scope} {{
  display: grid;
  grid-template-rows: auto 1fr;
  row-gap: 0.5rem;
}}
{scope} h1, {scope} h2 {{
  margin: 0;
  font-size: clamp(1.6rem, 3vw, 3rem);
}}
{scope} .mp-content {{
  font-size: var(--mp-font-base);
}}
"""

        if layout_key == "two-column":
            return f"""
{scope} {{
  display: grid;
  grid-template-columns: 1fr 1fr;
  column-gap: 1.75rem;
  align-items: start;
}}

{scope} .mp-col {{
  min-width: 0;
}}

@media (max-width: {self.breakpoints[1]}px) {{
  {scope} {{
    grid-template-columns: 1fr;
    row-gap: 1.25rem;
  }}
}}
"""

        if layout_key in {"full-image", "full-image".replace("-", "_")}:  # permissive
            return f"""
{scope} {{
  display: grid;
  grid-template-rows: 1fr;
}}

{scope} .mp-full-image {{
  width: 100%;
  height: min(60vh, 560px);
  object-fit: cover;
  border-radius: 14px;
  box-shadow: 0 10px 28px rgba(0,0,0,0.18);
}}
"""

        # Default: still provide sane typography for unknown layouts.
        return f"""
{scope} {{
  font-size: var(--mp-font-base);
}}
"""

