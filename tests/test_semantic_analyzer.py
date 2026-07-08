import pytest

from markpresent.ast_nodes import BulletItem, BulletList, CodeBlock, Deck, LayoutDirective, Slide
from markpresent.parser import Parser
from markpresent.semantic_analyzer import SemanticAnalyzer, SemanticError


def test_semantic_analyzer_accepts_valid_deck():
    deck = Parser.from_text(
        """::layout:title-content::
# Valid
- Parent
  - Child
```python
print("ok")
```
"""
    )

    SemanticAnalyzer().analyze(deck)


def test_semantic_analyzer_rejects_unknown_layout_with_location():
    deck = Deck(
        slides=[
            Slide(blocks=[LayoutDirective(raw="::layout:unknown::", line=7, column=3)])
        ]
    )

    with pytest.raises(SemanticError) as excinfo:
        SemanticAnalyzer().analyze(deck)

    assert excinfo.value.line == 7
    assert excinfo.value.column == 3
    assert "Unknown layout 'unknown'" in str(excinfo.value)


def test_semantic_analyzer_rejects_unrecognized_code_language():
    deck = Deck(slides=[Slide(blocks=[CodeBlock(language="brainfuck", code="+", line=2, column=1)])])

    with pytest.raises(SemanticError) as excinfo:
        SemanticAnalyzer().analyze(deck)

    assert excinfo.value.line == 2
    assert "Unrecognized code language" in str(excinfo.value)


def test_semantic_analyzer_rejects_bullet_depth_over_limit():
    nested = BulletItem(
        "one",
        children=[
            BulletItem(
                "two",
                children=[BulletItem("three", children=[BulletItem("four")])],
            )
        ],
    )
    deck = Deck(slides=[Slide(blocks=[BulletList(items=[nested], line=1, column=1)])])

    with pytest.raises(SemanticError) as excinfo:
        SemanticAnalyzer(max_bullet_list_depth=3).analyze(deck)

    assert "Bullet list nesting too deep" in str(excinfo.value)
