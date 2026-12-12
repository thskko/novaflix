import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, HTTPException
from backend.database import get_connection
from backend.workers.recap_worker import process_recap_job

router = APIRouter(prefix="/api/recap", tags=["Movie Recap"])


def now():
    return datetime.now(timezone.utc).isoformat()


@router.post("/jobs")
async def create_recap_job(data: dict, background_tasks: BackgroundTasks):
    upload_id = data.get("upload_id")
    project_id = data.get("project_id")

    if not upload_id:
        raise HTTPException(400, "upload_id is required")

    with get_connection() as conn:
        upload = conn.execute(
            "SELECT * FROM upload_sessions WHERE id = ? AND status = 'completed'",
            (upload_id,)
        ).fetchone()

        if not upload:
            raise HTTPException(404, "Completed upload not found")

        if project_id:
            project = conn.execute(
                "SELECT id FROM projects WHERE id = ?", (project_id,)
            ).fetchone()
            if not project:
                raise HTTPException(404, "Project not found")

        job_id = str(uuid.uuid4())
        timestamp = now()

        conn.execute("""
            INSERT INTO recap_jobs
            (id, upload_id, project_id, status, progress, current_step,
             input_path, created_at, updated_at)
            VALUES (?, ?, ?, 'queued', 0, 'queued', ?, ?, ?)
        """, (
            job_id, upload_id, project_id,
            upload["file_path"], timestamp, timestamp
        ))

    background_tasks.add_task(process_recap_job, job_id)

    return {
        "success": True,
        "job_id": job_id,
        "status": "queued",
        "progress": 0
    }


@router.get("/jobs")
async def list_recap_jobs():
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM recap_jobs ORDER BY created_at DESC"
        ).fetchall()

    return {"total": len(rows), "jobs": [dict(row) for row in rows]}


@router.get("/jobs/{job_id}")
async def get_recap_job(job_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM recap_jobs WHERE id = ?", (job_id,)
        ).fetchone()

    if not row:
        raise HTTPException(404, "Recap job not found")

    return dict(row)
