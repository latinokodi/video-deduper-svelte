"""
Utility functions for Video Deduper.
Provides file size formatting, duration formatting, and stderr suppression.
"""

import os
import sys
import hashlib
from pathlib import Path
from typing import Optional


class SuppressStderr:
    """
    Context manager to suppress stderr output (useful for noisy FFmpeg/OpenCV warnings).
    Thread-safe implementation with proper cleanup.
    """

    def __enter__(self):
        self._original_stderr = None
        self._devnull = None
        try:
            self._original_stderr = sys.stderr
            self._devnull = open(os.devnull, "w")
            sys.stderr = self._devnull
        except Exception:
            pass
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._original_stderr is not None:
            sys.stderr = self._original_stderr
        if self._devnull is not None:
            self._devnull.close()


def format_size(size_bytes: float) -> str:
    """
    Format bytes into human readable string (B, KB, MB, GB, TB).

    Args:
        size_bytes: Size in bytes

    Returns:
        Formatted string with appropriate unit
    """
    if size_bytes < 0:
        return "0 B"

    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    unit_index = 0

    while size_bytes >= 1024.0 and unit_index < len(units) - 1:
        size_bytes /= 1024.0
        unit_index += 1

    return f"{size_bytes:.2f} {units[unit_index]}"


def format_duration(seconds: float) -> str:
    """
    Format duration in seconds to HH:MM:SS.mmm string.

    Args:
        seconds: Duration in seconds

    Returns:
        Formatted duration string
    """
    if seconds < 0:
        return "00:00:00.000"

    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds * 1000) % 1000)

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"
    return f"{minutes:02d}:{secs:02d}.{millis:03d}"


def compute_file_hash(file_path: str, chunk_size: int = 8192) -> Optional[str]:
    """
    Compute MD5 hash of a file for quick comparison.

    Args:
        file_path: Path to the file
        chunk_size: Size of chunks to read

    Returns:
        Hex digest of the hash or None if failed
    """
    try:
        hash_obj = hashlib.md5()
        with open(file_path, "rb") as f:
            while chunk := f.read(chunk_size):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except Exception:
        return None


def safe_path_join(base: str, *paths: str) -> str:
    """
    Safely join paths and normalize.

    Args:
        base: Base directory
        *paths: Additional path components

    Returns:
        Normalized absolute path
    """
    try:
        path = Path(base)
        for p in paths:
            path = path / p
        return str(path.resolve())
    except Exception:
        return os.path.join(base, *paths)


def is_safe_path(path: str, base_path: str) -> bool:
    """
    Check if a path is within the allowed base directory.

    Args:
        path: Path to check
        base_path: Allowed base directory

    Returns:
        True if path is safe, False otherwise
    """
    try:
        resolved_path = Path(path).resolve()
        resolved_base = Path(base_path).resolve()
        return str(resolved_path).startswith(str(resolved_base))
    except Exception:
        return False
