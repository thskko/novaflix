import os
import json
import base64
import urllib.request
import urllib.error
from pathlib import Path

MODEL = "@cf/openai/whisper-large-v3-turbo"

def transcribe_audio_turbo(audio_path, language=None):
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise RuntimeError("Cloudflare credentials are not configured")

    audio = Path(audio_path).expanduser().resolve()

    if not audio.is_file():
        raise FileNotFoundError(f"Audio not found: {audio}")

    if audio.stat().st_size == 0:
        raise ValueError("Audio file is empty")

    payload = {
        "audio": base64.b64encode(audio.read_bytes()).decode("ascii"),
        "task": "transcribe"
    }

    if language:
        payload["language"] = language

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{MODEL}"
    )

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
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
        "segments": data.get("segments", [])
    }
