"""Pure-Python syntax highlighter and diff statistics calculator (HTML-safe, zero JS)."""

from __future__ import annotations

import difflib
import html
import re
from dataclasses import dataclass

from services.languages import get_language_spec


@dataclass(frozen=True)
class DiffLine:
    kind: str  # "same" | "added" | "removed"
    orig_num: int | None
    new_num: int | None
    text: str


@dataclass(frozen=True)
class CommentStats:
    original_lines: int
    commented_lines: int
    added_comment_lines: int
    original_preserved: bool


_KEYWORDS: dict[str, set[str]] = {
    "python": {
        "False", "None", "True", "and", "as", "assert", "async", "await", "break",
        "class", "continue", "def", "del", "elif", "else", "except", "finally",
        "for", "from", "global", "if", "import", "in", "is", "lambda", "nonlocal",
        "not", "or", "pass", "raise", "return", "try", "while", "with", "yield",
    },
    "javascript": {
        "async", "await", "break", "case", "catch", "class", "const", "continue",
        "default", "delete", "do", "else", "export", "extends", "false", "finally",
        "for", "from", "function", "if", "import", "in", "instanceof", "let", "new",
        "null", "of", "return", "static", "super", "switch", "this", "throw", "true",
        "try", "typeof", "undefined", "var", "void", "while", "yield",
    },
    "typescript": {
        "any", "as", "async", "await", "boolean", "break", "case", "catch", "class",
        "const", "continue", "default", "else", "enum", "export", "extends", "false",
        "finally", "for", "from", "function", "if", "implements", "import", "in",
        "interface", "let", "new", "null", "number", "of", "private", "protected",
        "public", "readonly", "return", "static", "string", "super", "switch", "this",
        "throw", "true", "try", "type", "typeof", "undefined", "void", "while",
    },
    "java": {
        "abstract", "boolean", "break", "byte", "case", "catch", "char", "class",
        "continue", "default", "do", "double", "else", "enum", "extends", "false",
        "final", "finally", "float", "for", "if", "implements", "import", "int",
        "interface", "long", "new", "null", "package", "private", "protected",
        "public", "return", "short", "static", "super", "switch", "synchronized",
        "this", "throw", "throws", "true", "try", "void", "while",
    },
    "c++": {
        "auto", "bool", "break", "case", "catch", "char", "class", "const",
        "constexpr", "continue", "default", "delete", "do", "double", "else", "enum",
        "explicit", "false", "float", "for", "if", "inline", "int", "long",
        "namespace", "new", "nullptr", "override", "private", "protected", "public",
        "return", "short", "size_t", "static", "struct", "switch", "template",
        "this", "throw", "true", "try", "typename", "using", "virtual", "void",
        "while",
    },
    "c#": {
        "abstract", "async", "await", "bool", "break", "case", "catch", "class",
        "const", "continue", "decimal", "default", "double", "else", "enum", "false",
        "finally", "float", "for", "foreach", "if", "in", "int", "interface",
        "internal", "long", "namespace", "new", "null", "override", "private",
        "protected", "public", "readonly", "return", "static", "string", "struct",
        "switch", "this", "throw", "true", "try", "using", "var", "virtual", "void",
        "while",
    },
    "go": {
        "break", "case", "chan", "const", "continue", "default", "defer", "else",
        "fallthrough", "false", "for", "func", "go", "goto", "if", "import", "int",
        "interface", "make", "map", "nil", "package", "range", "return", "select",
        "string", "struct", "switch", "true", "type", "var",
    },
    "ruby": {
        "BEGIN", "END", "alias", "and", "begin", "break", "case", "class", "def",
        "do", "else", "elsif", "end", "ensure", "false", "for", "if", "in", "module",
        "next", "nil", "not", "or", "redo", "rescue", "retry", "return", "self",
        "super", "then", "true", "undef", "unless", "until", "when", "while", "yield",
    },
}

_TOKEN_RE = re.compile(
    r'(?P<string>"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`)'
    r"|(?P<number>\b\d+(?:_\d+)*(?:\.\d+)?\b)"
    r"|(?P<ident>\b[A-Za-z_][A-Za-z0-9_]*\b)"
)


