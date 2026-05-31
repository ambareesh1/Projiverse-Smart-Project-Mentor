"""ZIP extraction rules — ignored paths, binary detection, language mapping."""

from __future__ import annotations

from pathlib import PurePosixPath

# Directory names skipped during extraction (any path segment match, case-insensitive).
IGNORED_DIR_NAMES: frozenset[str] = frozenset(
    {
        "node_modules",
        ".git",
        "dist",
        "build",
        ".next",
        "bin",
        "obj",
        "target",
        "__pycache__",
        ".venv",
        "venv",
        ".idea",
        ".vscode",
        "coverage",
        "__MACOSX",
        ".svn",
        ".hg",
        ".terraform",
        "$Recycle.Bin",
        "System Volume Information",
        ".Trash",
        ".cache",
        "vendor",
    }
)

# Executable / script extensions never extracted — static analysis only, no execution.
DANGEROUS_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".bat",
        ".cmd",
        ".ps1",
        ".msi",
        ".com",
        ".scr",
        ".vbs",
        ".jsm",
    }
)

# Sensitive filenames — extracted for scanning but flagged; content is redacted before LLM.
SENSITIVE_FILE_NAMES: frozenset[str] = frozenset(
    {
        ".env",
        ".env.local",
        ".env.production",
        ".env.development",
        "credentials.json",
        "secrets.json",
        "id_rsa",
        "id_dsa",
        "id_ecdsa",
        "id_ed25519",
    }
)

# ZIP archive magic bytes (local file header, empty archive, spanned archive).
ZIP_MAGIC_BYTES: frozenset[bytes] = frozenset(
    {
        b"PK\x03\x04",
        b"PK\x05\x06",
        b"PK\x07\x08",
    }
)

# Extensions treated as binary — never read as text, not indexed for analysis.
BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".png",
        ".jpg",
        ".jpeg",
        ".gif",
        ".webp",
        ".ico",
        ".bmp",
        ".svg",
        ".pdf",
        ".exe",
        ".dll",
        ".so",
        ".dylib",
        ".a",
        ".o",
        ".obj",
        ".class",
        ".jar",
        ".war",
        ".pyc",
        ".pyo",
        ".zip",
        ".tar",
        ".gz",
        ".bz2",
        ".xz",
        ".7z",
        ".rar",
        ".mp3",
        ".mp4",
        ".avi",
        ".mov",
        ".mkv",
        ".wav",
        ".flac",
        ".woff",
        ".woff2",
        ".ttf",
        ".eot",
        ".otf",
        ".bin",
        ".dat",
        ".wasm",
        ".sqlite",
        ".db",
        ".lockb",
    }
)

EXTENSION_TO_LANGUAGE: dict[str, str] = {
    ".py": "python",
    ".pyw": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".php": "php",
    ".cs": "csharp",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".c": "c",
    ".h": "c",
    ".hpp": "cpp",
    ".swift": "swift",
    ".scala": "scala",
    ".sql": "sql",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sass": "sass",
    ".less": "less",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".xml": "xml",
    ".md": "markdown",
    ".markdown": "markdown",
    ".sh": "shell",
    ".bash": "shell",
    ".zsh": "shell",
    ".dockerfile": "dockerfile",
    ".env": "env",
    ".ini": "ini",
    ".cfg": "ini",
    ".conf": "ini",
    ".vue": "vue",
    ".svelte": "svelte",
    ".dart": "dart",
    ".r": "r",
    ".lua": "lua",
    ".pl": "perl",
    ".ex": "elixir",
    ".exs": "elixir",
    ".erl": "erlang",
    ".hs": "haskell",
    ".clj": "clojure",
    ".fs": "fsharp",
    ".vb": "vbnet",
    ".m": "objectivec",
    ".mm": "objectivec",
    ".proto": "protobuf",
    ".graphql": "graphql",
    ".gql": "graphql",
    ".tf": "terraform",
    ".hcl": "hcl",
}


def normalize_zip_path(raw_path: str) -> str:
    """Normalize archive member path to forward-slash POSIX form."""
    return str(PurePosixPath(raw_path.replace("\\", "/")))


def path_has_ignored_dir(relative_path: str) -> bool:
    parts = PurePosixPath(relative_path).parts
    return any(part.lower() in IGNORED_DIR_NAMES for part in parts)


def get_extension(path: str) -> str | None:
    suffix = PurePosixPath(path).suffix.lower()
    if not suffix:
        name = PurePosixPath(path).name.lower()
        if name == "dockerfile":
            return ".dockerfile"
        if name.startswith(".env"):
            return ".env"
        return None
    return suffix


def detect_language(path: str) -> str | None:
    ext = get_extension(path)
    if ext is None:
        return None
    return EXTENSION_TO_LANGUAGE.get(ext)


def is_binary_extension(path: str) -> bool:
    ext = get_extension(path)
    return ext in BINARY_EXTENSIONS if ext else False


def is_dangerous_extension(path: str) -> bool:
    ext = get_extension(path)
    return ext in DANGEROUS_EXTENSIONS if ext else False


def is_sensitive_filename(path: str) -> bool:
    name = PurePosixPath(path).name.lower()
    if name in SENSITIVE_FILE_NAMES:
        return True
    if name.startswith(".env"):
        return True
    if name.endswith((".pem", ".key", ".p12", ".pfx")):
        return True
    return False


def is_valid_zip_content(file_bytes: bytes) -> bool:
    if len(file_bytes) < 4:
        return False
    return file_bytes[:4] in ZIP_MAGIC_BYTES
