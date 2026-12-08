"""Pure-Python HTML component renderers (zero JavaScript, accessible semantic HTML)."""

from __future__ import annotations

import html
from dataclasses import dataclass, field

from services.highlighter import compute_diff_and_stats, highlight_line_html
from services.languages import (
    CODE_EXAMPLES,
    COMMENT_STYLES,
    LANGUAGE_SPECS,
    get_language_spec,
)
from services.ollama import OllamaHealth
from services.settings import MAX_CODE_CHARS, OLLAMA_MODEL, OLLAMA_URL, REQUEST_TIMEOUT_SECONDS
from ui.styles import BASE_CSS


@dataclass
class HistoryEntry:
    id: str
    timestamp: str
    language: str
    engine: str
    style: str
    original_code: str
    commented_code: str
    added_comments: int
    original_lines: int
    commented_lines: int


@dataclass
class WorkspaceState:
    code: str = ""
    language: str = "python"
    detected_language: str | None = None
    uploaded_filename: str | None = None
    engine: str = "local"  # "local" | "ollama"
    style: str = "balanced"  # "concise" | "balanced" | "detailed"
    output: str = ""
    output_source_code: str = ""
    output_language: str = "python"
    output_engine: str = "local"
    output_view: str = "formatted"  # "formatted" | "diff" | "raw"
    code_theme: str = "dark"  # "dark" | "light"
    error_title: str = ""
    error_message: str = ""
    error_suggest_local: bool = False
    notice_message: str = ""
    ollama_health: OllamaHealth | None = None
    history: list[HistoryEntry] = field(default_factory=list)


_SVG_BRAND = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<polyline points="16 18 22 12 16 6"></polyline>'
    '<polyline points="8 6 2 12 8 18"></polyline>'
    "</svg>"
)

_SVG_SPARK = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"></path>'
    "</svg>"
)

_SVG_DOWNLOAD = (
    '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="2" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>'
    '<polyline points="7 10 12 15 17 10"></polyline>'
    '<line x1="12" y1="15" x2="12" y2="3"></line>'
    "</svg>"
)

_SVG_CODE_LINES = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<line x1="4" y1="7" x2="14" y2="7"></line>'
    '<line x1="4" y1="12" x2="20" y2="12"></line>'
    '<line x1="4" y1="17" x2="17" y2="17"></line>'
    "</svg>"
)


def _esc(text: str) -> str:
    return html.escape(text, quote=True)


def _render_topbar(active_view: str, state: WorkspaceState) -> str:
    nav_items = (
        ("workspace", "Workspace", "/"),
        ("examples", "Examples", "/?view=examples"),
        ("history", f"History ({len(state.history)})" if state.history else "History", "/?view=history"),
        ("setup", "Setup Guide", "/?view=setup"),
    )
    nav_links = []
    for key, label, href in nav_items:
        active_cls = " is-active" if active_view == key else ""
        aria = ' aria-current="page"' if active_view == key else ""
        nav_links.append(
            f'<a href="{href}" class="topnav-link{active_cls}"{aria}>{_esc(label)}</a>'
        )

    if state.output:
        spec = get_language_spec(state.output_language)
        right_action = (
            f'<a href="/download" class="btn btn-secondary">'
            f"{_SVG_DOWNLOAD}<span>Download .{_esc(spec.extension)}</span></a>"
        )
    else:
        right_action = (
            '<form method="POST" action="/workspace" style="margin:0">'
            '<input type="hidden" name="action" value="load_example:python-retry">'
            '<button type="submit" class="btn btn-secondary">Load sample</button>'
            "</form>"
        )

    return (
        '<header class="topbar">'
        '<div class="topbar-inner">'
        f'<a href="/" class="brand-link"><span class="brand-mark">{_SVG_BRAND}</span>'
        "<span>CommentCraft</span></a>"
        f'<nav class="topnav" aria-label="Primary navigation">{"".join(nav_links)}</nav>'
        f'<div class="topbar-action">{right_action}</div>'
        "</div>"
        "</header>"
    )


