"""Pure-Python deterministic code commenter (AST for Python, structural parser for other languages).

Guarantees that every original line of code is preserved verbatim while inserting
clear, idiomatic module, class, function, block, and inline comments.
"""

from __future__ import annotations

import ast
import re

from services.languages import get_language_spec


def _humanize_identifier(name: str) -> str:
    """Convert snake_case or camelCase identifier into readable words."""
    if not name:
        return "value"
    cleaned = name.strip("_") or name
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", cleaned)
    spaced = spaced.replace("_", " ").strip()
    return spaced.lower()


def _indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip(" \t"))]


def _comment_python_ast(code: str, style: str) -> str | None:
    """Annotate Python source using ast without mutating any original source line."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return None

    lines = code.splitlines()
    if not lines:
        return ""

    insert_before: dict[int, list[str]] = {}

    def add_before(lineno: int, comment_lines: list[str]) -> None:
        idx = max(0, lineno - 1)
        # Skip inserting duplicate comments if a comment already sits directly above
        if idx > 0 and lines[idx - 1].lstrip().startswith("#"):
            return
        insert_before.setdefault(idx, []).extend(comment_lines)

    # Module header comment
    first_code_idx = next(
        (i for i, ln in enumerate(lines) if ln.strip() and not ln.lstrip().startswith("#")),
        None,
    )
    if first_code_idx is not None and not lines[0].lstrip().startswith("#"):
        fn_names = [n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        cls_names = [n.name for n in tree.body if isinstance(n, ast.ClassDef)]
        summary_parts: list[str] = []
        if cls_names:
            summary_parts.append("classes: " + ", ".join(cls_names[:3]))
        if fn_names:
            summary_parts.append("functions: " + ", ".join(fn_names[:3]))
        if summary_parts:
            add_before(first_code_idx + 1, [f"# Module defining {'; '.join(summary_parts)}."])
        elif style != "concise":
            add_before(first_code_idx + 1, ["# Module implementation."])

    # Walk AST nodes for targeted, readable comments
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            target_lineno = node.decorator_list[0].lineno if node.decorator_list else node.lineno
            indent = _indent_of(lines[target_lineno - 1])
            methods = [
                n.name
                for n in node.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith("__")
            ]
            if methods and style != "concise":
                add_before(
                    target_lineno,
                    [f"{indent}# {node.name}: manages {_humanize_identifier(node.name)} ({', '.join(methods[:3])})."],
                )
            else:
                add_before(
                    target_lineno,
                    [f"{indent}# {node.name}: models {_humanize_identifier(node.name)} state and operations."],
                )

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            target_lineno = node.decorator_list[0].lineno if node.decorator_list else node.lineno
            indent = _indent_of(lines[target_lineno - 1])
            args = [a.arg for a in node.args.args if a.arg not in ("self", "cls")]
            if node.name == "__init__":
                arg_desc = f" with {', '.join(args[:3])}" if args else ""
                header = f"{indent}# Initialize instance state{arg_desc}."
            else:
                prefix = "Async" if isinstance(node, ast.AsyncFunctionDef) else "Handles"
                if args and style == "detailed":
                    header = f"{indent}# {prefix} {_humanize_identifier(node.name)} ({', '.join(args[:4])})."
                else:
                    header = f"{indent}# {prefix} {_humanize_identifier(node.name)}."
            comments = [header]
            if style == "detailed":
                has_return = any(
                    isinstance(child, ast.Return) and child.value is not None
                    for child in ast.walk(node)
                )
                comments.append(
                    f"{indent}# Returns computed result to the caller."
                    if has_return
                    else f"{indent}# Updates state or performs side effects in place."
                )
            add_before(target_lineno, comments)

        elif style in ("balanced", "detailed"):
            if isinstance(node, ast.For):
                indent = _indent_of(lines[node.lineno - 1])
                target = ast.unparse(node.target) if hasattr(ast, "unparse") else "item"
                iterable = ast.unparse(node.iter) if hasattr(ast, "unparse") else "sequence"
                add_before(node.lineno, [f"{indent}# Iterate over each {target} in {iterable}."])
            elif isinstance(node, ast.While):
                indent = _indent_of(lines[node.lineno - 1])
                cond = ast.unparse(node.test) if hasattr(ast, "unparse") else "condition"
                add_before(node.lineno, [f"{indent}# Repeat while {cond} holds true."])
            elif isinstance(node, ast.Try):
                indent = _indent_of(lines[node.lineno - 1])
                add_before(node.lineno, [f"{indent}# Guard operations that may raise runtime errors."])
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                indent = _indent_of(lines[node.lineno - 1])
                add_before(node.lineno, [f"{indent}# Manage context resource lifecycle safely."])
            elif isinstance(node, ast.If) and style == "detailed":
                indent = _indent_of(lines[node.lineno - 1])
                cond = ast.unparse(node.test) if hasattr(ast, "unparse") else "condition"
                add_before(node.lineno, [f"{indent}# Branch when {cond} evaluates to true."])
            elif isinstance(node, ast.Raise) and style == "detailed":
                indent = _indent_of(lines[node.lineno - 1])
                add_before(node.lineno, [f"{indent}# Propagate failure once recovery is exhausted."])

    result: list[str] = []
    for idx, line in enumerate(lines):
        if idx in insert_before:
            result.extend(insert_before[idx])
        result.append(line)

    return "\n".join(result)


_CLASS_RE = re.compile(
    r"^(?:export\s+)?(?:public|private|protected|abstract|final|static|internal)?\s*(?:class|struct|interface|enum|module)\s+([A-Za-z_][A-Za-z0-9_]*)"
)
_FUNC_RE = re.compile(
    r"^(?:export\s+)?(?:async\s+)?(?:public|private|protected|static|synchronized|virtual|inline|override|explicit|def|func|function)?\s*(?:[A-Za-z0-9_<>\[\]\*\s:&]+\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]*)\)\s*(?:->\s*[^{]+)?(?:\{|:|do)?\s*$"
)
_CONTROL_KEYWORDS = {"if", "for", "while", "switch", "catch", "elif", "else", "return", "sizeof", "typeof"}


def _comment_structural(code: str, language: str, style: str) -> str:
    """Language-agnostic structural commenter for JS, TS, Java, C++, C#, Go, Ruby, and fallback Python."""
    spec = get_language_spec(language)
    prefix = spec.line_comment
    lines = code.splitlines()
    if not lines:
        return ""

    result: list[str] = []
    header_added = False

    for idx, line in enumerate(lines):
        stripped = line.strip()
        indent = _indent_of(line)
        prev_is_comment = bool(result) and result[-1].lstrip().startswith(prefix)

        if not header_added and stripped and not stripped.startswith(prefix):
            result.append(f"{prefix} {spec.label} source annotated with structural comments.")
            header_added = True

        if not stripped or stripped.startswith(prefix) or stripped.startswith("/*") or stripped.startswith("*"):
            result.append(line)
            continue

        if not prev_is_comment:
            class_match = _CLASS_RE.match(stripped)
            if class_match:
                cls_name = class_match.group(1)
                result.append(
                    f"{indent}{prefix} {cls_name}: encapsulates {_humanize_identifier(cls_name)} responsibilities."
                )
            elif stripped.startswith(("import ", "from ", "#include", "using ", "require ", "package ")):
                if style == "detailed" and (idx == 0 or not lines[idx - 1].strip().startswith(("import ", "from ", "#include", "using ", "require "))):
                    result.append(f"{indent}{prefix} External dependencies and module declarations.")
            else:
                func_match = _FUNC_RE.match(stripped)
                if func_match and func_match.group(1) not in _CONTROL_KEYWORDS and not stripped.endswith(";"):
                    fn_name = func_match.group(1)
                    params = func_match.group(2).strip()
                    param_note = f" ({params})" if params and style == "detailed" else ""
                    result.append(
                        f"{indent}{prefix} {fn_name}: implements {_humanize_identifier(fn_name)}{param_note}."
                    )
                elif style in ("balanced", "detailed"):
                    if re.match(r"^(for|while|each)\b", stripped) or ".each " in stripped or ".map " in stripped:
                        result.append(f"{indent}{prefix} Loop through items and apply transformation logic.")
                    elif re.match(r"^(try|begin)\b", stripped):
                        result.append(f"{indent}{prefix} Handle potential runtime exceptions safely.")
                    elif style == "detailed" and re.match(r"^if\b", stripped):
                        result.append(f"{indent}{prefix} Guard condition for edge case or branch handling.")
                    elif style == "detailed" and re.match(r"^(return|throw|raise)\b", stripped):
                        action = "Propagate error" if stripped.startswith(("throw", "raise")) else "Return result"
                        result.append(f"{indent}{prefix} {action} from current scope.")

        result.append(line)

    return "\n".join(result)


def generate_local_comments(code: str, language: str, style: str = "balanced") -> str:
    """Generate structured comments locally in pure Python without altering original lines."""
    if not code.strip():
        return ""
    if language == "python":
        annotated = _comment_python_ast(code, style)
        if annotated is not None:
            return annotated
    return _comment_structural(code, language, style)
