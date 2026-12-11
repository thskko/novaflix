import json
import os
import sys
import time
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

API_URL = "https://novaflix-api.onrender.com/api/transcribe"

def transcribe_chunk(chunk):
    request = Request(
        API_URL,
        data=build_body(chunk),
        headers={
            "Content-Type": "multipart/form-data; boundary=" + BOUNDARY
        },
        method="POST"
    )

    with urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))

def build_body(path):
    global BOUNDARY
    BOUNDARY = "----NOVAFLIXOMEGA"

    data = Path(path).read_bytes()
    filename = Path(path).name

    return (
        f"--{BOUNDARY}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: audio/wav\r\n\r\n"
    ).encode() + data + f"\r\n--{BOUNDARY}--\r\n".encode()

def main(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text())
    results = []

    for chunk in manifest["chunks"]:
        print(f"Transcribing chunk {chunk['index'] + 1}/{manifest['total_chunks']}")

        try:
            result = transcribe_chunk(chunk["file"])

            if not result.get("success"):
                raise RuntimeError(str(result))

            results.append({
                "index": chunk["index"],
                "start_seconds": chunk["start_seconds"],
                "text": result["transcription"]["text"],
                "vtt": result["transcription"].get("vtt", ""),
                "words": result["transcription"].get("words", []),
                "model": result["transcription"].get("model")
            })

            print("SUCCESS:", result["transcription"]["text"])

        except Exception as error:
            print("FAILED:", error)
            sys.exit(1)

    output = {
        "total_chunks": len(results),
        "results": results
    }

    output_path = Path(manifest_path).parent / "transcript.json"
    output_path.write_text(json.dumps(output, ensure_ascii=False, indent=2))

    print("Saved:", output_path)

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python transcribe_chunks.py <manifest.json>")
        sys.exit(1)

    main(sys.argv[1])
