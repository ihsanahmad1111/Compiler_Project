from __future__ import annotations

from pathlib import Path
from typing import Optional


class JSGenerator:
    """Emit vanilla JS runtime for slide decks.

    Requirements supported:
    - slide navigation (arrow keys + click)
    - CSS-based transition animations
    - toggleable speaker notes panel
    - syntax highlighting initialization (highlight.js via CDN or a light fallback)

    The emitted JS is inspired by (and optionally can be based on) the template
    markpresent/templates/runtime.js.
    """

    def __init__(self, *, runtime_js_path: Optional[str] = None):
        if runtime_js_path is None:
            runtime_js_path = str(
                Path(__file__).resolve().parents[2]
                / "markpresent"
                / "templates"
                / "runtime.js"
            )
        self.runtime_js_path = runtime_js_path

    def generate_js(self, *, highlight_js_cdn: str = "https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js") -> str:
        base = self._load_base_runtime()
        return base + "\n" + self._runtime_impl(highlight_js_cdn=highlight_js_cdn)

    def _load_base_runtime(self) -> str:
        p = Path(self.runtime_js_path)
        if p.exists():
            return p.read_text(encoding="utf-8").rstrip()
        return ""

    def _runtime_impl(self, *, highlight_js_cdn: str) -> str:
        # Note: This generator expects the HTMLGenerator to create:
        # - <section class="slide" data-slide-index="N">...</section>
        # - <aside class="speaker-notes" ...>...</aside>
        return f"""
(function() {{
  function qs(sel) {{ return document.querySelector(sel); }}
  function qsa(sel) {{ return Array.prototype.slice.call(document.querySelectorAll(sel)); }}

  var deckRoot = document.body;
  var slides = qsa('section.slide');
  var currentIndex = 0;
  var counter = qs('.mp-counter');
  var prevButton = qs('[data-action="prev"]');
  var nextButton = qs('[data-action="next"]');
  var notesButton = qs('[data-action="notes"]');

  function clamp(n, a, b) {{ return Math.max(a, Math.min(b, n)); }}

  function showSlide(index) {{
    if (!slides.length) return;
    index = clamp(index, 0, slides.length - 1);
    currentIndex = index;

    slides.forEach(function(s, i) {{
      // Use CSS classes for transitions/visibility.
      if (i === currentIndex) {{
        s.classList.add('is-active');
        s.classList.remove('is-inactive');
        s.style.display = 'block';
      }} else {{
        s.classList.remove('is-active');
        s.classList.add('is-inactive');
        s.style.display = 'none';
      }}
    }});

    if (counter) {{
      counter.textContent = String(currentIndex + 1) + ' / ' + String(slides.length);
    }}
  }}

  function next() {{ showSlide(currentIndex + 1); }}
  function prev() {{ showSlide(currentIndex - 1); }}

  window.MarkPresentDeck = {{
    next: next,
    prev: prev,
    showSlide: showSlide,
    currentIndex: function() {{ return currentIndex; }},
    slideCount: function() {{ return slides.length; }}
  }};

  if (prevButton) {{
    prevButton.addEventListener('click', function(ev) {{
      ev.stopPropagation();
      prev();
    }});
  }}

  if (nextButton) {{
    nextButton.addEventListener('click', function(ev) {{
      ev.stopPropagation();
      next();
    }});
  }}

  if (notesButton) {{
    notesButton.addEventListener('click', function(ev) {{
      ev.stopPropagation();
      toggleNotes();
    }});
  }}

  // Click navigation: left half -> prev, right half -> next.
  deckRoot.addEventListener('click', function(ev) {{
    if (!slides.length) return;
    var w = window.innerWidth || document.documentElement.clientWidth;
    var x = ev.clientX || 0;
    if (x < w / 2) prev(); else next();
  }});

  // Arrow key navigation.
  window.addEventListener('keydown', function(ev) {{
    if (ev.key === 'ArrowRight' || ev.key === 'PageDown' || ev.key === ' ') {{
      ev.preventDefault();
      next();
    }} else if (ev.key === 'ArrowLeft' || ev.key === 'PageUp') {{
      ev.preventDefault();
      prev();
    }} else if (ev.key === 'n' || ev.key === 'N') {{
      toggleNotes();
    }}
  }});

  // Speaker notes toggle.
  var notesVisible = false;
  function toggleNotes() {{
    notesVisible = !notesVisible;
    var asides = qsa('aside.speaker-notes');
    asides.forEach(function(a) {{
      if (notesVisible) a.style.display = 'block';
      else a.style.display = 'none';
    }});
  }}

  // Initial setup.
  slides.forEach(function(s, i) {{
    s.style.display = i === 0 ? 'block' : 'none';
  }});
  showSlide(0);

  // Syntax highlighting.
  function ensureHighlightJS() {{
    return new Promise(function(resolve) {{
      if (window.hljs) return resolve();

      // Load highlight.js from CDN if not already present.
      var existing = document.querySelector('script[data-hljs-cdn="1"]');
      if (!existing) {{
        var script = document.createElement('script');
        script.async = true;
        script.src = {highlight_js_cdn!r};
        script.setAttribute('data-hljs-cdn', '1');
        script.onload = function() {{ resolve(); }};
        script.onerror = function() {{ resolve(); }};
        document.head.appendChild(script);
      }} else {{
        // Script tag exists; try resolve after a brief delay.
        setTimeout(function() {{ resolve(); }}, 50);
      }}
    }});
  }}

  function applyHighlight() {{
    if (window.hljs) {{
      try {{ window.hljs.highlightAll(); }} catch (e) {{ /* ignore */ }}
    }} else {{
      // Lightweight fallback: do nothing.
    }}
  }}

  // Highlight immediately if possible.
  ensureHighlightJS().then(function() {{
    applyHighlight();
  }});
}})();
"""

