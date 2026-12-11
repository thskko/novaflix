import json
import subprocess
import sys
from pathlib import Path


def generate_thumbnails(video_path, scenes_json, output_dir):
    video = Path(video_path).expanduser().resolve()
    output = Path(output_dir).expanduser().resolve()

    if not video.is_file():
        raise FileNotFoundError(f"Video not found: {video}")

    if not isinstance(scenes_json, dict):
        raise ValueError("scenes_json must be a scene detection result")

    scenes = scenes_json.get("scenes", [])
    if not scenes:
        raise ValueError("No scenes supplied")

    output.mkdir(parents=True, exist_ok=True)
    thumbnails = []

    for scene in scenes:
        start = float(scene["start"])
        end = float(scene["end"])
        timestamp = start + max(0, end - start) / 2

        filename = f"scene_{int(scene['scene']):04d}.jpg"
        image_path = output / filename

        command = [
            "ffmpeg", "-y",
            "-hide_banner", "-loglevel", "error",
            "-ss", str(timestamp),
            "-i", str(video),
            "-frames:v", "1",
            "-vf", "scale=640:-2",
            "-q:v", "3",
            str(image_path)
        ]

        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=120
        )

        if result.returncode != 0 or not image_path.is_file():
            raise RuntimeError(
                f"Thumbnail failed for scene {scene['scene']}: "
                f"{result.stderr.strip()}"
            )

        thumbnails.append({
            "scene": scene["scene"],
            "timestamp": round(timestamp, 3),
            "filename": filename,
            "path": str(image_path),
            "size_bytes": image_path.stat().st_size
        })

    return {
        "success": True,
        "total_thumbnails": len(thumbnails),
        "output_dir": str(output),
        "thumbnails": thumbnails
    }


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(
            "Usage: python thumbnail_generator.py "
            "<video_file> <scenes_json>"
        )
        sys.exit(1)

    try:
        with open(sys.argv[2], "r", encoding="utf-8") as file:
            scenes_data = json.load(file)

        result = generate_thumbnails(
            sys.argv[1],
            scenes_data,
            "storage/analysis/thumbnails"
        )

        print(json.dumps(result, indent=2, ensure_ascii=False))

    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }, indent=2, ensure_ascii=False))
        sys.exit(1)