def _render_formatted_code(state: WorkspaceState) -> str:
    code = state.output
    language = state.output_language
    _, _, added_lines = compute_diff_and_stats(
        state.output_source_code, code, language
    )
    theme_cls = " theme-light" if state.code_theme == "light" else ""
    rows: list[str] = []
    for idx, line in enumerate(code.splitlines(), start=1):
        row_cls = "code-row is-added" if idx in added_lines else "code-row"
        highlighted = highlight_line_html(line, language)
        rows.append(
            f'<tr class="{row_cls}">'
            f'<td class="code-line-num">{idx}</td>'
            f'<td class="code-line-content">{highlighted}</td>'
            "</tr>"
        )
    return (
        f'<div class="code-viewer{theme_cls}" data-testid="commented-code-viewer">'
        f'<table class="code-table" role="presentation"><tbody>{"".join(rows)}</tbody></table>'
        "</div>"
    )


def _render_diff_code(state: WorkspaceState) -> str:
    diff_rows, _, _ = compute_diff_and_stats(
        state.output_source_code, state.output, state.output_language
    )
    theme_cls = " theme-light" if state.code_theme == "light" else ""
    rows: list[str] = []
    for row in diff_rows:
        if row.kind == "added":
            row_cls = "code-row is-added"
            sign = "+"
            line_num = str(row.new_num or "")
        elif row.kind == "removed":
            row_cls = "code-row is-removed"
            sign = "-"
            line_num = str(row.orig_num or "")
        else:
            row_cls = "code-row"
            sign = " "
            line_num = str(row.new_num or "")
        highlighted = highlight_line_html(row.text, state.output_language)
        rows.append(
            f'<tr class="{row_cls}">'
            f'<td class="code-line-num">{line_num}</td>'
            f'<td class="code-diff-sign">{sign}</td>'
            f'<td class="code-line-content">{highlighted}</td>'
            "</tr>"
        )
    return (
        f'<div class="code-viewer{theme_cls}" data-testid="diff-code-viewer">'
        f'<table class="code-table" role="presentation"><tbody>{"".join(rows)}</tbody></table>'
        "</div>"
    )


def _render_output_panel(state: WorkspaceState) -> str:
    has_output = bool(state.output)
    spec = get_language_spec(state.output_language)

    # Header controls (view mode + dark/light code toggle)
    header_actions = ""
    header_meta = "Syntax-highlighted result ready for review and export"
    if has_output:
        _, stats, _ = compute_diff_and_stats(
            state.output_source_code, state.output, state.output_language
        )
        engine_label = "Ollama LLM" if state.output_engine == "ollama" else "Python Analyzer"
        header_meta = (
            f"{spec.label} · {stats.commented_lines} lines · {engine_label}"
        )

        def _tab_link(mode: str, label: str) -> str:
            active = " is-active" if state.output_view == mode else ""
            return f'<a href="/?output_view={mode}" class="seg-btn{active}">{label}</a>'

        next_theme = "light" if state.code_theme == "dark" else "dark"
        theme_label = "Light code" if state.code_theme == "dark" else "Dark code"
        header_actions = (
            '<div class="panel-actions">'
            '<div class="segmented" role="group" aria-label="Output view mode">'
            f'{_tab_link("formatted", "Formatted")}'
            f'{_tab_link("diff", "Diff view")}'
            f'{_tab_link("raw", "Raw")}'
            "</div>"
            f'<a href="/?code_theme={next_theme}" class="btn btn-quiet">{theme_label}</a>'
            "</div>"
        )

    body_parts: list[str] = []

    if state.error_message:
        recovery_html = ""
        if state.error_suggest_local:
            recovery_html = (
                '<div class="alert-actions">'
                '<form method="POST" action="/workspace" style="margin:0">'
                '<input type="hidden" name="action" value="run_local_now">'
                '<button type="submit" class="btn btn-primary">Run with Python Analyzer</button>'
                "</form>"
                '<a href="/?view=setup" class="btn btn-secondary">Ollama setup guide</a>'
                "</div>"
            )
        body_parts.append(
            '<div class="alert alert-error" role="alert">'
            f'<div class="alert-title">{_esc(state.error_title or "Generation error")}</div>'
            f'<div>{_esc(state.error_message)}</div>'
            f"{recovery_html}"
            "</div>"
        )

    if state.notice_message:
        body_parts.append(
            '<div class="alert alert-info" role="status">'
            f'<div>{_esc(state.notice_message)}</div>'
            "</div>"
        )

    if has_output:
        if state.output_view == "diff":
            body_parts.append(_render_diff_code(state))
        elif state.output_view == "raw":
            body_parts.append(
                '<label for="raw-commented-code" class="sr-only">Raw commented code</label>'
                '<textarea id="raw-commented-code" class="raw-output" readonly spellcheck="false">'
                f"{_esc(state.output)}</textarea>"
            )
        else:
            body_parts.append(_render_formatted_code(state))

        _, stats, _ = compute_diff_and_stats(
            state.output_source_code, state.output, state.output_language
        )
        preservation_note = (
            "Original lines preserved" if stats.original_preserved else "Code formatted by model"
        )
        footer_html = (
            '<div class="panel-footer">'
            '<div class="footer-meta">'
            f'<span class="positive">+{stats.added_comment_lines} comment lines</span>'
            '<span aria-hidden="true">·</span>'
            f"<span>{preservation_note}</span>"
            '<span aria-hidden="true">·</span>'
            f"<span>commented.{_esc(spec.extension)}</span>"
            "</div>"
            f'<a href="/download" class="btn btn-secondary">{_SVG_DOWNLOAD}'
            f"<span>Download commented.{_esc(spec.extension)}</span></a>"
            "</div>"
        )
    else:
        empty_cls = "empty-state is-compact" if state.error_message else "empty-state"
        body_parts.append(
            f'<div class="{empty_cls}">'
            f'<div class="empty-icon">{_SVG_CODE_LINES}</div>'
            '<h3 class="empty-title">Commented code will appear here</h3>'
            '<p class="empty-copy">Paste a snippet or upload a source file on the left, '
            "choose your comment density, and generate clean inline documentation.</p>"
            '<div class="empty-actions">'
            '<form method="POST" action="/workspace" style="margin:0">'
            '<input type="hidden" name="action" value="load_example:python-retry">'
            '<button type="submit" class="btn btn-secondary">Try Python sample</button>'
            "</form>"
            '<a href="/?view=examples" class="btn btn-quiet">Browse all examples</a>'
            "</div>"
            "</div>"
        )
        footer_html = (
            '<div class="panel-footer">'
            '<div class="footer-meta">'
            "<span>Supports 8 languages</span>"
            '<span aria-hidden="true">·</span>'
            "<span>Line numbers &amp; diff view</span>"
            '<span aria-hidden="true">·</span>'
            "<span>Pure Python stdlib</span>"
            "</div>"
            "</div>"
        )

    return (
        '<section class="panel" aria-label="Commented output">'
        '<div class="panel-header">'
        '<div class="panel-title-wrap">'
        '<h2 class="panel-title">Commented code</h2>'
        f'<span class="panel-meta">{_esc(header_meta)}</span>'
        "</div>"
        f"{header_actions}"
        "</div>"
        f'<div class="panel-body">{"".join(body_parts)}</div>'
        f"{footer_html}"
        "</section>"
    )


