import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from starlette.concurrency import run_in_threadpool

from backend.services.cloudflare_whisper_turbo import transcribe_audio_turbo

router = APIRouter(prefix="/api", tags=["Turbo Transcription"])

MAX_AUDIO_SIZE = 25 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    ".wav", ".mp3", ".m4a", ".mp4",
    ".mpeg", ".mpga", ".webm", ".ogg", ".flac"
}

@router.post("/transcribe-turbo")
async def transcribe_turbo(
    file: UploadFile = File(...),
    language: str = Form(default=None)
):
    filename = file.filename or "audio.wav"
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Unsupported audio format")

    temp_path = None

    try:
        content = await file.read(MAX_AUDIO_SIZE + 1)

        if not content:
            raise HTTPException(400, "Audio file is empty")

        if len(content) > MAX_AUDIO_SIZE:
            raise HTTPException(413, "Audio exceeds 25 MB test limit")

        with tempfile.NamedTemporaryFile(
            suffix=extension, delete=False
        ) as temp:
            temp.write(content)
            temp_path = temp.name

        result = await run_in_threadpool(
            transcribe_audio_turbo,
            temp_path,
            language
        )

        return {
            "success": True,
            "filename": filename,
            "transcription": result
        }

    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Turbo transcription failed. Check server logs."
        )
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
        await file.close()
