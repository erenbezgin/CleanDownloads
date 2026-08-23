"""
Shared utility functions for CleanMyDownloads.

Provides SHA-256 hashing, human-readable size formatting,
file-extension-to-category mapping, and safe file-move helpers.
"""

from __future__ import annotations

import hashlib
import os
from datetime import datetime
from pathlib import Path

# ── File-extension → category mapping ─────────────────────────────────────────

CATEGORY_MAP: dict[str, str] = {
    # Documents
    ".pdf": "Documents", ".docx": "Documents", ".doc": "Documents",
    ".txt": "Documents", ".xlsx": "Documents", ".xls": "Documents",
    ".pptx": "Documents", ".ppt": "Documents", ".csv": "Documents",
    ".epub": "Documents", ".odt": "Documents", ".rtf": "Documents",
    # Images
    ".png": "Images", ".jpg": "Images", ".jpeg": "Images",
    ".gif": "Images", ".svg": "Images", ".webp": "Images",
    ".ico": "Images", ".bmp": "Images", ".tiff": "Images",
    # Archives
    ".zip": "Archives", ".tar": "Archives", ".gz": "Archives",
    ".rar": "Archives", ".7z": "Archives", ".bz2": "Archives",
    ".xz": "Archives",
    # Installers
    ".exe": "Installers", ".msi": "Installers", ".dmg": "Installers",
    ".pkg": "Installers", ".deb": "Installers", ".rpm": "Installers",
    ".appimage": "Installers",
    # Media
    ".mp4": "Media", ".mkv": "Media", ".mp3": "Media",
    ".wav": "Media", ".mov": "Media", ".avi": "Media",
    ".flac": "Media", ".aac": "Media", ".ogg": "Media",
    ".webm": "Media",
    # Code
    ".py": "Code", ".java": "Code", ".cpp": "Code", ".c": "Code",
    ".js": "Code", ".ts": "Code", ".html": "Code", ".css": "Code",
    ".json": "Code", ".sql": "Code", ".rb": "Code", ".go": "Code",
    ".rs": "Code", ".sh": "Code", ".bat": "Code", ".ps1": "Code",
    ".xml": "Code", ".yaml": "Code", ".yml": "Code", ".toml": "Code",
    ".md": "Code", ".ini": "Code",
}

CATEGORY_ICONS: dict[str, str] = {
    "Documents": "[DOC]",
    "Images": "[IMG]",
    "Archives": "[ARC]",
    "Installers": "[INS]",
    "Media": "[MED]",
    "Code": "[COD]",
    "Other": "[OTH]",
}

# ── Hashing ───────────────────────────────────────────────────────────────────

HASH_CHUNK_SIZE: int = 8192  # 8 KB read chunks


def sha256_hash(filepath: Path) -> str:
    """Return the hex-digest SHA-256 hash of a file.

    Reads the file in chunks to handle arbitrarily large files
    without consuming excessive memory.
    """
    hasher = hashlib.sha256()
    with open(filepath, "rb") as fh:
        while chunk := fh.read(HASH_CHUNK_SIZE):
            hasher.update(chunk)
    return hasher.hexdigest()


# ── Size formatting ──────────────────────────────────────────────────────────

def human_readable_size(size_bytes: int | float) -> str:
    """Convert byte count to a compact, human-readable string."""
    if size_bytes < 0:
        return "0 B"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if abs(size_bytes) < 1024.0:
            return f"{size_bytes:,.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:,.1f} PB"


# ── Category helper ──────────────────────────────────────────────────────────

def get_category(filepath: Path) -> str:
    """Return the category name for a given file based on its extension."""
    ext = filepath.suffix.lower()
    return CATEGORY_MAP.get(ext, "Other")


# ── Safe file move ───────────────────────────────────────────────────────────

def safe_move(src: Path, dest_dir: Path) -> Path:
    """Move *src* into *dest_dir*, avoiding overwrites.

    If a file with the same name already exists at the destination,
    a timestamp suffix is appended before the extension so that no
    data is ever lost.

    Returns the final destination ``Path``.
    """
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name

    if dest.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        dest = dest_dir / f"{src.stem}_{stamp}{src.suffix}"

    # Handle edge case: if even the timestamped name exists
    counter = 1
    original_dest = dest
    while dest.exists():
        dest = dest_dir / f"{original_dest.stem}_{counter}{original_dest.suffix}"
        counter += 1

    import shutil
    shutil.move(str(src), str(dest))
    return dest


# ── Directory validation ─────────────────────────────────────────────────────

def validate_directory(path: Path) -> Path:
    """Ensure *path* is an existing directory; raise otherwise."""
    resolved = path.resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Path does not exist: {resolved}")
    if not resolved.is_dir():
        raise NotADirectoryError(f"Not a directory: {resolved}")
    return resolved


# ── File collection ──────────────────────────────────────────────────────────

def collect_files(directory: Path, recursive: bool = False) -> list[Path]:
    """Return a sorted list of files in *directory*.

    Hidden files (name starting with '.') are skipped.
    If *recursive* is True, descends into subdirectories.
    """
    files: list[Path] = []
    if recursive:
        for item in directory.rglob("*"):
            if item.is_file() and not item.name.startswith("."):
                files.append(item)
    else:
        for item in directory.iterdir():
            if item.is_file() and not item.name.startswith("."):
                files.append(item)
    return sorted(files)


def total_size(files: list[Path]) -> int:
    """Return the combined size in bytes of all *files*."""
    return sum(f.stat().st_size for f in files if f.exists())
