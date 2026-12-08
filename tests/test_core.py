"""Unit tests for pure-Python CommentCraft services, templates, CLI, and HTTP logic."""

from __future__ import annotations

import pathlib
import tempfile
import unittest

import app
from services.commenter import generate_local_comments
from services.highlighter import compute_diff_and_stats, highlight_line_html
from services.languages import detect_language_from_filename, get_language_spec
from services.ollama import build_prompt, strip_code_fence
from ui.templates import WorkspaceState, render_page
from ui.web_server import handle_workspace_action, parse_multipart_upload


class TestLanguageRegistry(unittest.TestCase):
    def test_extension_detection(self) -> None:
        self.assertEqual(detect_language_from_filename("script.py"), "python")
        self.assertEqual(detect_language_from_filename("handler.ts"), "typescript")
        self.assertEqual(detect_language_from_filename("ring_buffer.cpp"), "c++")
        self.assertEqual(detect_language_from_filename("worker.go"), "go")
        self.assertEqual(detect_language_from_filename("invoice.rb"), "ruby")
        self.assertIsNone(detect_language_from_filename("notes.txt"))
        self.assertIsNone(detect_language_from_filename("README"))

    def test_language_spec_fallback_and_extensions(self) -> None:
        self.assertEqual(get_language_spec("go").line_comment, "//")
        self.assertEqual(get_language_spec("ruby").extension, "rb")
        self.assertEqual(get_language_spec("unknown").key, "python")


class TestOllamaService(unittest.TestCase):
    def test_build_prompt_preserves_code_and_language(self) -> None:
        code = "def add(a, b):\n    return a + b"
        prompt = build_prompt(code, "python", style="detailed")
        self.assertIn("python", prompt)
        self.assertIn(code, prompt)
        self.assertIn("parameters", prompt)

    def test_strip_code_fence(self) -> None:
        fenced = "```python\n# hi\nx = 1\n```"
        self.assertEqual(strip_code_fence(fenced), "# hi\nx = 1")
        plain = "x = 1"
        self.assertEqual(strip_code_fence(plain), "x = 1")


class TestPurePythonCommenter(unittest.TestCase):
    def test_python_ast_preserves_every_original_line(self) -> None:
        source = (
            "def compute_total(prices):\n"
            "    total = 0\n"
            "    for price in prices:\n"
            "        total += price\n"
            "    return total\n"
        )
        commented = generate_local_comments(source, "python", style="balanced")
        _, stats, _ = compute_diff_and_stats(source, commented, "python")
        self.assertTrue(stats.original_preserved)
        self.assertGreaterEqual(stats.added_comment_lines, 3)
        for line in source.splitlines():
            self.assertIn(line, commented.splitlines())

    def test_python_ast_places_comment_above_decorator_and_handles_with(self) -> None:
        source = (
            "class Reader:\n"
            "    @staticmethod\n"
            "    def load(path):\n"
            "        with open(path) as fh:\n"
            "            return fh.read()\n"
        )
        commented = generate_local_comments(source, "python", style="balanced")
        out_lines = commented.splitlines()
        dec_idx = out_lines.index("    @staticmethod")
        def_idx = out_lines.index("    def load(path):")
        self.assertTrue(out_lines[dec_idx - 1].lstrip().startswith("#"))
        self.assertEqual(def_idx, dec_idx + 1)
        self.assertTrue(any("context resource" in ln for ln in out_lines))

    def test_go_structural_commenter_uses_double_slash(self) -> None:
        source = "func Double(x int) int {\n    return x * 2\n}\n"
        commented = generate_local_comments(source, "go", style="detailed")
        _, stats, _ = compute_diff_and_stats(source, commented, "go")
        self.assertTrue(stats.original_preserved)
        self.assertGreaterEqual(stats.added_comment_lines, 2)
        self.assertIn("//", commented)


class TestHighlighterTemplatesAndCLI(unittest.TestCase):
    def test_highlighter_escapes_html_against_xss(self) -> None:
        raw = 'x = "<script>alert(1)</script>" # <img onerror=x>'
        rendered = highlight_line_html(raw, "python")
        self.assertNotIn("<script>", rendered)
        self.assertNotIn("<img", rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("tok-com", rendered)

    def test_rendered_html_contains_zero_script_tags(self) -> None:
        state = WorkspaceState()
        for view in ("workspace", "examples", "history", "setup"):
            doc = render_page(view, state)
            self.assertNotIn("<script", doc.lower())

    def test_workspace_action_flow_clear_history_and_multipart_upload(self) -> None:
        state = WorkspaceState()
        self.assertEqual(state.engine, "local")
        handle_workspace_action(state, "load_example:python-retry", None, None)
        self.assertIn("fetch_with_retry", state.code)
        self.assertEqual(state.language, "python")

        handle_workspace_action(state, "generate", state.code, state.language)
        self.assertTrue(state.output)
        self.assertEqual(len(state.history), 1)
        self.assertEqual(state.error_message, "")

        redirect = handle_workspace_action(state, "clear_history", None, None)
        self.assertEqual(redirect, "/?view=history")
        self.assertEqual(len(state.history), 0)

        boundary = "----TestBoundary123"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="source_file"; filename="demo.go"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "package main\n"
            f"\r\n--{boundary}--\r\n"
        ).encode("utf-8")
        parsed = parse_multipart_upload(f"multipart/form-data; boundary={boundary}", body)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed[0], "demo.go")
        self.assertEqual(parsed[1].decode("utf-8"), "package main\n")

    def test_cli_mode_writes_commented_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            src = pathlib.Path(tmpdir) / "sample.py"
            dst = pathlib.Path(tmpdir) / "sample_commented.py"
            src.write_text("def square(n):\n    return n * n\n", encoding="utf-8")
            rc = app.main(["--cli", str(src), "--style", "concise", "--output", str(dst)])
            self.assertEqual(rc, 0)
            result = dst.read_text(encoding="utf-8")
            self.assertIn("def square(n):", result)
            self.assertIn("#", result)

    def test_project_has_zero_js_or_ts_source_files(self) -> None:
        root = pathlib.Path(__file__).resolve().parent.parent
        forbidden_suffixes = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"}
        found = [
            p
            for p in root.rglob("*")
            if p.is_file()
            and not any(part.startswith(".") or part == "__pycache__" for part in p.relative_to(root).parts)
            and p.suffix.lower() in forbidden_suffixes
        ]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
