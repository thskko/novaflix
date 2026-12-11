import json
import re
import subprocess
import sys
from pathlib import Path


def detect_scenes(video_path, threshold=0.35):
    path = Path(video_path).expanduser().resolve()

    if not path.is_file():
        raise FileNotFoundError(f"Video not found: {path}")

    if not 0.05 <= threshold <= 0.95:
        raise ValueError("Threshold must be between 0.05 and 0.95")

    duration_cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path)
    ]

    duration_result = subprocess.run(
        duration_cmd,
        capture_output=True,
        text=True,
        timeout=120
    )

    if duration_result.returncode != 0:
        raise RuntimeError(duration_result.stderr.strip())

    duration = float(duration_result.stdout.strip())

    command = [
        "ffmpeg",
        "-hide_banner",
        "-i", str(path),
        "-vf", f"select='gt(scene,{threshold})',showinfo",
        "-an",
        "-f", "null",
        "-"
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        timeout=3600
    )

    timestamps = [0.0]

    for match in re.finditer(
        r"pts_time:([0-9]+(?:\.[0-9]+)?)",
        result.stderr
    ):
        timestamp = float(match.group(1))

        if 0 < timestamp < duration:
            if timestamp - timestamps[-1] >= 0.5:
                timestamps.append(timestamp)

    timestamps.sort()

    scenes = []

    for index, start in enumerate(timestamps):
        end = (
            timestamps[index + 1]
            if index + 1 < len(timestamps)
            else duration
        )

        scenes.append({
            "scene": index + 1,
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(end - start, 3)
        })

    return {
        "success": True,
        "filename": path.name,
        "video_duration": round(duration, 3),
        "threshold": threshold,
        "total_scenes": len(scenes),
        "scenes": scenes
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scene_detector.py <video_file> [threshold]")
        sys.exit(1)

    try:
        threshold = float(sys.argv[2]) if len(sys.argv) > 2 else 0.35

        output = detect_scenes(sys.argv[1], threshold)

        print(json.dumps(output, indent=2, ensure_ascii=False))

    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }, indent=2, ensure_ascii=False))
        sys.exit(1)
