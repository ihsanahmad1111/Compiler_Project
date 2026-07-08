import pytest

from markpresent.errors import LexError
from markpresent.lexer import Lexer
from markpresent.tokens import TokenType


def test_lexer_tokenizes_supported_features():
    source = """# Title
- Parent
  - Child
```python
print("hi")
```
??note
speaker note
---slide---
::layout:title-content::
"""

    tokens = Lexer().tokenize(source)
    types = [token.type for token in tokens]

    assert types == [
        TokenType.HEADING,
        TokenType.BULLET,
        TokenType.BULLET,
        TokenType.CODE_BLOCK_START,
        TokenType.TEXT,
        TokenType.CODE_FENCE_END,
        TokenType.NOTE,
        TokenType.TEXT,
        TokenType.SLIDE_DIVIDER,
        TokenType.LAYOUT_DIRECTIVE,
        TokenType.EOF,
    ]
    assert tokens[0].value == "Title"
    assert tokens[2].value == "Child"
    assert tokens[2].column == 3
    assert tokens[3].value == "python"


def test_lexer_rejects_unterminated_code_block():
    with pytest.raises(LexError) as excinfo:
        Lexer().tokenize("```python\nprint('missing end')\n")

    assert excinfo.value.line == 3
    assert "Unterminated code block" in str(excinfo.value)


def test_lexer_rejects_layout_without_trailing_delimiter():
    with pytest.raises(LexError) as excinfo:
        Lexer().tokenize("::layout:title-content\n")

    assert excinfo.value.line == 1
    assert excinfo.value.column == 1
    assert "expected trailing" in str(excinfo.value)
