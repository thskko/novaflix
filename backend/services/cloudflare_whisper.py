import json
import os
import urllib.error
import urllib.request
from pathlib import Path


MODEL = "@cf/openai/whisper"


def transcribe_audio(audio_path):
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare credentials are not configured"
        )

    audio = Path(audio_path).expanduser().resolve()

    if not audio.is_file():
        raise FileNotFoundError(f"Audio not found: {audio}")

    if audio.stat().st_size == 0:
        raise ValueError("Audio file is empty")

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{MODEL}"
    )

    request = urllib.request.Request(
        url,
        data=audio.read_bytes(),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/octet-stream"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            result = json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Cloudflare API error {error.code}: {detail[:1000]}"
        )

    except urllib.error.URLError as error:
        raise RuntimeError(f"Network error: {error.reason}")

    if not result.get("success"):
        raise RuntimeError(
            f"Cloudflare inference failed: {result.get('errors')}"
        )

    data = result.get("result") or {}

    return {
        "success": True,
        "model": MODEL,
        "text": data.get("text", ""),
        "word_count": data.get("word_count"),
        "vtt": data.get("vtt"),
        "words": data.get("words", [])
    }


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python cloudflare_whisper.py <audio.wav>")
        raise SystemExit(1)

    try:
        output = transcribe_audio(sys.argv[1])
        print(json.dumps(output, indent=2, ensure_ascii=False))

    except Exception as error:
        print(json.dumps({
            "success": False,
            "error": str(error)
        }, indent=2, ensure_ascii=False))
        raise SystemExit(1)