def is_comment_line(line: str, language: str) -> bool:
    """Return True if the line is primarily a comment in the target language."""
    spec = get_language_spec(language)
    stripped = line.lstrip()
    if not stripped:
        return False
    if stripped.startswith(spec.line_comment):
        return True
    if spec.line_comment == "//" and stripped.startswith(("/*", "*", "*/")):
        return True
    if language == "python" and stripped.startswith(('"""', "'''")):
        return True
    return False


def highlight_line_html(line: str, language: str) -> str:
    """Tokenize a single code line into safe HTML spans."""
    if not line:
        return "&nbsp;"

    spec = get_language_spec(language)
    keywords = _KEYWORDS.get(language, set())

    # Split trailing line comment (outside strings) cleanly
    code_part = line
    comment_part = ""
    comment_prefix = spec.line_comment

    in_quote: str | None = None
    escaped = False
    i = 0
    while i < len(line):
        ch = line[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if in_quote:
            if ch == "\\":
                escaped = True
            elif ch == in_quote:
                in_quote = None
            i += 1
            continue
        if ch in ('"', "'", "`"):
            in_quote = ch
            i += 1
            continue
        if line.startswith(comment_prefix, i):
            code_part = line[:i]
            comment_part = line[i:]
            break
        i += 1

    out: list[str] = []
    pos = 0
    for match in _TOKEN_RE.finditer(code_part):
        start, end = match.span()
        if start > pos:
            out.append(html.escape(code_part[pos:start]))
        token = match.group(0)
        kind = match.lastgroup
        escaped_tok = html.escape(token)
        if kind == "string":
            out.append(f'<span class="tok-str">{escaped_tok}</span>')
        elif kind == "number":
            out.append(f'<span class="tok-num">{escaped_tok}</span>')
        elif kind == "ident":
            if token in keywords:
                out.append(f'<span class="tok-kw">{escaped_tok}</span>')
            elif token[:1].isupper() and any(c.islower() for c in token[1:]):
                out.append(f'<span class="tok-type">{escaped_tok}</span>')
            else:
                out.append(escaped_tok)
        pos = end

    if pos < len(code_part):
        out.append(html.escape(code_part[pos:]))

    if comment_part:
        out.append(f'<span class="tok-com">{html.escape(comment_part)}</span>')

    return "".join(out) or "&nbsp;"


def compute_diff_and_stats(
    original: str, commented: str, language: str
) -> tuple[list[DiffLine], CommentStats, set[int]]:
    """Compare original and commented code to produce diff rows, stats, and added line numbers."""
    orig_lines = original.splitlines()
    new_lines = commented.splitlines()

    matcher = difflib.SequenceMatcher(a=orig_lines, b=new_lines, autojunk=False)
    diff_rows: list[DiffLine] = []
    added_line_numbers: set[int] = set()
    added_comment_count = 0
    removed_non_empty = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                diff_rows.append(
                    DiffLine(
                        kind="same",
                        orig_num=i1 + offset + 1,
                        new_num=j1 + offset + 1,
                        text=new_lines[j1 + offset],
                    )
                )
        elif tag == "insert":
            for j in range(j1, j2):
                line_num = j + 1
                added_line_numbers.add(line_num)
                if is_comment_line(new_lines[j], language):
                    added_comment_count += 1
                diff_rows.append(
                    DiffLine(kind="added", orig_num=None, new_num=line_num, text=new_lines[j])
                )
        elif tag == "delete":
            for i in range(i1, i2):
                if orig_lines[i].strip():
                    removed_non_empty += 1
                diff_rows.append(
                    DiffLine(kind="removed", orig_num=i + 1, new_num=None, text=orig_lines[i])
                )
        elif tag == "replace":
            for i in range(i1, i2):
                if orig_lines[i].strip():
                    removed_non_empty += 1
                diff_rows.append(
                    DiffLine(kind="removed", orig_num=i + 1, new_num=None, text=orig_lines[i])
                )
            for j in range(j1, j2):
                line_num = j + 1
                added_line_numbers.add(line_num)
                if is_comment_line(new_lines[j], language):
                    added_comment_count += 1
                diff_rows.append(
                    DiffLine(kind="added", orig_num=None, new_num=line_num, text=new_lines[j])
                )

    stats = CommentStats(
        original_lines=len(orig_lines),
        commented_lines=len(new_lines),
        added_comment_lines=added_comment_count,
        original_preserved=(removed_non_empty == 0),
    )
    return diff_rows, stats, added_line_numbers
