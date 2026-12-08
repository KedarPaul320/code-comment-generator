"""Application UI entrypoint supporting both pure-Python web server and Streamlit."""

from __future__ import annotations


def is_running_in_streamlit() -> bool:
    """Return True only when executed inside an active `streamlit run` session."""
    try:
        from streamlit.runtime import exists  # type: ignore[import-not-found]
    except ImportError:
        return False
    return bool(exists())


def run_app(*, host: str | None = None, port: int | None = None) -> None:
    """Launch Streamlit UI when invoked via Streamlit, otherwise run the pure-Python web studio."""
    if is_running_in_streamlit():
        from ui.streamlit_app import run_streamlit_app

        run_streamlit_app()
        return

    from ui.web_server import run_server

    run_server(host=host, port=port)
