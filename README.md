# CommentCraft — Pure-Python Code Comment Generator

A 100% pure-Python application that turns dense source code into clear, maintainable code with structured module, class, function, block, and inline comments. It runs out of the box using only the Python 3.10+ standard library (zero JavaScript, TypeScript, or Node dependencies), and optionally connects to a local Ollama model or Streamlit.

## Features

- **100% Pure Python**: Built entirely with Python 3 standard library modules (`http.server`, `ast`, `difflib`, `urllib.request`, `email.parser`, `argparse`, `unittest`).
- **Dual Commenting Engines**:
  - **Python Analyzer**: Built-in AST commenter for Python and structural parser for other languages that guarantees every original line is preserved verbatim.
  - **Ollama LLM**: Optional local Ollama integration (`http://localhost:11434/api/generate`) for natural-language documentation.
- **Three Interfaces**:
  - Zero-dependency pure-Python Web Studio (`python3 app.py`)
  - Command-Line Interface (`python3 app.py --cli <file>`)
  - Optional Streamlit UI (`streamlit run app.py`)
- **8 Supported Target Languages**: Python, JavaScript, TypeScript, Java, C++, C#, Go, and Ruby.
- **Developer Workflow**: File upload with automatic language detection, Concise / Balanced / Detailed comment density, syntax highlighting, unified diff view, dark/light code viewer themes, session history with restore, and matching-extension file download.

## Requirements

- Python 3.10 or newer (standard library only for Web Studio and CLI)
- Optional: [Ollama](https://ollama.com/) for local LLM commenting
- Optional: `streamlit>=1.40` if you prefer launching with Streamlit

## Quick Start

### 1. Run the Pure-Python Web Studio (Zero Dependencies)

```bash
python3 app.py
```

Open <http://localhost:3000> (override with `--host` / `--port` or `HOST` / `PORT`).

### 2. Run from the Command Line (CLI)

```bash
# Print commented code to stdout
python3 app.py --cli path/to/script.py --style balanced

# Save commented output to a file
python3 app.py --cli path/to/script.py --style detailed --output commented.py

# Use local Ollama instead of the built-in analyzer
python3 app.py --cli path/to/script.py --engine ollama
```

### 3. Run with Streamlit (Optional)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

### 4. Configure Local Ollama (Optional)

```bash
ollama serve
ollama pull llama3
cp config.example.py config.py
```

You can also configure settings via environment variables:

```bash
export OLLAMA_URL="http://localhost:11434/api/generate"
export OLLAMA_MODEL="llama3:latest"
export REQUEST_TIMEOUT_SECONDS=90
```

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Project Structure

```text
.
├── app.py                   # Unified Python entrypoint (Web Studio, CLI, Streamlit)
├── pyproject.toml           # Standard Python project metadata & CLI script
├── requirements.txt         # Optional Streamlit dependency
├── config.example.py        # Local configuration template
├── services/
│   ├── commenter.py         # Python AST + multi-language structural commenter
│   ├── highlighter.py       # Pure-Python syntax highlighter & diff stats
│   ├── languages.py         # Language specs, extension detection & examples
│   ├── ollama.py            # Prompt builder & stdlib Ollama HTTP client
│   └── settings.py          # Config & environment variable loader
├── ui/
│   ├── app.py               # Runtime dispatcher (Web Studio vs Streamlit)
│   ├── web_server.py        # Pure-Python ThreadingHTTPServer & session store
│   ├── templates.py         # Server-rendered semantic HTML components
│   ├── styles.py            # Embedded CSS design system
│   └── streamlit_app.py     # Optional Streamlit interface
└── tests/
    └── test_core.py         # Pure-Python unittest test suite
```
