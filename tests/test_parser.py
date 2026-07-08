import pytest

from markpresent.ast_nodes import BulletList, CodeBlock, Heading, LayoutDirective, SpeakerNote
from markpresent.errors import ParseError
from markpresent.parser import Parser
from markpresent.tokens import Token, TokenType


def test_parser_builds_slides_nested_bullets_code_layout_and_notes():
    source = """# First
- Parent
  - Child
```js
console.log("ok")
```
??note
first note
---slide---
::layout:title-content::
# Second
"""

    deck = Parser.from_text(source)

    assert len(deck.slides) == 2
    assert isinstance(deck.slides[0].blocks[0], Heading)
    assert deck.slides[0].blocks[0].text == "First"

    bullets = deck.slides[0].blocks[1]
    assert isinstance(bullets, BulletList)
    assert bullets.items[0].text == "Parent"
    assert bullets.items[0].children[0].text == "Child"

    code = deck.slides[0].blocks[2]
    assert isinstance(code, CodeBlock)
    assert code.language == "js"
    assert code.code == 'console.log("ok")'

    assert isinstance(deck.slides[0].speaker_note, SpeakerNote)
    assert deck.slides[0].speaker_note.lines == ["first note"]
    assert isinstance(deck.slides[1].blocks[0], LayoutDirective)


def test_parser_raises_parse_error_for_unexpected_token():
    tokens = [Token(TokenType.CODE_FENCE_END, "```", 1, 1), Token(TokenType.EOF, "", 1, 4)]

    with pytest.raises(ParseError) as excinfo:
        Parser(tokens).parse()

    assert excinfo.value.line == 1
    assert "Unexpected token" in str(excinfo.value)


def test_parser_raises_parse_error_for_bad_code_block_contents():
    tokens = [
        Token(TokenType.CODE_BLOCK_START, "python", 1, 1),
        Token(TokenType.HEADING, "not valid inside code", 2, 1),
        Token(TokenType.EOF, "", 2, 24),
    ]

    with pytest.raises(ParseError) as excinfo:
        Parser(tokens).parse()

    assert excinfo.value.line == 2
    assert "Unexpected token inside code block" in str(excinfo.value)
