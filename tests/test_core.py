"""Unit tests for pure-Python CommentCraft services, templates, and HTTP logic."""

from __future__ import annotations

import unittest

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
        self.assertIsNone(detect_language_from_filename("notes.txt"))
        self.assertIsNone(detect_language_from_filename("README"))

    def test_language_spec_fallback(self) -> None:
        self.assertEqual(get_language_spec("go").line_comment, "//")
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

    def test_go_structural_commenter_uses_double_slash(self) -> None:
        source = "func Double(x int) int {\n    return x * 2\n}\n"
        commented = generate_local_comments(source, "go", style="detailed")
        _, stats, _ = compute_diff_and_stats(source, commented, "go")
        self.assertTrue(stats.original_preserved)
        self.assertGreaterEqual(stats.added_comment_lines, 2)
        self.assertIn("//", commented)


class TestHighlighterAndTemplates(unittest.TestCase):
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

    def test_workspace_action_flow_and_multipart_upload(self) -> None:
        state = WorkspaceState()
        handle_workspace_action(state, "load_example:python-retry", None, None)
        self.assertIn("fetch_with_retry", state.code)
        self.assertEqual(state.language, "python")

        handle_workspace_action(state, "set_engine:local", state.code, state.language)
        handle_workspace_action(state, "generate", state.code, state.language)
        self.assertTrue(state.output)
        self.assertEqual(len(state.history), 1)
        self.assertEqual(state.error_message, "")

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


if __name__ == "__main__":
    unittest.main()
