import json
import os
import sys
import time
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from backend.services.myanmar_text_correction import normalize_myanmar_text

API_URL = os.getenv(
    "NOVAFLIX_API_URL",
    "https://novaflix-api.onrender.com"
).rstrip("/") + "/api/transcribe-myanmar"

MAX_RETRIES = 3


def build_body(path):
    boundary = "----NOVAFLIX" + uuid.uuid4().hex
    data = Path(path).read_bytes()
    filename = Path(path).name

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: audio/wav\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()

    return boundary, body


def transcribe_chunk(path):
    boundary, body = build_body(path)

    request = Request(
        API_URL,
        data=body,
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}"
        },
        method="POST"
    )

    last_error = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with urlopen(request, timeout=360) as response:
                result = json.loads(response.read().decode("utf-8"))

            if not result.get("success"):
                raise RuntimeError(str(result))

            transcription = result.get("transcription", {})
            raw_text = transcription.get("text", "").strip()

            if not raw_text:
                raise RuntimeError("ASR returned empty transcription")

            correction = normalize_myanmar_text(raw_text)

            return {
                "success": True,
                "model": transcription.get("model"),
                "raw_text": raw_text,
                "text": correction["corrected_text"],
                "correction": {
                    "changed": correction["changed"],
                    "correction_count": correction["correction_count"],
                    "corrections_applied": correction["corrections_applied"],
                    "suggestions_for_review": correction["suggestions_for_review"],
                    "review_required": correction["review_required"],
                    "engine": correction["engine"],
                    "rule_sections_loaded": correction["rule_sections_loaded"],
                    "note": correction["note"]
                },
                "status": transcription.get("status", "")
            }

        except (HTTPError, URLError, TimeoutError, OSError, RuntimeError) as error:
            last_error = error
            print(
                f"Attempt {attempt}/{MAX_RETRIES} failed: {error}",
                flush=True
            )

            if attempt < MAX_RETRIES:
                time.sleep(attempt * 5)

    raise RuntimeError(f"Transcription failed: {last_error}")


def main(manifest_path):
    manifest_file = Path(manifest_path).resolve()
    manifest = json.loads(
        manifest_file.read_text(encoding="utf-8")
    )

    results = []
    output_path = manifest_file.parent / "transcript.json"

    for chunk in manifest["chunks"]:
        index = chunk["index"] + 1
        total = manifest["total_chunks"]

        print(
            f"Transcribing Myanmar audio chunk {index}/{total}",
            flush=True
        )

        result = transcribe_chunk(chunk["file"])

        results.append({
            "index": chunk["index"],
            "start_seconds": chunk["start_seconds"],
            "duration_seconds": chunk.get("duration_seconds"),
            "raw_text": result["raw_text"],
            "text": result["text"],
            "correction": result["correction"],
            "model": result["model"],
            "status": result["status"],
            "timestamps_available": False
        })

        print("ASR:", result["raw_text"], flush=True)
        print("CORRECTED:", result["text"], flush=True)

        output = {
            "success": True,
            "language": "my",
            "model": "freococo/myanmar_asr",
            "total_chunks": len(results),
            "completed": len(results),
            "timestamps_available": False,
            "results": results
        }

        output_path.write_text(
            json.dumps(output, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )

    print("Saved:", output_path, flush=True)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python transcribe_chunks.py <manifest.json>")
        sys.exit(1)

    try:
        main(sys.argv[1])
    except Exception as error:
        print("ERROR:", error, file=sys.stderr)
        sys.exit(1)
