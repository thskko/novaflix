import json
import subprocess
import sys
from pathlib import Path


def extract_audio(video_path, output_path):
    video = Path(video_path).expanduser().resolve()
    output = Path(output_path).expanduser().resolve()

    if not video.is_file():
        raise FileNotFoundError(f"Video not found: {video}")

    output.parent.mkdir(parents=True, exist_ok=True)

    command = [
        "ffmpeg", "-y",
        "-hide_banner", "-loglevel", "error",
        "-i", str(video),
        "-map", "0:a:0",
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(output)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=3600
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())

    return {
        "success": True,
        "source": video.name,
        "audio_file": str(output),
        "size_bytes": output.stat().st_size,
        "sample_rate": 16000,
        "channels": 1,
        "format": "wav"
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python audio_extractor.py <video> <output.wav>")
        sys.exit(1)

    try:
        print(json.dumps(
            extract_audio(sys.argv[1], sys.argv[2]),
            indent=2,
            ensure_ascii=False
        ))
    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }, indent=2, ensure_ascii=False))
        sys.exit(1)
