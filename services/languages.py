"""Language metadata, extension detection, and curated code examples."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class LanguageSpec:
    key: str
    label: str
    extension: str
    pygments: str
    line_comment: str
    block_start: str
    block_end: str


@dataclass(frozen=True)
class CodeExample:
    id: str
    title: str
    summary: str
    language: str
    code: str


LANGUAGE_SPECS: tuple[LanguageSpec, ...] = (
    LanguageSpec("python", "Python", "py", "python", "#", '"""', '"""'),
    LanguageSpec("javascript", "JavaScript", "js", "javascript", "//", "/*", "*/"),
    LanguageSpec("typescript", "TypeScript", "ts", "typescript", "//", "/*", "*/"),
    LanguageSpec("java", "Java", "java", "java", "//", "/*", "*/"),
    LanguageSpec("c++", "C++", "cpp", "cpp", "//", "/*", "*/"),
    LanguageSpec("c#", "C#", "cs", "csharp", "//", "/*", "*/"),
    LanguageSpec("go", "Go", "go", "go", "//", "/*", "*/"),
    LanguageSpec("ruby", "Ruby", "ruby", "ruby", "#", "=begin", "=end"),
)

LANGUAGES: list[str] = [spec.key for spec in LANGUAGE_SPECS]
LANGUAGE_MAP: dict[str, LanguageSpec] = {spec.key: spec for spec in LANGUAGE_SPECS}
LANGUAGE_TO_PYGMENTS: dict[str, str] = {spec.key: spec.pygments for spec in LANGUAGE_SPECS}
LANGUAGE_TO_EXTENSION: dict[str, str] = {spec.key: spec.extension for spec in LANGUAGE_SPECS}

EXTENSION_TO_LANGUAGE: dict[str, str] = {
    "py": "python",
    "js": "javascript",
    "mjs": "javascript",
    "ts": "typescript",
    "tsx": "typescript",
    "java": "java",
    "cpp": "c++",
    "cc": "c++",
    "cxx": "c++",
    "hpp": "c++",
    "h": "c++",
    "cs": "c#",
    "go": "go",
    "rb": "ruby",
}

COMMENT_STYLES: tuple[tuple[str, str, str], ...] = (
    ("concise", "Concise", "Brief headers and key logic notes"),
    ("balanced", "Balanced", "Function summaries, block context, and key lines"),
    ("detailed", "Detailed", "Thorough docstrings, section notes, and step-by-step lines"),
)

CODE_EXAMPLES: tuple[CodeExample, ...] = (
    CodeExample(
        id="python-retry",
        title="Exponential Backoff Fetcher",
        summary="Retries transient failures with bounded exponential delay and jitter.",
        language="python",
        code=(
            "import random\n"
            "import time\n"
            "\n"
            "\n"
            "def fetch_with_retry(fetcher, max_attempts=4, base_delay=0.5):\n"
            "    last_error = None\n"
            "    for attempt in range(max_attempts):\n"
            "        try:\n"
            "            return fetcher()\n"
            "        except RuntimeError as exc:\n"
            "            last_error = exc\n"
            "            if attempt == max_attempts - 1:\n"
            "                break\n"
            "            delay = base_delay * (2 ** attempt)\n"
            "            jitter = random.uniform(0, delay * 0.25)\n"
            "            time.sleep(delay + jitter)\n"
            "    raise last_error\n"
        ),
    ),
    CodeExample(
        id="python-cache",
        title="TTL In-Memory Cache",
        summary="Stores key-value pairs with monotonic expiry timestamps and pruning.",
        language="python",
        code=(
            "import time\n"
            "\n"
            "\n"
            "class TTLCache:\n"
            "    def __init__(self, ttl_seconds=60.0):\n"
            "        self.ttl_seconds = ttl_seconds\n"
            "        self._store = {}\n"
            "\n"
            "    def set(self, key, value):\n"
            "        expires_at = time.monotonic() + self.ttl_seconds\n"
            "        self._store[key] = (value, expires_at)\n"
            "\n"
            "    def get(self, key, default=None):\n"
            "        entry = self._store.get(key)\n"
            "        if entry is None:\n"
            "            return default\n"
            "        value, expires_at = entry\n"
            "        if time.monotonic() > expires_at:\n"
            "            del self._store[key]\n"
            "            return default\n"
            "        return value\n"
        ),
    ),
    CodeExample(
        id="go-worker",
        title="Bounded Worker Pool",
        summary="Distributes jobs across fixed goroutines and collects results safely.",
        language="go",
        code=(
            "package worker\n"
            "\n"
            "import \"sync\"\n"
            "\n"
            "func RunPool(jobs []int, workers int, fn func(int) int) []int {\n"
            "    input := make(chan int, len(jobs))\n"
            "    output := make(chan int, len(jobs))\n"
            "    var wg sync.WaitGroup\n"
            "\n"
            "    for i := 0; i < workers; i++ {\n"
            "        wg.Add(1)\n"
            "        go func() {\n"
            "            defer wg.Done()\n"
            "            for job := range input {\n"
            "                output <- fn(job)\n"
            "            }\n"
            "        }()\n"
            "    }\n"
            "\n"
            "    for _, job := range jobs {\n"
            "        input <- job\n"
            "    }\n"
            "    close(input)\n"
            "    wg.Wait()\n"
            "    close(output)\n"
            "\n"
            "    results := make([]int, 0, len(jobs))\n"
            "    for res := range output {\n"
            "        results = append(results, res)\n"
            "    }\n"
            "    return results\n"
            "}\n"
        ),
    ),
    CodeExample(
        id="java-rate-limiter",
        title="Token Bucket Limiter",
        summary="Smoothly throttles requests using refilled fractional tokens.",
        language="java",
        code=(
            "public class TokenBucket {\n"
            "    private final double capacity;\n"
            "    private final double refillPerSecond;\n"
            "    private double tokens;\n"
            "    private long lastRefillNanos;\n"
            "\n"
            "    public TokenBucket(double capacity, double refillPerSecond) {\n"
            "        this.capacity = capacity;\n"
            "        this.refillPerSecond = refillPerSecond;\n"
            "        this.tokens = capacity;\n"
            "        this.lastRefillNanos = System.nanoTime();\n"
            "    }\n"
            "\n"
            "    public synchronized boolean tryConsume(double amount) {\n"
            "        refill();\n"
            "        if (tokens < amount) {\n"
            "            return false;\n"
            "        }\n"
            "        tokens -= amount;\n"
            "        return true;\n"
            "    }\n"
            "\n"
            "    private void refill() {\n"
            "        long now = System.nanoTime();\n"
            "        double elapsed = (now - lastRefillNanos) / 1_000_000_000.0;\n"
            "        tokens = Math.min(capacity, tokens + elapsed * refillPerSecond);\n"
            "        lastRefillNanos = now;\n"
            "    }\n"
            "}\n"
        ),
    ),
    CodeExample(
        id="cpp-ring-buffer",
        title="Fixed-Capacity Ring Buffer",
        summary="Circular queue with O(1) push and pop over preallocated storage.",
        language="c++",
        code=(
            "#include <vector>\n"
            "#include <stdexcept>\n"
            "\n"
            "template <typename T>\n"
            "class RingBuffer {\n"
            "public:\n"
            "    explicit RingBuffer(size_t capacity)\n"
            "        : data_(capacity), head_(0), tail_(0), count_(0) {}\n"
            "\n"
            "    bool push(const T& value) {\n"
            "        if (count_ == data_.size()) {\n"
            "            return false;\n"
            "        }\n"
            "        data_[tail_] = value;\n"
            "        tail_ = (tail_ + 1) % data_.size();\n"
            "        ++count_;\n"
            "        return true;\n"
            "    }\n"
            "\n"
            "    T pop() {\n"
            "        if (count_ == 0) {\n"
            "            throw std::underflow_error(\"Buffer is empty\");\n"
            "        }\n"
            "        T item = data_[head_];\n"
            "        head_ = (head_ + 1) % data_.size();\n"
            "        --count_;\n"
            "        return item;\n"
            "    }\n"
            "\n"
            "private:\n"
            "    std::vector<T> data_;\n"
            "    size_t head_, tail_, count_;\n"
            "};\n"
        ),
    ),
    CodeExample(
        id="ruby-ledger",
        title="Invoice Totals Aggregator",
        summary="Groups line items by currency and calculates net and tax totals.",
        language="ruby",
        code=(
            "class InvoiceSummary\n"
            "  def initialize(items, tax_rate: 0.08)\n"
            "    @items = items\n"
            "    @tax_rate = tax_rate\n"
            "  end\n"
            "\n"
            "  def totals_by_currency\n"
            "    grouped = @items.group_by { |item| item[:currency] }\n"
            "    grouped.transform_values do |entries|\n"
            "      subtotal = entries.sum { |e| e[:price] * e[:qty] }\n"
            "      tax = (subtotal * @tax_rate).round(2)\n"
            "      { subtotal: subtotal.round(2), tax: tax, total: (subtotal + tax).round(2) }\n"
            "    end\n"
            "  end\n"
            "end\n"
        ),
    ),
)

EXAMPLES_BY_ID: dict[str, CodeExample] = {ex.id: ex for ex in CODE_EXAMPLES}


def detect_language_from_filename(filename: str) -> str | None:
    """Return a supported language key based on the filename extension, or None."""
    if not filename or "." not in filename:
        return None
    ext = filename.rsplit(".", 1)[-1].strip().lower()
    return EXTENSION_TO_LANGUAGE.get(ext)


def get_language_spec(language: str) -> LanguageSpec:
    """Return metadata for the given language, defaulting to Python."""
    return LANGUAGE_MAP.get(language, LANGUAGE_MAP["python"])
