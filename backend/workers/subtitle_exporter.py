import json
import sys
from pathlib import Path

def main(source):
    data = json.loads(
        Path(source).read_text(encoding="utf-8")
    )

    results = data.get("results", [])

    text = "\n".join(
        item.get("text", "").strip()
        for item in results
        if item.get("text", "").strip()
    )

    folder = Path(source).parent

    txt_path = folder / "transcript.txt"
    txt_path.write_text(text, encoding="utf-8")

    srt_path = folder / "movie_subtitles.srt"

    valid_cues = []

    for item in results:
        print(
            "Chunk", item.get("index"),
            "text:", repr(item.get("text")),
            "VTT:", repr(item.get("vtt"))
        )

    if not valid_cues:
        print("\nTranscript exported successfully.")
        print("Text:", txt_path)
        print("Subtitle:", "Pending accurate timestamps")
        return

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python subtitle_exporter.py transcript.json")
        sys.exit(1)

    main(sys.argv[1])
