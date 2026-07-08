from markpresent.ast_nodes import BulletItem, BulletList, CodeBlock, Deck, Heading, LayoutDirective, Slide, SpeakerNote
from markpresent.codegen.css_generator import CSSGenerator
from markpresent.codegen.html_generator import HTMLGenerator
from markpresent.codegen.js_generator import JSGenerator


def test_html_generator_renders_deck_content_and_escapes_html():
    deck = Deck(
        slides=[
            Slide(
                blocks=[
                    LayoutDirective(raw="::layout:title-content::"),
                    Heading(level=1, text="Demo <Title>"),
                    BulletList(
                        items=[
                            BulletItem(
                                "Parent",
                                children=[BulletItem("Child & detail")],
                            )
                        ]
                    ),
                    CodeBlock(language="html", code='<section class="x"></section>'),
                ],
                speaker_note=SpeakerNote(lines=["private note"]),
            )
        ]
    )

    html = HTMLGenerator().generate_deck_html(deck, title="Deck <Name>")

    assert "<title>Deck &lt;Name&gt;</title>" in html
    assert 'class="slide layout-title-content"' in html
    assert "Demo &lt;Title&gt;" in html
    assert "<li>Parent<ul><li>Child &amp; detail</li></ul></li>" in html
    assert "&lt;section class=&quot;x&quot;&gt;&lt;/section&gt;" in html
    assert "speaker-notes" in html


def test_css_generator_includes_base_responsive_and_layout_css():
    css = CSSGenerator().generate_css(
        layout_directives=[
            LayoutDirective(raw="::layout:title-content::"),
            LayoutDirective(raw="::layout:two-column::"),
        ],
        deck_class=".markpresent-deck",
    )

    assert ".markpresent-deck .slide" in css
    assert ".markpresent-deck .layout-title-content" in css
    assert ".markpresent-deck .layout-two-column" in css
    assert "@media" in css


def test_js_generator_includes_navigation_notes_and_highlight_runtime():
    js = JSGenerator().generate_js()

    assert "function showSlide" in js
    assert "toggleNotes" in js
    assert "prevButton" in js
    assert "nextButton" in js
    assert "highlight.js" in js
