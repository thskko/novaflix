import json
import subprocess
import sys
from pathlib import Path

CHUNK_SECONDS = 300

def split_audio(audio_path, output_dir):
    source = Path(audio_path).resolve()
    output = Path(output_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)

    pattern = str(output / "chunk_%03d.wav")

    command = [
        "ffmpeg", "-y",
        "-i", str(source),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        "-f", "segment",
        "-segment_time", str(CHUNK_SECONDS),
        "-reset_timestamps", "1",
        pattern
    ]

    subprocess.run(
        command,
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )

    chunks = sorted(output.glob("chunk_*.wav"))

    result = []

    for index, chunk in enumerate(chunks):
        result.append({
            "index": index,
            "file": str(chunk),
            "start_seconds": index * CHUNK_SECONDS,
            "duration_seconds": min(
                CHUNK_SECONDS,
                max(0, round(
                    float(subprocess.run(
                        [
                            "ffprobe", "-v", "error",
                            "-show_entries", "format=duration",
                            "-of", "default=noprint_wrappers=1:nokey=1",
                            str(chunk)
                        ],
                        capture_output=True,
                        text=True,
                        check=True
                    ).stdout.strip() or 0),
                    3
                ))
            ),
            "size_bytes": chunk.stat().st_size
        })

    manifest = {
        "source": str(source),
        "chunk_duration": CHUNK_SECONDS,
        "total_chunks": len(result),
        "chunks": result
    }

    manifest_path = output / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    return manifest


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(
            "Usage: python audio_chunker.py "
            "<audio_file> <output_directory>"
        )
        sys.exit(1)

    result = split_audio(sys.argv[1], sys.argv[2])
    print(json.dumps(result, indent=2))
