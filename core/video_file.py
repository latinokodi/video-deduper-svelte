"""
Video file metadata extraction and thumbnail generation.
Optimized for performance with caching and parallel processing support.
"""

import os
import cv2
import logging
import hashlib
from pathlib import Path
from typing import Optional, Tuple, Union
from PIL.Image import Image as PILImage
from dataclasses import dataclass
from PIL import Image
import threading

from .utils import SuppressStderr, format_size, format_duration

logger = logging.getLogger(__name__)

# Thread-local storage for OpenCV VideoCapture instances
_thread_local = threading.local()


@dataclass
class VideoMetadata:
    """Immutable video metadata container."""

    path: str
    filename: str
    size: int
    duration: float = 0.0
    width: int = 0
    height: int = 0
    codec: str = "Unknown"
    valid: bool = False
    file_hash: Optional[str] = None

    @property
    def formatted_size(self) -> str:
        return format_size(self.size)

    @property
    def formatted_duration(self) -> str:
        return format_duration(self.duration)

    @property
    def resolution(self) -> str:
        return (
            f"{self.width}x{self.height}"
            if self.width > 0 and self.height > 0
            else "Unknown"
        )


class VideoFile:
    """
    Video file handler with optimized metadata extraction and thumbnail generation.

    Features:
    - Lazy loading of metadata
    - Cached thumbnail generation
    - Thread-safe operations
    - Memory-efficient frame extraction
    """

    # Class-level cache for thumbnails
    _thumbnail_cache: dict = {}
    _cache_lock = threading.Lock()
    _max_cache_size = 100

    def __init__(self, path: str, lazy: bool = False):
        """
        Initialize VideoFile.

        Args:
            path: Absolute path to video file
            lazy: If True, metadata is extracted on first access
        """
        self._path = str(Path(path).resolve())
        self._metadata: Optional[VideoMetadata] = None
        self._metadata_extracted = False

        if not lazy:
            self._extract_metadata()

    @property
    def path(self) -> str:
        return self._path

    @property
    def filename(self) -> str:
        return Path(self._path).name

    @property
    def size(self) -> int:
        if self._metadata is None:
            try:
                return os.path.getsize(self._path)
            except OSError:
                return 0
        return self._metadata.size

    @property
    def duration(self) -> float:
        self._ensure_metadata()
        return self._metadata.duration if self._metadata else 0.0

    @property
    def width(self) -> int:
        self._ensure_metadata()
        return self._metadata.width if self._metadata else 0

    @property
    def height(self) -> int:
        self._ensure_metadata()
        return self._metadata.height if self._metadata else 0

    @property
    def codec(self) -> str:
        self._ensure_metadata()
        return self._metadata.codec if self._metadata else "Unknown"

    @property
    def valid(self) -> bool:
        self._ensure_metadata()
        return self._metadata.valid if self._metadata else False

    @property
    def formatted_size(self) -> str:
        return format_size(self.size)

    @property
    def formatted_duration(self) -> str:
        return format_duration(self.duration)

    def _ensure_metadata(self):
        """Ensure metadata is extracted."""
        if not self._metadata_extracted:
            self._extract_metadata()

    def _extract_metadata(self):
        """
        Extract video metadata using OpenCV with optimized settings.
        Uses fast frame count estimation for large files.
        """
        try:
            file_size = os.path.getsize(self._path)

            with SuppressStderr():
                cap = cv2.VideoCapture(self._path)

                if not cap.isOpened():
                    self._metadata = VideoMetadata(
                        path=self._path,
                        filename=self.filename,
                        size=file_size,
                        valid=False,
                    )
                    self._metadata_extracted = True
                    return

                # Get basic properties
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_count = cap.get(cv2.CAP_PROP_FRAME_COUNT)
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

                # Calculate duration
                duration = 0.0
                if fps > 0 and frame_count > 0:
                    duration = frame_count / fps

                # Decode codec
                fourcc = int(cap.get(cv2.CAP_PROP_FOURCC))
                codec = self._decode_fourcc(fourcc)

                cap.release()

                self._metadata = VideoMetadata(
                    path=self._path,
                    filename=self.filename,
                    size=file_size,
                    duration=duration,
                    width=width,
                    height=height,
                    codec=codec,
                    valid=duration > 0,
                )

        except Exception as e:
            logger.error(f"Error reading metadata for {self._path}: {e}")
            self._metadata = VideoMetadata(
                path=self._path,
                filename=self.filename,
                size=os.path.getsize(self._path) if os.path.exists(self._path) else 0,
                valid=False,
            )
        finally:
            self._metadata_extracted = True

    def _decode_fourcc(self, cc: int) -> str:
        """Decode the FourCC integer to a string."""
        try:
            if cc == 0:
                return "Unknown"
            return "".join([chr((cc >> 8 * i) & 0xFF) for i in range(4)]).strip()
        except Exception:
            return "Unknown"

    def get_thumbnail(
        self,
        position_ratio: float = 0.2,
        size: Tuple[int, int] = (400, 300),
        use_cache: bool = True,
    ) -> Union[PILImage, None]:
        """
        Generate thumbnail at specified position with caching.

        Args:
            position_ratio: Position in video (0.0 to 1.0)
            size: Target thumbnail size (width, height)
            use_cache: Whether to use thumbnail cache

        Returns:
            PIL Image or None if failed
        """
        self._ensure_metadata()

        if not self.valid or self.duration <= 0:
            return None

        # Clamp position_ratio
        position_ratio = max(0.0, min(1.0, position_ratio))

        # Generate cache key
        cache_key = None
        if use_cache:
            cache_key = f"{self._path}:{position_ratio}:{size}"
            cache_key = hashlib.md5(cache_key.encode()).hexdigest()

            with self._cache_lock:
                if cache_key in self._thumbnail_cache:
                    return self._thumbnail_cache[cache_key].copy()

        try:
            with SuppressStderr():
                cap = cv2.VideoCapture(self._path)

                if not cap.isOpened():
                    return None

                # Seek to position
                timestamp = self.duration * position_ratio
                cap.set(cv2.CAP_PROP_POS_MSEC, timestamp * 1000)

                ret, frame = cap.read()
                cap.release()

                if not ret or frame is None:
                    return None

                # Convert and resize
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb)

                # Use high-quality downsampling
                img.thumbnail(size, Image.Resampling.LANCZOS)

                # Cache the result
                if use_cache and cache_key:
                    with self._cache_lock:
                        self._thumbnail_cache[cache_key] = img.copy()
                        # Limit cache size
                        if len(self._thumbnail_cache) > self._max_cache_size:
                            oldest_key = next(iter(self._thumbnail_cache))
                            del self._thumbnail_cache[oldest_key]

                return img

        except Exception as e:
            logger.error(f"Error generating thumbnail for {self._path}: {e}")
            return None

    def get_file_hash(self, chunk_size: int = 8192) -> Union[str, None]:
        """
        Compute file hash for duplicate detection.

        Args:
            chunk_size: Size of chunks to read

        Returns:
            MD5 hash string or None
        """
        if self._metadata and self._metadata.file_hash:
            return self._metadata.file_hash

        try:
            hash_obj = hashlib.md5()
            with open(self._path, "rb") as f:
                while chunk := f.read(chunk_size):
                    hash_obj.update(chunk)
            file_hash = hash_obj.hexdigest()

            if self._metadata:
                self._metadata.file_hash = file_hash

            return file_hash
        except Exception as e:
            logger.error(f"Error computing hash for {self._path}: {e}")
            return None

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        self._ensure_metadata()
        return {
            "path": self._path,
            "filename": self.filename,
            "size": self.size,
            "duration": self.duration,
            "width": self.width,
            "height": self.height,
            "codec": self.codec,
            "valid": self.valid,
        }

    def __repr__(self) -> str:
        return f"VideoFile({self.filename}, {self.formatted_duration}, {self.formatted_size})"

    def __eq__(self, other) -> bool:
        if not isinstance(other, VideoFile):
            return False
        return self._path == other._path

    def __hash__(self) -> int:
        return hash(self._path)