def _render_workspace(state: WorkspaceState) -> str:
    char_count = len(state.code)
    line_count = len(state.code.splitlines()) if state.code else 0
    over_limit = char_count > MAX_CODE_CHARS
    near_limit = not over_limit and char_count > int(MAX_CODE_CHARS * 0.85)
    pct = min(100, int((char_count / MAX_CODE_CHARS) * 100)) if MAX_CODE_CHARS else 0

    counter_cls = " is-over" if over_limit else (" is-warn" if near_limit else "")
    counter_suffix = " (Over limit)" if over_limit else ""

    spec = get_language_spec(state.language)
    source_meta = f"{spec.label} · {line_count} lines"
    if state.uploaded_filename:
        source_meta = f"{state.uploaded_filename} · {source_meta}"

    lang_options = []
    for item in LANGUAGE_SPECS:
        selected = " selected" if item.key == state.language else ""
        lang_options.append(f'<option value="{_esc(item.key)}"{selected}>{_esc(item.label)}</option>')

    detected_html = ""
    if state.detected_language:
        det_spec = get_language_spec(state.detected_language)
        detected_html = (
            f'<div class="detected-note">Detected <strong>{_esc(det_spec.label)}</strong> '
            "from the uploaded file extension.</div>"
        )

    engine_ollama_cls = " is-active" if state.engine == "ollama" else ""
    engine_local_cls = " is-active" if state.engine == "local" else ""

    style_buttons = []
    for style_key, style_label, style_tip in COMMENT_STYLES:
        active = " is-active" if state.style == style_key else ""
        style_buttons.append(
            f'<button type="submit" name="action" value="set_style:{style_key}" '
            f'class="seg-btn{active}" title="{_esc(style_tip)}">{_esc(style_label)}</button>'
        )

    return (
        '<form method="POST" action="/workspace" id="workspace-form">'
        '<div class="workspace-header">'
        "<div>"
        '<h1 class="workspace-title">Code Comment Generator</h1>'
        '<p class="workspace-subtitle">'
        "Turn dense source code into clear, maintainable modules with structured comments "
        "while preserving every original line."
        "</p>"
        "</div>"
        '<div class="controls-bar">'
        '<div class="control-group">'
        '<span class="control-label">Engine</span>'
        '<div class="segmented" role="group" aria-label="Commenting engine">'
        f'<button type="submit" name="action" value="set_engine:local" '
        f'class="seg-btn{engine_local_cls}">Python Analyzer</button>'
        f'<button type="submit" name="action" value="set_engine:ollama" '
        f'class="seg-btn{engine_ollama_cls}">Ollama LLM</button>'
        "</div>"
        "</div>"
        '<div class="control-group">'
        '<span class="control-label">Comment density</span>'
        '<div class="segmented" role="group" aria-label="Comment density">'
        f'{"".join(style_buttons)}'
        "</div>"
        "</div>"
        "</div>"
        "</div>"
        "</form>"
        '<div class="workbench-grid">'
        '<section class="panel" aria-label="Source code editor">'
        '<div class="panel-header">'
        '<div class="panel-title-wrap">'
        '<h2 class="panel-title">Source code</h2>'
        f'<span class="panel-meta">{_esc(source_meta)}</span>'
        "</div>"
        '<div class="panel-actions">'
        '<button type="submit" form="workspace-form" name="action" '
        'value="load_example:python-retry" class="btn btn-quiet">Sample</button>'
        '<button type="submit" form="workspace-form" name="action" '
        'value="clear" class="btn btn-quiet">Clear</button>'
        "</div>"
        "</div>"
        '<div class="panel-body">'
        '<form method="POST" action="/upload" enctype="multipart/form-data" class="upload-bar">'
        '<div class="upload-input-wrap">'
        '<label for="source-file" class="upload-label">Import file</label>'
        '<input id="source-file" name="source_file" type="file" class="file-input" '
        'accept=".py,.js,.ts,.java,.cpp,.cc,.cxx,.cs,.go,.rb,.txt">'
        "</div>"
        '<button type="submit" class="btn btn-secondary" style="min-height:34px;padding:6px 12px">'
        "Upload</button>"
        "</form>"
        '<div class="editor-field">'
        '<label for="code-input" class="sr-only">Paste your source code</label>'
        '<textarea id="code-input" name="code" form="workspace-form" class="code-textarea" '
        'spellcheck="false" placeholder="Paste your code here or upload a source file above...">'
        f"{_esc(state.code)}</textarea>"
        f"{detected_html}"
        "</div>"
        "</div>"
        '<div class="panel-footer">'
        '<div class="editor-meta-row" style="flex:1">'
        '<div class="select-group">'
        '<label for="language-select" class="select-label">Language</label>'
        '<select id="language-select" name="language" form="workspace-form" class="lang-select">'
        f'{"".join(lang_options)}'
        "</select>"
        "</div>"
        '<div class="capacity-wrap">'
        f'<span class="char-counter{counter_cls}">'
        f"{char_count:,} / {MAX_CODE_CHARS:,} chars{counter_suffix}</span>"
        '<div class="capacity-track" aria-hidden="true">'
        f'<div class="capacity-fill{counter_cls}" style="width:{pct}%"></div>'
        "</div>"
        "</div>"
        "</div>"
        '<button type="submit" form="workspace-form" name="action" value="generate" '
        f'class="btn btn-primary">{_SVG_SPARK}<span>Generate comments</span></button>'
        "</div>"
        "</section>"
        f"{_render_output_panel(state)}"
        "</div>"
    )


