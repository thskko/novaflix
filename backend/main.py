import os
import uuid
import json
import shutil
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.concurrency import run_in_threadpool

APP_NAME = "NOVAFLIX"
VERSION = "2.1.0"
# Render free instances have ephemeral storage. Uploaded files are temporary.
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/tmp/novaflix_uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "350"))
MAX_UPLOAD_BYTES = MAX_UPLOAD_MB * 1024 * 1024
CHUNK_SIZE = 1024 * 1024

app = FastAPI(title="NOVAFLIX API", version=VERSION)

origins_env = os.getenv("CORS_ORIGINS", "*")
origins = [x.strip() for x in origins_env.split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory metadata is intentionally simple for this first integration step.
# It resets when a free Render instance restarts or spins down.
PROJECTS = {}

@app.get("/", include_in_schema=False)
@app.head("/", include_in_schema=False)
async def home():
    return {"app": APP_NAME, "status": "running", "version": VERSION}

@app.get("/health")
async def health():
    return {"ok": True, "app": APP_NAME, "version": VERSION}

@app.get("/api/features")
async def features():
    return {
        "upload": True,
        "project_library": True,
        "recap_generation": False,
        "speech_to_text": False,
        "voiceover": False,
        "subtitle_rendering": False,
        "video_rendering": False,
        "note": "Upload and project registration are enabled. AI processing stages are not connected yet."
    }

@app.get("/api/projects")
async def list_projects():
    return {"projects": sorted(PROJECTS.values(), key=lambda p: p["created_at"], reverse=True)}

@app.post("/api/upload")
async def upload_video(
    file: UploadFile = File(...),
    language: str = Form("English"),
    voice: str = Form("Female"),
    duration: str = Form("10 minutes"),
    subtitles: str = Form("Burned-in")
):
    filename = Path(file.filename or "video").name
    suffix = Path(filename).suffix.lower()
    allowed = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v"}
    if suffix not in allowed:
        raise HTTPException(status_code=400, detail="Unsupported video format. Use MP4, MOV, MKV, WEBM, AVI or M4V.")

    project_id = uuid.uuid4().hex
    destination = UPLOAD_DIR / f"{project_id}{suffix}"
    total = 0

    try:
        with destination.open("wb") as out:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_UPLOAD_BYTES:
                    out.close()
                    destination.unlink(missing_ok=True)
                    raise HTTPException(
                        status_code=413,
                        detail=f"File is larger than the current {MAX_UPLOAD_MB} MB upload limit."
                    )
                out.write(chunk)
    except HTTPException:
        raise
    except Exception:
        destination.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Upload failed. Please try again.")
    finally:
        await file.close()

    project = {
        "id": project_id,
        "name": filename,
        "size_bytes": total,
        "size_mb": round(total / 1024 / 1024, 1),
        "language": language,
        "voice": voice,
        "duration": duration,
        "subtitles": subtitles,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "Uploaded  awaiting AI processing",
        "processing": False
    }
    PROJECTS[project_id] = project
    return {"ok": True, "project": project}

@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    project = PROJECTS.get(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found. Free-instance data may have reset.")
    return {"project": project}

@app.delete("/api/projects/{project_id}")
async def delete_project(project_id: str):
    project = PROJECTS.pop(project_id, None)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    for path in UPLOAD_DIR.glob(f"{project_id}.*"):
        path.unlink(missing_ok=True)
    return {"ok": True, "deleted": project_id}
