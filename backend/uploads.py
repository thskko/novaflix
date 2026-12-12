import os
import re
import uuid
import shutil

from pathlib import Path
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException, Request
from backend.database import get_connection
from backend.workers.recap_worker import process_recap_job

router = APIRouter(prefix="/api/uploads", tags=["Video Upload"])

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
CHUNK_DIR = UPLOAD_DIR / "chunks"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHUNK_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 10 * 1024 * 1024 * 1024
MAX_CHUNK_SIZE = 8 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".mp4", ".mkv", ".mov", ".webm", ".avi", ".m4v"
}


def clean_filename(name):
    name = Path(name).name
    name = re.sub(r"[^a-zA-Z0-9._-]", "_", name)
    return name[:150] or "video.mp4"


def validate_upload_id(upload_id):
    try:
        return str(uuid.UUID(upload_id))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(400, "Invalid upload ID")


def get_session(upload_id):
    upload_id = validate_upload_id(upload_id)

    with get_connection() as conn:
        session = conn.execute(
            "SELECT * FROM upload_sessions WHERE id = ?",
            (upload_id,)
        ).fetchone()

    if not session:
        raise HTTPException(404, "Upload session not found")

    return session


def expected_chunk_size(session, index):
    start = index * MAX_CHUNK_SIZE
    remaining = session["total_size"] - start
    return min(MAX_CHUNK_SIZE, remaining)


@router.post("/init")
async def init_upload(data: dict):
    filename = clean_filename(str(data.get("filename", "")))
    total_size = data.get("total_size")
    total_chunks = data.get("total_chunks")

    if Path(filename).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Unsupported video format")

    if type(total_size) is not int or not 0 < total_size <= MAX_FILE_SIZE:
        raise HTTPException(400, "Invalid file size")

    expected_total = (
        total_size + MAX_CHUNK_SIZE - 1
    ) // MAX_CHUNK_SIZE

    if type(total_chunks) is not int or total_chunks != expected_total:
        raise HTTPException(400, "Invalid chunk count")

    upload_id = str(uuid.uuid4())
    folder = CHUNK_DIR / upload_id
    folder.mkdir(parents=True, exist_ok=False)

    now = datetime.now(timezone.utc).isoformat()

    try:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO upload_sessions
                (id, filename, total_chunks, total_size, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (upload_id, filename, total_chunks, total_size, now)
            )
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise

    return {
        "success": True,
        "upload_id": upload_id,
        "chunk_size_limit": MAX_CHUNK_SIZE,
        "total_chunks": total_chunks
    }


@router.put("/{upload_id}/chunks/{chunk_index}")
async def upload_chunk(
    upload_id: str,
    chunk_index: int,
    request: Request
):
    upload_id = validate_upload_id(upload_id)
    session = get_session(upload_id)

    if session["status"] != "uploading":
        raise HTTPException(409, "Upload is not active")

    if not 0 <= chunk_index < session["total_chunks"]:
        raise HTTPException(400, "Invalid chunk index")

    folder = CHUNK_DIR / upload_id
    chunk_path = folder / f"{chunk_index}.part"
    temp_path = folder / f"{chunk_index}.tmp"

    expected_size = expected_chunk_size(session, chunk_index)

    if chunk_path.exists():
        if chunk_path.stat().st_size == expected_size:
            return {
                "success": True,
                "already_received": True,
                "chunk_index": chunk_index
            }

        raise HTTPException(409, "Existing chunk has invalid size")

    size = 0

    try:
        with open(temp_path, "xb") as output:
            async for block in request.stream():
                size += len(block)

                if size > expected_size:
                    raise HTTPException(413, "Chunk too large")

                output.write(block)

        if size != expected_size:
            raise HTTPException(400, "Invalid chunk size")

        os.replace(temp_path, chunk_path)

    except Exception:
        temp_path.unlink(missing_ok=True)
        raise

    received_indices = sorted(
        int(path.stem)
        for path in folder.glob("*.part")
        if path.stem.isdigit()
    )

    with get_connection() as conn:
        conn.execute(
            """
            UPDATE upload_sessions
            SET received_chunks = ?
            WHERE id = ? AND status = 'uploading'
            """,
            (len(received_indices), upload_id)
        )

    return {
        "success": True,
        "chunk_index": chunk_index,
        "received_chunks": len(received_indices),
        "total_chunks": session["total_chunks"],
        "progress": round(
            len(received_indices) / session["total_chunks"] * 100,
            2
        )
    }


@router.get("/{upload_id}")
async def upload_status(upload_id: str):
    session = get_session(upload_id)
    data = dict(session)

    folder = CHUNK_DIR / upload_id

    data["received_indices"] = sorted(
        int(path.stem)
        for path in folder.glob("*.part")
        if path.stem.isdigit()
    )

    return data


@router.post("/{upload_id}/complete")
async def complete_upload(upload_id: str, background_tasks: BackgroundTasks):
    upload_id = validate_upload_id(upload_id)
    session = get_session(upload_id)

    if session["status"] == "completed":
        return {
            "success": True,
            "status": "completed",
            "filename": session["filename"],
            "file_path": session["file_path"]
        }

    if session["status"] != "uploading":
        raise HTTPException(409, "Upload cannot be completed")

    folder = CHUNK_DIR / upload_id

    missing = [
        i for i in range(session["total_chunks"])
        if not (folder / f"{i}.part").is_file()
    ]

    if missing:
        raise HTTPException(
            409,
            {"message": "Missing chunks", "missing": missing[:50]}
        )

    output_path = UPLOAD_DIR / f"{upload_id}_{session['filename']}"
    total_written = 0

    try:
        with open(output_path, "xb") as output:
            for i in range(session["total_chunks"]):
                chunk_path = folder / f"{i}.part"
                expected = expected_chunk_size(session, i)

                if chunk_path.stat().st_size != expected:
                    raise HTTPException(400, "Invalid chunk size")

                with open(chunk_path, "rb") as chunk:
                    shutil.copyfileobj(chunk, output)

                total_written += expected

        if total_written != session["total_size"]:
            raise HTTPException(400, "Final file size mismatch")

        with get_connection() as conn:
            conn.execute(
                """
                UPDATE upload_sessions
                SET status = 'completed', file_path = ?
                WHERE id = ? AND status = 'uploading'
                """,
                (str(output_path), upload_id)
            )

    except Exception:
        output_path.unlink(missing_ok=True)
        raise

    finally:
        shutil.rmtree(folder, ignore_errors=True)

    job_id = str(uuid.uuid4())
    timestamp = datetime.now(timezone.utc).isoformat()

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM recap_jobs WHERE upload_id = ? ORDER BY created_at DESC LIMIT 1",
            (upload_id,)
        ).fetchone()

        if existing:
            job_id = existing["id"]
        else:
            conn.execute("""
                INSERT INTO recap_jobs
                (id, upload_id, status, progress, current_step,
                 input_path, created_at, updated_at)
                VALUES (?, ?, 'queued', 0, 'queued', ?, ?, ?)
            """, (job_id, upload_id, str(output_path), timestamp, timestamp))

    background_tasks.add_task(process_recap_job, job_id)

    return {
        "success": True,
        "status": "completed",
        "filename": session["filename"],
        "size": total_written,
        "file_path": str(output_path),
        "recap_job_id": job_id,
        "recap_status": "queued"
    }