def _render_examples() -> str:
    cards: list[str] = []
    for ex in CODE_EXAMPLES:
        spec = get_language_spec(ex.language)
        line_count = len(ex.code.splitlines())
        preview_lines = "\n".join(ex.code.splitlines()[:8])
        cards.append(
            '<article class="example-card">'
            '<div class="example-card-head">'
            "<div>"
            f'<h2 class="example-title">{_esc(ex.title)}</h2>'
            f'<div class="example-meta">{_esc(spec.label)} · {line_count} lines</div>'
            "</div>"
            '<form method="POST" action="/workspace" style="margin:0">'
            f'<input type="hidden" name="action" value="load_example:{_esc(ex.id)}">'
            '<button type="submit" class="btn btn-secondary">Open in Workspace</button>'
            "</form>"
            "</div>"
            f'<p class="example-desc">{_esc(ex.summary)}</p>'
            f'<pre class="example-preview"><code>{_esc(preview_lines)}</code></pre>'
            "</article>"
        )

    return (
        '<div class="workspace-header">'
        "<div>"
        '<h1 class="workspace-title">Example Snippets</h1>'
        '<p class="workspace-subtitle">'
        "Load realistic modules across multiple languages to inspect comment formatting and diff output."
        "</p>"
        "</div>"
        '<a href="/" class="btn btn-secondary">Back to Workspace</a>'
        "</div>"
        f'<div class="examples-grid">{"".join(cards)}</div>'
    )


