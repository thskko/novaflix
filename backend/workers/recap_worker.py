import json
import traceback
from datetime import datetime, timezone
from pathlib import Path

from backend.database import get_connection
from backend.services.video_analyzer import analyze_video
from backend.services.scene_detector import detect_scenes
from backend.services.audio_extractor import extract_audio
from backend.services.thumbnail_generator import generate_thumbnails
from backend.workers.audio_chunker import split_audio
from backend.workers.transcribe_chunks import main as transcribe_chunks



def now():
    return datetime.now(timezone.utc).isoformat()


def update_job(job_id, status, progress, step, error=None):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE recap_jobs
            SET status = ?, progress = ?, current_step = ?,
                error = ?, updated_at = ?
            WHERE id = ?
            """,
            (status, progress, step, error, now(), job_id)
        )


def process_recap_job(job_id):
    with get_connection() as conn:
        job = conn.execute(
            "SELECT * FROM recap_jobs WHERE id = ?",
            (job_id,)
        ).fetchone()

    if not job:
        raise ValueError("Recap job not found")

    video_path = Path(job["input_path"]).resolve()
    work_dir = video_path.parent / "recap_jobs" / job_id
    work_dir.mkdir(parents=True, exist_ok=True)

    try:
        update_job(job_id, "processing", 5, "video_analysis")
        analysis = analyze_video(video_path)

        if analysis["duration_seconds"] > 7200:
            raise ValueError("Maximum video duration is 2 hours")

        if analysis["duration_seconds"] <= 0:
            raise ValueError("Invalid video duration")

        (work_dir / "video_analysis.json").write_text(
            json.dumps(analysis, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        update_job(job_id, "processing", 20, "scene_detection")
        scenes = detect_scenes(video_path)

        (work_dir / "scenes.json").write_text(
            json.dumps(scenes, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        update_job(job_id, "processing", 40, "thumbnail_generation")
        thumbnails = generate_thumbnails(
            video_path,
            scenes,
            work_dir / "thumbnails"
        )

        update_job(job_id, "processing", 55, "audio_extraction")
        audio = extract_audio(
            video_path,
            work_dir / "audio.wav"
        )

        result = {
            "success": True,
            "job_id": job_id,
            "analysis": analysis,
            "scenes": scenes,
            "thumbnails": thumbnails,
            "audio": audio,
            "work_dir": str(work_dir)
        }

        result_path = work_dir / "analysis_result.json"
        result_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        update_job(job_id, "processing", 60, "audio_chunking")
        manifest = split_audio(
            work_dir / "audio.wav",
            work_dir / "audio_chunks"
        )

        update_job(job_id, "processing", 65, "myanmar_transcription")
        transcribe_chunks(
            work_dir / "audio_chunks" / "manifest.json"
        )

        transcript_path = work_dir / "audio_chunks" / "transcript.json"

        result["transcript"] = str(transcript_path)
        result["total_audio_chunks"] = manifest["total_chunks"]

        result_path.write_text(
            json.dumps(result, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

        update_job(job_id, "processing", 75, "transcription_completed")

        return result

    except Exception as error:
        update_job(
            job_id,
            "failed",
            0,
            "failed",
            f"{error}\n{traceback.format_exc()}"
        )
        raise
