"""Zero-dependency pure-Python HTTP server powering the CommentCraft web UI."""

from __future__ import annotations

import datetime
import email.parser
import email.policy
import http.cookies
import http.server
import os
import secrets
import threading
import urllib.parse
from collections import OrderedDict

from services.commenter import generate_local_comments
from services.highlighter import compute_diff_and_stats
from services.languages import (
    EXAMPLES_BY_ID,
    LANGUAGES,
    detect_language_from_filename,
    get_language_spec,
)
from services.ollama import (
    OllamaAPIError,
    OllamaConnectionError,
    OllamaTimeoutError,
    build_prompt,
    call_ollama,
    check_ollama_status,
    strip_code_fence,
)
from services.settings import MAX_CODE_CHARS, OLLAMA_URL
from ui.templates import HistoryEntry, WorkspaceState, render_page

_MAX_SESSIONS = 256
_MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB cap on POST/upload bodies
_SESSION_COOKIE = "cc_sid"


class SessionStore:
    """Thread-safe bounded in-memory session store."""

    def __init__(self, max_sessions: int = _MAX_SESSIONS) -> None:
        self._max_sessions = max_sessions
        self._lock = threading.Lock()
        self._sessions: OrderedDict[str, WorkspaceState] = OrderedDict()

    def get_or_create(self, sid: str | None) -> tuple[str, WorkspaceState, bool]:
        with self._lock:
            if sid and sid in self._sessions:
                self._sessions.move_to_end(sid)
                return sid, self._sessions[sid], False
            new_sid = secrets.token_urlsafe(18)
            state = WorkspaceState()
            self._sessions[new_sid] = state
            while len(self._sessions) > self._max_sessions:
                self._sessions.popitem(last=False)
            return new_sid, state, True


_STORE = SessionStore()


def parse_multipart_upload(content_type: str, body: bytes) -> tuple[str, bytes] | None:
    """Extract (filename, content_bytes) from a multipart/form-data payload using stdlib email."""
    if "multipart/form-data" not in content_type.lower():
        return None
    raw_message = (
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
    )
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(raw_message)
    if not msg.is_multipart():
        return None
    for part in msg.iter_parts():
        if part.get_param("name", header="content-disposition") == "source_file":
            filename = part.get_filename() or ""
            payload = part.get_payload(decode=True) or b""
            return filename, payload
    return None


def _execute_generation(state: WorkspaceState, engine: str) -> None:
    """Run comment generation using either Ollama or the built-in Python Analyzer."""
    state.error_title = ""
    state.error_message = ""
    state.error_suggest_local = False
    state.notice_message = ""

    code = state.code
    if not code.strip():
        state.error_title = "Source code is empty"
        state.error_message = "Paste a code snippet or upload a source file before generating comments."
        return

    if len(code) > MAX_CODE_CHARS:
        state.error_title = "Character limit exceeded"
        state.error_message = (
            f"Your snippet is {len(code):,} characters. Please keep submissions under "
            f"{MAX_CODE_CHARS:,} characters."
        )
        return

    if engine == "local":
        commented = generate_local_comments(code, state.language, style=state.style)
    else:
        try:
            prompt = build_prompt(code, state.language, style=state.style)
            raw_reply = call_ollama(prompt)
            commented = strip_code_fence(raw_reply)
            if not commented.strip():
                raise OllamaAPIError("Ollama returned an empty response.")
        except OllamaConnectionError:
            state.error_title = "Couldn't reach Ollama"
            state.error_message = (
                f"No local Ollama server responded at {OLLAMA_URL}. "
                'Start Ollama with "ollama serve", or switch to the built-in Python Analyzer '
                "to generate comments right away."
            )
            state.error_suggest_local = True
            return
        except OllamaTimeoutError:
            state.error_title = "Ollama request timed out"
            state.error_message = (
                "Ollama took too long to respond. Try a shorter snippet, a faster model, "
                "or run the built-in Python Analyzer."
            )
            state.error_suggest_local = True
            return
        except Exception as exc:  # noqa: BLE001
            state.error_title = "Comment generation failed"
            state.error_message = f"{exc}"
            state.error_suggest_local = True
            return

    state.output = commented
    state.output_source_code = code
    state.output_language = state.language
    state.output_engine = engine
    _, stats, _ = compute_diff_and_stats(code, commented, state.language)

    entry = HistoryEntry(
        id=secrets.token_hex(4),
        timestamp=datetime.datetime.now().strftime("%H:%M:%S"),
        language=state.language,
        engine=engine,
        style=state.style,
        original_code=code,
        commented_code=commented,
        added_comments=stats.added_comment_lines,
        original_lines=stats.original_lines,
        commented_lines=stats.commented_lines,
    )
    state.history.append(entry)
    if len(state.history) > 25:
        state.history = state.history[-25:]


