"""
Video scanner module with parallel processing and optimized duplicate detection.
Implements multiple detection strategies: duration, resolution, and file hash.
"""

import threading
from pathlib import Path
from typing import List, Callable, Optional, Set
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict
import logging

from .video_file import VideoFile
from .utils import is_safe_path

logger = logging.getLogger(__name__)

# Extended video extensions
VIDEO_EXTENSIONS: Set[str] = {
    ".mp4",
    ".mkv",
    ".avi",
    ".mov",
    ".wmv",
    ".flv",
    ".webm",
    ".m4v",
    ".mpg",
    ".mpeg",
    ".m2v",
    ".ts",
    ".mts",
    ".m2ts",
    ".vob",
    ".ogv",
    ".3gp",
    ".3g2",
    ".f4v",
    ".f4p",
    ".f4a",
    ".f4b",
    ".divx",
    ".xvid",
}


class ScanResult:
    """Container for scan results with metadata."""

    def __init__(self):
        self.groups: List[List[VideoFile]] = []
        self.total_files: int = 0
        self.valid_files: int = 0
        self.duplicate_groups: int = 0
        self.total_duplicates: int = 0
        self.scan_time: float = 0.0
        self.errors: List[str] = []

    def to_dict(self) -> dict:
        return {
            "groups": [[v.to_dict() for v in group] for group in self.groups],
            "total_files": self.total_files,
            "valid_files": self.valid_files,
            "duplicate_groups": self.duplicate_groups,
            "total_duplicates": self.total_duplicates,
            "scan_time": self.scan_time,
            "errors": self.errors,
        }