def _render_history(state: WorkspaceState) -> str:
    clear_history_btn = (
        '<form method="POST" action="/workspace" style="margin:0">'
        '<input type="hidden" name="action" value="clear_history">'
        '<button type="submit" class="btn btn-danger-outline">Clear history</button>'
        "</form>"
        if state.history
        else ""
    )
    header = (
        '<div class="workspace-header">'
        "<div>"
        '<h1 class="workspace-title">Session History</h1>'
        '<p class="workspace-subtitle">'
        "Every comment generation run from this session is saved for instant comparison or download."
        "</p>"
        "</div>"
        f'<div class="panel-actions">{clear_history_btn}'
        '<a href="/" class="btn btn-secondary">Back to Workspace</a></div>'
        "</div>"
    )

    if not state.history:
        return (
            header
            + '<div class="panel"><div class="panel-body">'
            '<div class="empty-state" style="min-height:280px">'
            f'<div class="empty-icon">{_SVG_CODE_LINES}</div>'
            '<h3 class="empty-title">No runs recorded yet</h3>'
            '<p class="empty-copy">Generate comments for any code snippet in the Workspace '
            "and it will appear here with line stats and one-click restore.</p>"
            '<a href="/" class="btn btn-primary">Go to Workspace</a>'
            "</div></div></div>"
        )

    rows: list[str] = []
    for entry in reversed(state.history):
        spec = get_language_spec(entry.language)
        engine_label = "Ollama LLM" if entry.engine == "ollama" else "Python Analyzer"
        first_line = next((ln.strip() for ln in entry.original_code.splitlines() if ln.strip()), "")
        if len(first_line) > 54:
            first_line = first_line[:51] + "..."
        rows.append(
            "<tr>"
            f'<td><code>{_esc(first_line or "(snippet)")}</code></td>'
            f"<td>{_esc(spec.label)}</td>"
            f"<td>{_esc(engine_label)} · {_esc(entry.style.title())}</td>"
            f'<td class="num-col">+{entry.added_comments}</td>'
            f'<td class="num-col">{entry.original_lines} &rarr; {entry.commented_lines}</td>'
            f'<td class="num-col">{_esc(entry.timestamp)}</td>'
            '<td style="text-align:right;white-space:nowrap">'
            '<form method="POST" action="/workspace" style="display:inline;margin:0">'
            f'<input type="hidden" name="action" value="restore_history:{_esc(entry.id)}">'
            '<button type="submit" class="btn btn-quiet">Restore</button>'
            "</form>"
            "</td>"
            "</tr>"
        )

    return (
        header
        + '<div class="data-table-wrap">'
        '<table class="data-table">'
        "<thead><tr>"
        "<th>Snippet preview</th>"
        "<th>Language</th>"
        "<th>Engine &amp; density</th>"
        '<th class="num-col">Comments added</th>'
        '<th class="num-col">Lines</th>'
        '<th class="num-col">Time</th>'
        '<th style="text-align:right">Action</th>'
        "</tr></thead>"
        f'<tbody>{"".join(rows)}</tbody>'
        "</table></div>"
    )


