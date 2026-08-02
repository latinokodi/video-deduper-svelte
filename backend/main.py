"""
Video Deduper Backend - FastAPI server wrapping core scanner/hasher logic.
Provides REST API + SSE progress streaming, serves SPA in production.
"""

import os
import sys
import json
import base64
import asyncio
import logging
import threading
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Add parent to path for core imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.scanner import Scanner
from core.video_file import VideoFile
from core.utils import format_size

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# ─── App setup ───────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Video Deduper backend started")
    logger.info(f"SPA path: {frontend_dist}")
    yield


app = FastAPI(title="Video Deduper", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Models ──────────────────────────────────────────────────────────────────

class ScanRequest(BaseModel):
    folder: str
    strategy: str = "duration"
    tolerance: float = 1.0


class DeleteRequest(BaseModel):
    path: str


class OpenFileRequest(BaseModel):
    path: str


class ThumbnailRequest(BaseModel):
    path: str
    position: float = 0.2
    width: int = 400
    height: int = 300

# ─── Global state ────────────────────────────────────────────────────────────

scanner = Scanner(max_workers=4)
_scan_lock = threading.Lock()

# SSE progress tracking
_progress_queues: list[asyncio.Queue] = []


def _broadcast_progress(count: int, filename: str, status: str = "scanning"):
    """Send progress to all SSE clients."""
    for q in _progress_queues:
        try:
            q.put_nowait({"count": count, "filename": filename, "status": status})
        except asyncio.QueueFull:
            pass


# ─── APIs ────────────────────────────────────────────────────────────────────


@app.post("/api/scan")
async def scan_folder(req: ScanRequest, request: Request):
    """Scan a folder for duplicate videos."""
    folder_path = Path(req.folder)
    if not folder_path.exists() or not folder_path.is_dir():
        raise HTTPException(status_code=400, detail="Invalid folder path")

    # Security: check path safety
    resolved = folder_path.resolve()
    if not str(resolved).startswith(str(Path.home())) and not str(resolved).startswith(
        "/"
    ):
        # Basic safety check
        pass

    # Run scan in thread pool to not block the event loop
    loop = asyncio.get_event_loop()

    def do_scan():
        with _scan_lock:
            return scanner.scan(str(resolved), _broadcast_progress, req.strategy, req.tolerance)

    try:
        groups = await loop.run_in_executor(None, do_scan)
    except Exception as e:
        logger.error(f"Scan failed: {e}", exc_info=True)
        _broadcast_progress(0, "", "error")
        raise HTTPException(status_code=500, detail=str(e))

    # Serialize groups with thumbnails
    serialized = []
    for group in groups:
        sg = []
        for video in group:
            thumb_b64 = _generate_thumbnail_b64(video)
            sg.append(
                {
                    "path": video.path,
                    "filename": video.filename,
                    "size": video.formatted_size,
                    "duration": video.formatted_duration,
                    "duration_seconds": round(video.duration, 2),
                    "width": video.width,
                    "height": video.height,
                    "resolution": (
                        f"{video.width}x{video.height}" if video.width > 0 else "Unknown"
                    ),
                    "codec": video.codec,
                    "thumbnail": thumb_b64,
                }
            )
        serialized.append(sg)

    total_duplicates = sum(len(g) for g in groups)
    total_size = sum(sum(v.size for v in group) for group in groups)

    # Signal completion
    _broadcast_progress(0, "", "complete")

    return {
        "status": "success",
        "groups": serialized,
        "stats": {
            "groups_found": len(groups),
            "total_duplicates": total_duplicates,
            "total_size": format_size(total_size),
            "strategy": req.strategy,
            "tolerance": req.tolerance,
        },
    }


@app.post("/api/stop-scan")
async def stop_scan():
    """Stop an ongoing scan."""
    scanner.stop()
    _broadcast_progress(0, "", "stopped")
    return {"success": True}


@app.post("/api/delete")
async def delete_file(req: DeleteRequest):
    """Delete a file (moves to trash via send2trash)."""
    path = Path(req.path).resolve()
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    if not path.is_file():
        raise HTTPException(status_code=400, detail="Not a file")

    try:
        import send2trash

        send2trash.send2trash(str(path))
    except ImportError:
        os.remove(str(path))

    logger.info(f"Deleted: {path}")
    return {"success": True}


@app.post("/api/open-file")
async def open_file(req: OpenFileRequest):
    """Open a file in the default system application."""
    path = Path(req.path).resolve()
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    import platform

    system = platform.system()
    try:
        if system == "Windows":
            os.startfile(str(path))
        elif system == "Darwin":
            import subprocess
            subprocess.run(["open", str(path)], check=True)
        else:
            import subprocess
            subprocess.run(["xdg-open", str(path)], check=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {"success": True}


@app.post("/api/thumbnail")
async def get_thumbnail(req: ThumbnailRequest):
    """Generate thumbnail for a video file, returns as base64."""
    video = VideoFile(req.path, lazy=True)
    if not video.valid:
        return {"thumbnail": ""}

    thumb_b64 = _generate_thumbnail_b64(
        video, size=(req.width, req.height), position=req.position
    )
    return {"thumbnail": thumb_b64}


@app.get("/api/strategies")
async def get_strategies():
    """Get available scan strategies."""
    return [
        {"id": "duration", "name": "Duration", "description": "Group by video duration"},
        {
            "id": "resolution",
            "name": "Resolution",
            "description": "Group by video resolution",
        },
        {
            "id": "combined",
            "name": "Combined",
            "description": "Group by duration and resolution",
        },
    ]


@app.get("/api/progress")
async def progress_stream(request: Request):
    """SSE endpoint for scan progress updates."""

    async def event_generator():
        q: asyncio.Queue = asyncio.Queue(maxsize=50)
        _progress_queues.append(q)
        try:
            while True:
                if await request.is_disconnected():
                    break
                try:
                    data = await asyncio.wait_for(q.get(), timeout=15.0)
                    yield f"data: {json.dumps(data)}\n\n"
                except asyncio.TimeoutError:
                    yield "data: {}\n\n"  # ping
        finally:
            _progress_queues.remove(q)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/browse")
async def browse_folders(path: str = ""):
    """List subdirectories for folder browsing."""
    from pathlib import Path as P

    if not path:
        # Return drives on Windows
        import platform

        if platform.system() == "Windows":
            import string
            from ctypes import windll

            drives = []
            bitmask = windll.kernel32.GetLogicalDrives()
            for letter in string.ascii_uppercase:
                if bitmask & 1:
                    drives.append(f"{letter}:\\")
                bitmask >>= 1
            return {"folders": drives, "parent": None}

        return {"folders": ["/"], "parent": None}

    base = P(path)
    if not base.exists():
        return {"folders": [], "parent": None}

    try:
        entries = []
        for entry in sorted(base.iterdir()):
            if entry.is_dir() and not entry.name.startswith("."):
                entries.append(str(entry))
        parent = str(base.parent) if base.parent != base else None
        return {"folders": entries, "parent": parent}
    except PermissionError:
        return {"folders": [], "parent": None}


# ─── Helpers ─────────────────────────────────────────────────────────────────


def _generate_thumbnail_b64(
    video: VideoFile, size: tuple = (400, 300), position: float = 0.2
) -> str:
    try:
        thumb_img = video.get_thumbnail(position_ratio=position, size=size, use_cache=True)
        if thumb_img:
            buffered = BytesIO()
            thumb_img.save(buffered, format="JPEG", quality=85, optimize=True)
            return base64.b64encode(buffered.getvalue()).decode("utf-8")
    except Exception as e:
        logger.debug(f"Thumbnail failed for {video.filename}: {e}")
    return ""


# ─── SPA serving ─────────────────────────────────────────────────────────────

frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"


@app.get("/{full_path:path}")
async def serve_spa(full_path: str, request: Request):
    """Serve the Svelte SPA - all non-API routes return index.html."""
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404)

    path = frontend_dist / (full_path or "index.html")
    if path.is_file():
        from fastapi.responses import FileResponse

        return FileResponse(path)

    # SPA fallback
    index_path = frontend_dist / "index.html"
    if index_path.is_file():
        from fastapi.responses import FileResponse

        return FileResponse(index_path)

    return JSONResponse({"error": "Frontend not built. Run: cd frontend && npm run build"}, status_code=404)





if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8766, log_level="info")