class Scanner:
    """
    High-performance video scanner with parallel processing.

    Features:
    - Parallel file processing with ThreadPoolExecutor
    - Multiple duplicate detection strategies
    - Progress callbacks with cancellation support
    - Memory-efficient streaming results
    """

    def __init__(self, max_workers: int = 4):
        """
        Initialize scanner.

        Args:
            max_workers: Maximum number of parallel worker threads
        """
        self._stop_event = threading.Event()
        self._max_workers = max_workers
        self._scan_lock = threading.Lock()

    def scan(
        self,
        folder: str,
        on_progress: Optional[Callable[[int, str], None]] = None,
        strategy: str = "duration",
        tolerance: float = 1.0,
    ) -> List[List[VideoFile]]:
        """
        Scan folder for duplicate videos with optimized parallel processing.

        Args:
            folder: Root folder to scan
            on_progress: Callback(scanned_count, current_filename)
            strategy: Detection strategy ('duration', 'resolution', 'combined')
            tolerance: Duration tolerance in seconds for matching

        Returns:
            List of duplicate groups
        """
        folder_path = Path(folder).resolve()
        if not folder_path.exists() or not folder_path.is_dir():
            raise ValueError(f"Invalid folder path: {folder}")

        self._stop_event.clear()

        # Collect all video files
        video_files = self._collect_video_files(folder_path)
        total_files = len(video_files)

        if total_files == 0:
            return []

        # Process videos in parallel
        videos = self._process_videos_parallel(video_files, on_progress, total_files)

        if self._stop_event.is_set():
            return []

        # Group by selected strategy
        if strategy == "duration":
            groups = self._group_by_duration(videos, tolerance)
        elif strategy == "resolution":
            groups = self._group_by_resolution(videos)
        elif strategy == "combined":
            groups = self._group_combined(videos, tolerance)
        else:
            groups = self._group_by_duration(videos, tolerance)

        # Filter and sort
        duplicate_groups = [group for group in groups if len(group) > 1]
        duplicate_groups.sort(key=lambda x: len(x), reverse=True)

        return duplicate_groups

    def scan_with_results(
        self,
        folder: str,
        on_progress: Optional[Callable[[int, str], None]] = None,
        strategy: str = "duration",
        tolerance: float = 1.0,
    ) -> ScanResult:
        """
        Scan with detailed result metadata.

        Args:
            folder: Root folder to scan
            on_progress: Progress callback
            strategy: Detection strategy
            tolerance: Duration tolerance

        Returns:
            ScanResult with full metadata
        """
        import time

        start_time = time.time()

        result = ScanResult()

        try:
            groups = self.scan(folder, on_progress, strategy, tolerance)
            result.groups = groups
            result.duplicate_groups = len(groups)
            result.total_duplicates = sum(len(g) for g in groups)
        except Exception as e:
            result.errors.append(str(e))
            logger.error(f"Scan failed: {e}")

        result.scan_time = time.time() - start_time
        return result

    def _collect_video_files(self, folder: Path) -> List[Path]:
        """
        Collect all video file paths recursively.

        Args:
            folder: Root folder

        Returns:
            List of video file paths
        """
        video_files = []

        try:
            for path in folder.rglob("*"):
                if self._stop_event.is_set():
                    break

                if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
                    # Security check: ensure path is within scan folder
                    if is_safe_path(str(path), str(folder)):
                        video_files.append(path)
                    else:
                        logger.warning(f"Skipping unsafe path: {path}")
        except Exception as e:
            logger.error(f"Error collecting files: {e}")

        return video_files

    def _process_videos_parallel(
        self,
        video_files: List[Path],
        on_progress: Optional[Callable[[int, str], None]],
        total_files: int,
    ) -> List[VideoFile]:
        """
        Process video files in parallel with progress tracking.

        Args:
            video_files: List of video file paths
            on_progress: Progress callback
            total_files: Total number of files

        Returns:
            List of valid VideoFile objects
        """
        processed_count = [0]

        def process_file(path: Path) -> Optional[VideoFile]:
            try:
                video = VideoFile(str(path), lazy=True)
                if video.valid:
                    return video
            except Exception as e:
                logger.error(f"Error processing {path}: {e}")
            return None

        valid_videos = []

        with ThreadPoolExecutor(max_workers=self._max_workers) as executor:
            future_to_path = {
                executor.submit(process_file, path): path for path in video_files
            }

            for future in as_completed(future_to_path):
                if self._stop_event.is_set():
                    executor.shutdown(wait=False)
                    break

                path = future_to_path[future]
                try:
                    video = future.result(timeout=30)
                    if video:
                        valid_videos.append(video)

                    with self._scan_lock:
                        processed_count[0] += 1
                        if on_progress:
                            on_progress(processed_count[0], path.name)

                except Exception as e:
                    logger.error(f"Error processing {path}: {e}")

        return valid_videos

    def _group_by_duration(
        self, videos: List[VideoFile], tolerance: float
    ) -> List[List[VideoFile]]:
        """
        Group videos by duration with tolerance.

        Args:
            videos: List of VideoFile objects
            tolerance: Duration tolerance in seconds

        Returns:
            List of groups
        """
        groups = defaultdict(list)

        for video in videos:
            # Round to tolerance for grouping
            dur_key = round(video.duration / tolerance) * tolerance
            groups[dur_key].append(video)

        return list(groups.values())

    def _group_by_resolution(self, videos: List[VideoFile]) -> List[List[VideoFile]]:
        """Group videos by resolution."""
        groups = defaultdict(list)

        for video in videos:
            res_key = (video.width, video.height)
            groups[res_key].append(video)

        return list(groups.values())

    def _group_combined(
        self, videos: List[VideoFile], tolerance: float
    ) -> List[List[VideoFile]]:
        """
        Group by duration and resolution combined.

        Args:
            videos: List of VideoFile objects
            tolerance: Duration tolerance

        Returns:
            List of groups
        """
        groups = defaultdict(list)

        for video in videos:
            dur_key = round(video.duration / tolerance) * tolerance
            key = (dur_key, video.width, video.height)
            groups[key].append(video)

        return list(groups.values())

    def stop(self):
        """Signal the scanner to stop."""
        self._stop_event.set()

    def is_stopped(self) -> bool:
        """Check if scan has been stopped."""
        return self._stop_event.is_set()