def _render_setup(state: WorkspaceState) -> str:
    health_html = ""
    if state.ollama_health is not None:
        if state.ollama_health.reachable:
            models_line = (
                "Available models: " + ", ".join(state.ollama_health.models)
                if state.ollama_health.models
                else "Run ollama pull llama3 to install a model."
            )
            health_html = (
                '<div class="alert alert-success" role="status">'
                '<div class="alert-title">Ollama reachable</div>'
                f'<div>{_esc(state.ollama_health.detail)} {_esc(models_line)}</div>'
                "</div>"
            )
        else:
            health_html = (
                '<div class="alert alert-error" role="status">'
                '<div class="alert-title">Ollama not detected</div>'
                f'<div>{_esc(state.ollama_health.detail)} '
                "You can still use the built-in Python Analyzer engine immediately without Ollama.</div>"
                "</div>"
            )

    return (
        '<div class="workspace-header">'
        "<div>"
        '<h1 class="workspace-title">Local Ollama &amp; Python Setup</h1>'
        '<p class="workspace-subtitle">'
        "Connect your local Ollama model for LLM-generated prose comments, or run the built-in "
        "Python AST analyzer with zero external dependencies."
        "</p>"
        "</div>"
        '<form method="POST" action="/workspace" style="margin:0">'
        '<input type="hidden" name="action" value="check_ollama">'
        '<button type="submit" class="btn btn-primary">Test Ollama connection</button>'
        "</form>"
        "</div>"
        f"{health_html}"
        '<div class="setup-grid" style="margin-top:18px">'
        '<section class="panel">'
        '<div class="panel-header"><h2 class="panel-title">Quickstart commands</h2></div>'
        '<div class="panel-body">'
        '<ol class="step-list">'
        '<li class="step-item">'
        "<h3>01. Start Ollama locally</h3>"
        "<p>Launch the local Ollama daemon and download your preferred coding or chat model.</p>"
        '<pre class="cmd-block">ollama serve\nollama pull llama3</pre>'
        "</li>"
        '<li class="step-item">'
        "<h3>02. Configure local settings</h3>"
        "<p>Copy config.example.py to config.py or override values via environment variables.</p>"
        '<pre class="cmd-block">cp config.example.py config.py\n'
        'export OLLAMA_URL="http://localhost:11434/api/generate"\n'
        'export OLLAMA_MODEL="llama3:latest"</pre>'
        "</li>"
        '<li class="step-item">'
        "<h3>03. Run Web Studio, CLI, or Streamlit</h3>"
        "<p>Launch the zero-dependency Python web studio, comment files from the terminal, or run with Streamlit.</p>"
        '<pre class="cmd-block">python3 app.py\n'
        "python3 app.py --cli path/to/file.py --style balanced\n"
        "streamlit run app.py</pre>"
        "</li>"
        "</ol>"
        "</div>"
        "</section>"
        '<section class="panel">'
        '<div class="panel-header"><h2 class="panel-title">Active configuration</h2></div>'
        '<div class="panel-body">'
        '<dl class="kv-list">'
        f"<dt>Ollama endpoint</dt><dd>{_esc(OLLAMA_URL)}</dd>"
        f"<dt>Model</dt><dd>{_esc(OLLAMA_MODEL)}</dd>"
        f"<dt>Request timeout</dt><dd>{REQUEST_TIMEOUT_SECONDS} seconds</dd>"
        f"<dt>Max snippet size</dt><dd>{MAX_CODE_CHARS:,} characters</dd>"
        "<dt>Runtime stack</dt><dd>100% Pure Python 3 (stdlib)</dd>"
        "</dl>"
        "</div>"
        "</section>"
        "</div>"
    )


def render_page(active_view: str, state: WorkspaceState) -> str:
    """Render the complete HTML5 document in pure Python with zero JavaScript."""
    if active_view == "examples":
        main_content = _render_examples()
        title = "Examples — CommentCraft"
    elif active_view == "history":
        main_content = _render_history(state)
        title = "History — CommentCraft"
    elif active_view == "setup":
        main_content = _render_setup(state)
        title = "Setup Guide — CommentCraft"
    else:
        active_view = "workspace"
        main_content = _render_workspace(state)
        title = "CommentCraft — Code Comment Generator"

    return (
        "<!doctype html>"
        '<html lang="en">'
        "<head>"
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{_esc(title)}</title>"
        '<meta name="description" content="Pure-Python Code Comment Generator supporting local Ollama models and deterministic AST commenting.">'
        '<link rel="preconnect" href="https://fonts.googleapis.com">'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:ital,wght@0,400;0,500;1,400&family=Plus+Jakarta+Sans:wght@600;700&display=swap" rel="stylesheet">'
        f"<style>{BASE_CSS}</style>"
        "</head>"
        "<body>"
        f"{_render_topbar(active_view, state)}"
        f'<main class="page-shell">{main_content}</main>'
        '<footer class="page-footer">'
        "<span>CommentCraft · Pure Python Code Commenting Studio</span>"
        "<span>Local Ollama API &amp; Built-in Python Analyzer</span>"
        "</footer>"
        "</body>"
        "</html>"
    )