def handle_workspace_action(
    state: WorkspaceState,
    action: str,
    code_field: str | None,
    language_field: str | None,
) -> str:
    """Apply a workspace form action to session state and return redirect URL."""
    if code_field is not None:
        state.code = code_field.replace("\r\n", "\n")
    if language_field and language_field in LANGUAGES:
        if language_field != state.language:
            state.detected_language = None
        state.language = language_field

    if action.startswith("set_engine:"):
        chosen = action.split(":", 1)[1]
        if chosen in ("ollama", "local"):
            state.engine = chosen
            state.error_title = ""
            state.error_message = ""
            state.error_suggest_local = False
        return "/"

    if action.startswith("set_style:"):
        chosen = action.split(":", 1)[1]
        if chosen in ("concise", "balanced", "detailed"):
            state.style = chosen
        return "/"

    if action.startswith("load_example:"):
        ex_id = action.split(":", 1)[1]
        example = EXAMPLES_BY_ID.get(ex_id)
        if example is not None:
            state.code = example.code
            state.language = example.language
            state.detected_language = None
            state.uploaded_filename = None
            state.output = ""
            state.output_source_code = ""
            state.error_title = ""
            state.error_message = ""
            state.error_suggest_local = False
            state.notice_message = f"Loaded sample: {example.title}."
        return "/"

    if action.startswith("restore_history:"):
        entry_id = action.split(":", 1)[1]
        for entry in state.history:
            if entry.id == entry_id:
                state.code = entry.original_code
                state.language = entry.language
                state.engine = entry.engine
                state.style = entry.style
                state.output = entry.commented_code
                state.output_source_code = entry.original_code
                state.output_language = entry.language
                state.output_engine = entry.engine
                state.error_title = ""
                state.error_message = ""
                state.error_suggest_local = False
                state.notice_message = f"Restored run from {entry.timestamp}."
                break
        return "/"

    if action == "clear":
        state.code = ""
        state.output = ""
        state.output_source_code = ""
        state.detected_language = None
        state.uploaded_filename = None
        state.error_title = ""
        state.error_message = ""
        state.error_suggest_local = False
        state.notice_message = ""
        return "/"

    if action == "clear_history":
        state.history.clear()
        return "/?view=history"

    if action == "check_ollama":
        state.ollama_health = check_ollama_status()
        return "/?view=setup"

    if action == "run_local_now":
        state.engine = "local"
        _execute_generation(state, "local")
        return "/"

    if action == "generate":
        _execute_generation(state, state.engine)
        return "/"

    return "/"


