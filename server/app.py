from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, TypeVar

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from markpresent.ast_nodes import Deck, LayoutDirective
from markpresent.codegen.css_generator import CSSGenerator
from markpresent.codegen.html_generator import HTMLGenerator
from markpresent.codegen.js_generator import JSGenerator
from markpresent.errors import LexError, ParseError
from markpresent.lexer import Lexer
from markpresent.parser import Parser
from markpresent.semantic_analyzer import SemanticAnalyzer, SemanticError
from server.db import ensure_indexes, ping_database, save_compilation


T = TypeVar("T")
WEBUI_DIR = Path(__file__).resolve().parents[1] / "webui"
EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "examples"


app = FastAPI(title="MarkPresent Compiler API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8000",
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    status = ping_database()
    if status["connected"]:
        ensure_indexes()


@dataclass
class CompilerStageError(Exception):
    stage: str
    message: str
    line: int | None = None


def _run_stage(
    stage: str,
    action: Callable[[], T],
    expected_error: type[BaseException],
) -> T:
    try:
        return action()
    except expected_error as exc:
        raise CompilerStageError(
            stage=stage,
            message=str(exc),
            line=getattr(exc, "line", None),
        ) from exc


def _layout_directives(deck: Deck) -> list[LayoutDirective]:
    directives: list[LayoutDirective] = []
    for slide in deck.slides:
        for block in slide.blocks:
            if isinstance(block, LayoutDirective):
                directives.append(block)
    return directives


def compile_markdown(markdown: str) -> dict[str, str]:
    tokens = _run_stage("lexer", lambda: Lexer().tokenize(markdown), LexError)
    deck = _run_stage("parser", lambda: Parser(tokens).parse(), ParseError)
    _run_stage(
        "semantic_analyzer",
        lambda: SemanticAnalyzer().analyze(deck),
        SemanticError,
    )

    html = HTMLGenerator().generate_deck_html(deck)
    css = CSSGenerator().generate_css(
        layout_directives=_layout_directives(deck),
        deck_class=".markpresent-deck",
    )
    js = JSGenerator().generate_js()

    return {"html": html, "css": css, "js": js}


@app.post("/compile")
async def compile_endpoint(request: Request) -> dict[str, str]:
    markdown = ""
    try:
        markdown = (await request.body()).decode("utf-8")
        result = compile_markdown(markdown)
        compile_id = save_compilation(
            {
                "status": "success",
                "source": markdown,
                "html": result["html"],
                "css": result["css"],
                "js": result["js"],
            }
        )
        if compile_id is not None:
            result["compile_id"] = compile_id
        return result
    except UnicodeDecodeError as exc:
        save_compilation(
            {
                "status": "error",
                "source": markdown,
                "stage": "request",
                "message": f"Request body must be valid UTF-8: {exc}",
                "line": None,
            }
        )
        raise HTTPException(
            status_code=400,
            detail={
                "stage": "request",
                "message": f"Request body must be valid UTF-8: {exc}",
                "line": None,
            },
        ) from exc
    except CompilerStageError as exc:
        save_compilation(
            {
                "status": "error",
                "source": markdown,
                "stage": exc.stage,
                "message": exc.message,
                "line": exc.line,
            }
        )
        raise HTTPException(
            status_code=400,
            detail={
                "stage": exc.stage,
                "message": exc.message,
                "line": exc.line,
            },
        ) from exc


@app.get("/health/db")
def database_health() -> dict[str, object]:
    return ping_database()


if EXAMPLES_DIR.exists():
    app.mount("/examples", StaticFiles(directory=EXAMPLES_DIR), name="examples")

if WEBUI_DIR.exists():
    app.mount("/", StaticFiles(directory=WEBUI_DIR, html=True), name="webui")
