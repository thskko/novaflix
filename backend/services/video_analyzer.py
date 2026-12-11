import json
import subprocess
import sys
from pathlib import Path
from fractions import Fraction


def analyze_video(video_path):
    path = Path(video_path).expanduser().resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Video not found: {path}")

    command = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=filename,format_name,duration,size,bit_rate:"
        "stream=index,codec_type,codec_name,width,height,"
        "r_frame_rate,avg_frame_rate,sample_rate,channels",
        "-of", "json",
        str(path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=120
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "FFprobe failed")

    data = json.loads(result.stdout)

    streams = data.get("streams", [])
    video_streams = [
        s for s in streams if s.get("codec_type") == "video"
    ]
    audio_streams = [
        s for s in streams if s.get("codec_type") == "audio"
    ]

    if not video_streams:
        raise ValueError("No video stream found")

    video = video_streams[0]
    fmt = data.get("format", {})

    def parse_fps(value):
        try:
            return round(float(Fraction(value)), 3)
        except (ValueError, ZeroDivisionError, TypeError):
            return None

    duration = float(fmt.get("duration", 0))
    width = video.get("width")
    height = video.get("height")

    analysis = {
        "success": True,
        "filename": path.name,
        "file_size_bytes": path.stat().st_size,
        "duration_seconds": round(duration, 3),
        "duration_minutes": round(duration / 60, 2),
        "resolution": {
            "width": width,
            "height": height
        },
        "aspect_ratio": (
            round(width / height, 3)
            if width and height else None
        ),
        "fps": parse_fps(
            video.get("avg_frame_rate")
            or video.get("r_frame_rate")
        ),
        "video_codec": video.get("codec_name"),
        "audio_tracks": len(audio_streams),
        "audio": [
            {
                "codec": a.get("codec_name"),
                "sample_rate": a.get("sample_rate"),
                "channels": a.get("channels")
            }
            for a in audio_streams
        ],
        "container": fmt.get("format_name"),
        "bitrate": fmt.get("bit_rate")
    }

    return analysis


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python video_analyzer.py <video_file>")
        sys.exit(1)

    try:
        result = analyze_video(sys.argv[1])
        print(json.dumps(result, indent=2, ensure_ascii=False))
    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }, indent=2, ensure_ascii=False))
        sys.exit(1)
