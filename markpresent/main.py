from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Callable, TypeVar


if __package__ in {None, ""}:
    # Support direct execution from either the repo root:
    #   python markpresent/main.py ...
    # or from inside markpresent:
    #   python main.py ...
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from markpresent.ast_nodes import Deck, LayoutDirective
from markpresent.codegen.css_generator import CSSGenerator
from markpresent.codegen.html_generator import HTMLGenerator
from markpresent.codegen.js_generator import JSGenerator
from markpresent.errors import LexError, MarkPresentError, ParseError
from markpresent.lexer import Lexer
from markpresent.parser import Parser
from markpresent.semantic_analyzer import SemanticAnalyzer, SemanticError


T = TypeVar("T")


class StageFailed(Exception):
    def __init__(self, exit_code: int = 2) -> None:
        self.exit_code = exit_code


def _line_info(exc: BaseException) -> str:
    line = getattr(exc, "line", None)
    column = getattr(exc, "column", None)
    if line is None:
        return "line unavailable"
    if column is None:
        return f"line {line}"
    return f"line {line}, column {column}"


def _report_stage_error(stage: str, exc: BaseException) -> None:
    print(f"{stage} error: {_line_info(exc)}: {exc}", file=sys.stderr)


def _run_stage(
    stage: str,
    action: Callable[[], T],
    expected_errors: tuple[type[BaseException], ...],
) -> T:
    try:
        return action()
    except expected_errors as exc:
        _report_stage_error(stage, exc)
        raise StageFailed() from exc
    except Exception as exc:
        _report_stage_error(stage, exc)
        raise StageFailed() from exc


def _layout_directives(deck: Deck) -> list[LayoutDirective]:
    directives: list[LayoutDirective] = []
    for slide in deck.slides:
        for block in slide.blocks:
            if isinstance(block, LayoutDirective):
                directives.append(block)
    return directives


def _ensure_asset_links(html: str) -> str:
    if "style.css" not in html:
        html = html.replace(
            "</head>",
            '  <link rel="stylesheet" href="style.css" />\n</head>',
        )
    if "script.js" not in html:
        html = html.replace(
            "</body>",
            '  <script src="script.js"></script>\n</body>',
        )
    return html


def compile_file(input_path: Path, output_dir: Path, *, title: str) -> None:
    try:
        source = input_path.read_text(encoding="utf-8")
    except OSError as exc:
        _report_stage_error("input", exc)
        raise StageFailed(1) from exc

    tokens = _run_stage(
        "lexer",
        lambda: Lexer().tokenize(source),
        (LexError, MarkPresentError),
    )
    deck = _run_stage(
        "parser",
        lambda: Parser(tokens).parse(),
        (ParseError, MarkPresentError),
    )
    _run_stage(
        "semantic_analyzer",
        lambda: SemanticAnalyzer().analyze(deck),
        (SemanticError, MarkPresentError),
    )

    html = _run_stage(
        "html_generator",
        lambda: HTMLGenerator().generate_deck_html(deck, title=title),
        (MarkPresentError,),
    )
    css = _run_stage(
        "css_generator",
        lambda: CSSGenerator().generate_css(
            layout_directives=_layout_directives(deck),
            deck_class=".markpresent-deck",
        ),
        (MarkPresentError,),
    )
    js = _run_stage(
        "js_generator",
        lambda: JSGenerator().generate_js(),
        (MarkPresentError,),
    )

    html = _ensure_asset_links(html)

    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "index.html").write_text(html, encoding="utf-8")
        (output_dir / "style.css").write_text(css, encoding="utf-8")
        (output_dir / "script.js").write_text(js, encoding="utf-8")
    except OSError as exc:
        _report_stage_error("output", exc)
        raise StageFailed(1) from exc


def cmd_compile(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"input error: line unavailable: file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        compile_file(input_path, Path(args.output), title=args.title)
    except StageFailed as exc:
        return exc.exit_code

    return 0


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python main.py",
        description="Compile MarkPresent .mdp files into HTML/CSS/JS slide decks.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    compile_parser = subparsers.add_parser("compile", help="Compile a .mdp file")
    compile_parser.add_argument("input", help="Input .mdp file")
    compile_parser.add_argument(
        "-o",
        "--output",
        required=True,
        help="Output folder for index.html, style.css, and script.js",
    )
    compile_parser.add_argument("--title", default="MarkPresent", help="HTML document title")
    compile_parser.set_defaults(func=cmd_compile)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
