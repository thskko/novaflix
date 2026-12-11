import json
import sys
from pathlib import Path


def format_timestamp(seconds):
    milliseconds = round(seconds * 1000)

    hours = milliseconds // 3600000
    milliseconds %= 3600000

    minutes = milliseconds // 60000
    milliseconds %= 60000

    secs = milliseconds // 1000
    milliseconds %= 1000

    return (
        f"{hours:02}:{minutes:02}:{secs:02},"
        f"{milliseconds:03}"
    )


def transcribe_audio(
    audio_path,
    model_size="small",
    language=None,
    output_dir="storage/analysis"
):
    audio = Path(audio_path).expanduser().resolve()
    output = Path(output_dir).expanduser().resolve()

    if not audio.is_file():
        raise FileNotFoundError(f"Audio not found: {audio}")

    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise RuntimeError(
            "faster-whisper is not installed. "
            "Run this engine on a supported Linux worker."
        ) from error

    if model_size not in {"tiny", "base", "small", "medium", "large-v3"}:
        raise ValueError("Unsupported Whisper model size")

    output.mkdir(parents=True, exist_ok=True)

    model = WhisperModel(
        model_size,
        device="cpu",
        compute_type="int8"
    )

    segments, info = model.transcribe(
        str(audio),
        language=language,
        task="transcribe",
        beam_size=5,
        vad_filter=True
    )

    results = []
    srt_lines = []

    for index, segment in enumerate(segments, start=1):
        text = segment.text.strip()

        item = {
            "id": index,
            "start": round(segment.start, 3),
            "end": round(segment.end, 3),
            "text": text
        }

        results.append(item)

        srt_lines.extend([
            str(index),
            f"{format_timestamp(segment.start)} --> "
            f"{format_timestamp(segment.end)}",
            text,
            ""
        ])

    data = {
        "success": True,
        "audio_file": audio.name,
        "language": info.language,
        "language_probability": round(
            info.language_probability, 4
        ),
        "model": model_size,
        "total_segments": len(results),
        "segments": results
    }

    json_path = output / "transcription.json"
    srt_path = output / "transcription.srt"

    json_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    srt_path.write_text(
        "\n".join(srt_lines),
        encoding="utf-8"
    )

    return {
        "success": True,
        "language": info.language,
        "total_segments": len(results),
        "json_file": str(json_path),
        "srt_file": str(srt_path)
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(
            "Usage: python transcription.py "
            "<audio.wav> [language] [model]"
        )
        sys.exit(1)

    try:
        result = transcribe_audio(
            sys.argv[1],
            model_size=sys.argv[3] if len(sys.argv) > 3 else "small",
            language=sys.argv[2] if len(sys.argv) > 2 else None
        )

        print(json.dumps(result, indent=2, ensure_ascii=False))

    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }, indent=2, ensure_ascii=False))
        sys.exit(1)