class ReusableThreadingHTTPServer(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class CommentCraftHandler(http.server.BaseHTTPRequestHandler):
    """HTTP request handler serving pure Python-rendered HTML and file downloads."""

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return

    def _get_session(self) -> tuple[str, WorkspaceState, bool]:
        raw_cookie = self.headers.get("Cookie", "")
        cookie = http.cookies.SimpleCookie()
        if raw_cookie:
            cookie.load(raw_cookie)
        sid = cookie[_SESSION_COOKIE].value if _SESSION_COOKIE in cookie else None
        return _STORE.get_or_create(sid)

    def _send_cookie_if_needed(self, sid: str, is_new: bool) -> None:
        if is_new:
            self.send_header(
                "Set-Cookie",
                f"{_SESSION_COOKIE}={sid}; Path=/; HttpOnly; SameSite=Lax",
            )

    def _redirect(self, location: str, sid: str, is_new: bool) -> None:
        self.send_response(303)
        self._send_cookie_if_needed(sid, is_new)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _send_html(self, body: str, sid: str, is_new: bool, status: int = 200) -> None:
        encoded = body.encode("utf-8")
        self.send_response(status)
        self._send_cookie_if_needed(sid, is_new)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _read_body(self) -> bytes | None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            return None
        if length < 0 or length > _MAX_BODY_BYTES:
            return None
        return self.rfile.read(length)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path

        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        if path == "/health":
            payload = b'{"status":"ok","runtime":"python"}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)
            return

        sid, state, is_new = self._get_session()

        if path == "/download":
            if not state.output:
                self._redirect("/", sid, is_new)
                return
            spec = get_language_spec(state.output_language)
            filename = f"commented.{spec.extension}"
            data = state.output.encode("utf-8")
            self.send_response(200)
            self._send_cookie_if_needed(sid, is_new)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        query = urllib.parse.parse_qs(parsed.query)
        view = query.get("view", ["workspace"])[0]
        output_view = query.get("output_view", [None])[0]
        code_theme = query.get("code_theme", [None])[0]

        if output_view in ("formatted", "diff", "raw"):
            state.output_view = output_view
        if code_theme in ("dark", "light"):
            state.code_theme = code_theme

        page_html = render_page(view, state)
        self._send_html(page_html, sid, is_new)

    def do_POST(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        sid, state, is_new = self._get_session()

        raw_body = self._read_body()
        if raw_body is None:
            state.error_title = "Upload too large"
            state.error_message = "Please keep uploaded files under 2 MB."
            self._redirect("/", sid, is_new)
            return

        if path == "/upload":
            content_type = self.headers.get("Content-Type", "")
            uploaded = parse_multipart_upload(content_type, raw_body)
            if uploaded is None or not uploaded[0]:
                state.error_title = "No file selected"
                state.error_message = "Choose a source file before clicking Upload."
                state.error_suggest_local = False
                self._redirect("/", sid, is_new)
                return

            filename, file_bytes = uploaded
            decoded = file_bytes.decode("utf-8", errors="replace").replace("\r\n", "\n")
            if not decoded.strip():
                state.error_title = "Uploaded file is empty"
                state.error_message = "The selected file contains no code. Choose a non-empty source file."
                state.error_suggest_local = False
                self._redirect("/", sid, is_new)
                return
            state.code = decoded
            state.uploaded_filename = os.path.basename(filename)
            detected = detect_language_from_filename(state.uploaded_filename)
            state.detected_language = detected
            if detected:
                state.language = detected
            state.error_title = ""
            state.error_message = ""
            state.error_suggest_local = False
            state.notice_message = f"Imported {state.uploaded_filename}."
            self._redirect("/", sid, is_new)
            return

        if path == "/workspace":
            form = urllib.parse.parse_qs(raw_body.decode("utf-8", errors="replace"), keep_blank_values=True)
            action = form.get("action", ["generate"])[0]
            code_field = form["code"][0] if "code" in form else None
            language_field = form["language"][0] if "language" in form else None
            redirect_to = handle_workspace_action(state, action, code_field, language_field)
            self._redirect(redirect_to, sid, is_new)
            return

        self.send_response(404)
        self.end_headers()


def run_server(host: str | None = None, port: int | None = None) -> None:
    """Start the pure-Python HTTP server bound to HOST:PORT."""
    bind_host = host or os.environ.get("HOST", "0.0.0.0")
    bind_port = port if port is not None else int(os.environ.get("PORT", "3000"))
    server = ReusableThreadingHTTPServer((bind_host, bind_port), CommentCraftHandler)
    print(f"CommentCraft running at http://{bind_host}:{bind_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
