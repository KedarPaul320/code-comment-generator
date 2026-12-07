"""Refined Streamlit interface sharing the same services and studio palette."""

from __future__ import annotations

import streamlit as st

from services.commenter import generate_local_comments
from services.highlighter import compute_diff_and_stats
from services.languages import (
    CODE_EXAMPLES,
    COMMENT_STYLES,
    LANGUAGES,
    detect_language_from_filename,
    get_language_spec,
)
from services.ollama import (
    OllamaConnectionError,
    OllamaTimeoutError,
    build_prompt,
    call_ollama,
    strip_code_fence,
)
from services.settings import MAX_CODE_CHARS, OLLAMA_URL

_STREAMLIT_POLISH_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&family=Plus+Jakarta+Sans:wght@600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, sans-serif;
}
h1, h2, h3 {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
    letter-spacing: -0.02em;
}
code, pre, textarea {
    font-family: 'JetBrains Mono', ui-monospace, monospace !important;
}
.block-container {
    max-width: 1360px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}
</style>
"""


def run_streamlit_app() -> None:
    """Render the upgraded Streamlit interface when launched via `streamlit run app.py`."""
    st.set_page_config(
        page_title="CommentCraft — Code Comment Generator",
        page_icon=":material/code:",
        layout="wide",
    )
    st.markdown(_STREAMLIT_POLISH_CSS, unsafe_allow_html=True)

    st.session_state.setdefault("output", "")
    st.session_state.setdefault("output_source", "")
    st.session_state.setdefault("detected_language", None)
    st.session_state.setdefault("code_text", "")
    st.session_state.setdefault("selected_language", "python")

    head_left, head_right = st.columns([3, 2], vertical_alignment="bottom")
    with head_left:
        st.title("Code Comment Generator", anchor=False)
        st.caption(
            "Turn dense source code into clear, maintainable modules with structured comments "
            "while preserving every original line."
        )
    with head_right:
        ctrl_a, ctrl_b = st.columns(2)
        with ctrl_a:
            engine_choice = st.segmented_control(
                "Engine",
                options=["Ollama LLM", "Python Analyzer"],
                default="Ollama LLM",
            )
        with ctrl_b:
            style_map = {label: key for key, label, _ in COMMENT_STYLES}
            style_label = st.segmented_control(
                "Comment density",
                options=list(style_map.keys()),
                default="Balanced",
            )
            style_key = style_map.get(style_label or "Balanced", "balanced")

    st.write("")
    left, right = st.columns(2, gap="large", vertical_alignment="top")

    with left:
        with st.container(border=True):
            top_l, top_r = st.columns([3, 2], vertical_alignment="center")
            with top_l:
                st.subheader("Source code", anchor=False)
            with top_r:
                sample_btn, clear_btn = st.columns(2)
                if sample_btn.button("Sample", width="stretch"):
                    ex = CODE_EXAMPLES[0]
                    st.session_state.code_text = ex.code
                    st.session_state.selected_language = ex.language
                    st.session_state.detected_language = None
                if clear_btn.button("Clear", width="stretch"):
                    st.session_state.code_text = ""
                    st.session_state.output = ""
                    st.session_state.detected_language = None

            uploaded_file = st.file_uploader(
                "Import a source file",
                type=["py", "js", "ts", "java", "cpp", "cs", "go", "rb", "txt"],
                label_visibility="collapsed",
            )
            if uploaded_file is not None:
                st.session_state.code_text = uploaded_file.read().decode("utf-8", errors="ignore")
                detected = detect_language_from_filename(uploaded_file.name)
                st.session_state.detected_language = detected
                if detected:
                    st.session_state.selected_language = detected

            code_input = st.text_area(
                "Paste your code",
                key="code_text",
                height=390,
                placeholder="Paste your code here or upload a source file above...",
                label_visibility="collapsed",
            )

            default_idx = (
                LANGUAGES.index(st.session_state.selected_language)
                if st.session_state.selected_language in LANGUAGES
                else 0
            )
            lang_col, count_col = st.columns([1.4, 1], vertical_alignment="center")
            with lang_col:
                language = st.selectbox(
                    "Language",
                    LANGUAGES,
                    index=default_idx,
                    format_func=lambda key: get_language_spec(key).label,
                )
            char_count = len(code_input)
            over_limit = char_count > MAX_CODE_CHARS
            with count_col:
                color = "red" if over_limit else "gray"
                st.markdown(f":{color}[{char_count:,} / {MAX_CODE_CHARS:,} chars]")

            if st.session_state.detected_language:
                det_label = get_language_spec(st.session_state.detected_language).label
                st.caption(f"Detected **{det_label}** from the uploaded file extension.")

            generate = st.button(
                "Generate comments",
                type="primary",
                icon=":material/auto_awesome:",
                disabled=not code_input.strip() or over_limit,
                width="stretch",
            )

    with right:
        with st.container(border=True):
            st.subheader("Commented code", anchor=False)

            if generate:
                if over_limit:
                    st.error(
                        f"That's {char_count:,} characters — please keep it under {MAX_CODE_CHARS:,}."
                    )
                elif engine_choice == "Python Analyzer":
                    st.session_state.output = generate_local_comments(
                        code_input, language, style=style_key
                    )
                    st.session_state.output_source = code_input
                else:
                    with st.spinner("Generating comments via Ollama..."):
                        try:
                            raw_reply = call_ollama(
                                build_prompt(code_input, language, style=style_key)
                            )
                            st.session_state.output = strip_code_fence(raw_reply)
                            st.session_state.output_source = code_input
                        except OllamaConnectionError:
                            st.error(
                                f"Couldn't reach Ollama at {OLLAMA_URL}. "
                                "Start Ollama locally or switch Engine to Python Analyzer."
                            )
                        except OllamaTimeoutError:
                            st.error(
                                "Ollama took too long to respond. Try a shorter snippet or switch to Python Analyzer."
                            )
                        except Exception as exc:  # noqa: BLE001
                            st.error(f"Failed to generate comments: {exc}")

            if st.session_state.output:
                spec = get_language_spec(language)
                _, stats, _ = compute_diff_and_stats(
                    st.session_state.output_source, st.session_state.output, language
                )
                st.caption(
                    f"+{stats.added_comment_lines} comment lines · "
                    f"{stats.commented_lines} total lines · {spec.label}"
                )
                st.code(
                    st.session_state.output,
                    language=spec.pygments,
                    line_numbers=True,
                )
                st.download_button(
                    f"Download commented.{spec.extension}",
                    st.session_state.output,
                    file_name=f"commented.{spec.extension}",
                    icon=":material/download:",
                    width="content",
                )
            else:
                st.info(
                    "Paste a snippet or load a sample on the left to generate structured comments.",
                    icon=":material/code:",
                )
