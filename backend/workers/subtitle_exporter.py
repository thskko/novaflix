import json
import sys
from pathlib import Path


def export_transcript(source):
    source_path = Path(source).resolve()
    data = json.loads(source_path.read_text(encoding="utf-8"))

    results = sorted(
        data.get("results", []),
        key=lambda item: item.get("index", 0)
    )

    folder = source_path.parent

    transcript = "\n\n".join(
        item.get("text", "").strip()
        for item in results
        if item.get("text", "").strip()
    )

    txt_path = folder / "transcript.txt"
    txt_path.write_text(transcript, encoding="utf-8")

    timestamped = all(
        item.get("segments")
        for item in results
    ) if results else False

    if timestamped:
        raise NotImplementedError(
            "Timestamp conversion needs a defined segment format."
        )

    report = {
        "success": True,
        "language": data.get("language", "my"),
        "total_chunks": len(results),
        "transcript_file": str(txt_path),
        "subtitle_file": None,
        "subtitle_status": "pending_accurate_timestamps",
        "timestamps_available": False
    }

    report_path = folder / "export_report.json"
    report_path.write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    return report


def main():
    if len(sys.argv) != 2:
        print("Usage: python subtitle_exporter.py transcript.json")
        sys.exit(1)

    try:
        result = export_transcript(sys.argv[1])
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
