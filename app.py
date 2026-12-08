"""Pure-Python entrypoint for CommentCraft (Web Studio, Streamlit UI, and CLI)."""

from __future__ import annotations

import argparse
import pathlib
import sys

from services.commenter import generate_local_comments
from services.languages import LANGUAGES, detect_language_from_filename
from services.ollama import (
    OllamaAPIError,
    OllamaConnectionError,
    OllamaTimeoutError,
    build_prompt,
    call_ollama,
    strip_code_fence,
)
from services.settings import MAX_CODE_CHARS
from ui.app import is_running_in_streamlit, run_app


def run_cli(
    source_path: str,
    *,
    language: str | None = None,
    style: str = "balanced",
    engine: str = "local",
    output_path: str | None = None,
) -> int:
    """Comment a source file from the command line and print or save the result."""
    path = pathlib.Path(source_path)
    if not path.is_file():
        print(f"Error: file not found: {source_path}", file=sys.stderr)
        return 1

    code = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
    if not code.strip():
        print("Error: input file is empty.", file=sys.stderr)
        return 1
    if len(code) > MAX_CODE_CHARS:
        print(
            f"Error: file exceeds {MAX_CODE_CHARS:,} characters ({len(code):,}).",
            file=sys.stderr,
        )
        return 1

    resolved_lang = language or detect_language_from_filename(path.name) or "python"
    if resolved_lang not in LANGUAGES:
        resolved_lang = "python"

    if engine == "ollama":
        try:
            raw = call_ollama(build_prompt(code, resolved_lang, style=style))
            commented = strip_code_fence(raw)
        except (OllamaConnectionError, OllamaTimeoutError, OllamaAPIError) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 2
    else:
        commented = generate_local_comments(code, resolved_lang, style=style)

    if output_path:
        pathlib.Path(output_path).write_text(commented + "\n", encoding="utf-8")
    else:
        print(commented)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Create the argument parser for server and CLI modes."""
    parser = argparse.ArgumentParser(
        prog="commentcraft",
        description="CommentCraft — 100% pure-Python code comment generator.",
    )
    parser.add_argument("--host", default=None, help="Host interface for the Python web server.")
    parser.add_argument("--port", type=int, default=None, help="Port for the Python web server (default: 3000).")
    parser.add_argument("--cli", metavar="FILE", help="Comment a source file directly via CLI.")
    parser.add_argument(
        "--language",
        choices=LANGUAGES,
        default=None,
        help="Override auto-detected language for --cli mode.",
    )
    parser.add_argument(
        "--style",
        choices=("concise", "balanced", "detailed"),
        default="balanced",
        help="Comment density for --cli mode.",
    )
    parser.add_argument(
        "--engine",
        choices=("local", "ollama"),
        default="local",
        help="Commenting engine for --cli mode (default: local Python Analyzer).",
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="OUT_FILE",
        default=None,
        help="Write commented output to a file instead of stdout.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Dispatch to Streamlit, CLI mode, or the pure-Python HTTP web studio."""
    if is_running_in_streamlit():
        run_app()
        return 0

    args = build_parser().parse_args(argv)
    if args.cli:
        return run_cli(
            args.cli,
            language=args.language,
            style=args.style,
            engine=args.engine,
            output_path=args.output,
        )

    run_app(host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
