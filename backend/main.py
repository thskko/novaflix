import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend.database import get_connection, init_database
from backend.uploads import router as upload_router
from backend.transcription_api import router as transcription_router
from backend.diagnostic_api import router as diagnostic_router
from backend.turbo_api import router as turbo_router
from backend.myanmar_asr_api import router as myanmar_asr_router
from backend.recap_api import router as recap_router

APP_NAME = "NOVAFLIX OMEGA"
VERSION = "1.1.0"

init_database()

app = FastAPI(
    title=APP_NAME,
    description="Mobile-first AI Movie Recap Platform",
    version=VERSION
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def home():
    return {
        "app": APP_NAME,
        "version": VERSION,
        "status": "online"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

@app.get("/api/features")
async def features():
    return {
        "mobile_upload": True,
        "project_management": True,
        "persistent_database": False,
        "resumable_upload": True,
        "speech_to_text": True,
        "recap_generation": False,
        "voice_generation": False,
        "subtitle_generation": False,
        "video_rendering": False,
        "auto_cleanup": False
    }

@app.post("/api/projects")
async def create_project(data: dict):
    project_id = str(uuid.uuid4())

    project = {
        "id": project_id,
        "title": str(data.get("title", "Untitled Recap")),
        "language": str(data.get("language", "my")),
        "status": "created",
        "progress": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }

    with get_connection() as conn:
        conn.execute("""
            INSERT INTO projects
            (id, title, language, status, progress, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            project["id"],
            project["title"],
            project["language"],
            project["status"],
            project["progress"],
            project["created_at"]
        ))

    return {"success": True, "project": project}

@app.get("/api/projects")
async def list_projects():
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM projects ORDER BY created_at DESC
        """).fetchall()

    return {
        "total": len(rows),
        "projects": [dict(row) for row in rows]
    }

@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM projects WHERE id = ?",
            (project_id,)
        ).fetchone()

    if row is None:
        raise HTTPException(404, "Project not found")

    return dict(row)

@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: str):
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM projects WHERE id = ?",
            (project_id,)
        )

    if cursor.rowcount == 0:
        raise HTTPException(404, "Project not found")

    return {"success": True, "message": "Project deleted"}

app.include_router(upload_router)

app.include_router(transcription_router)
app.include_router(diagnostic_router)
app.include_router(turbo_router)
app.include_router(myanmar_asr_router)

app.include_router(recap_router)
