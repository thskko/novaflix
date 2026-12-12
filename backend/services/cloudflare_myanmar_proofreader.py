import json
import os
import urllib.request
import urllib.error

MODEL = "@cf/aisingapore/gemma-sea-lion-v4-27b-it"


def proofread_myanmar(text):
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise RuntimeError("Cloudflare credentials are not configured")

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{MODEL}"
    )

    payload = {
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an expert Myanmar language proofreader. "
                    "Correct Myanmar spelling, spacing and grammar. "
                    "Preserve the original meaning. "
                    "Never invent words or facts. "
                    "If a word is uncertain, preserve it rather than guessing. "
                    "Return only the corrected Myanmar text."
                )
            },
            {
                "role": "user",
                "content": f"Correct this Myanmar ASR transcript:\n{text}"
            }
        ],
        "temperature": 0,
        "max_tokens": 500
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("success"):
            raise RuntimeError("Cloudflare AI returned unsuccessful response")

        output = result.get("result", {})
        choices = output.get("choices", [])

        if not choices:
            raise RuntimeError("No proofreading response returned")

        corrected = (
            choices[0].get("message", {}).get("content", "")
        ).strip()

        if not corrected:
            raise RuntimeError("Empty proofreading response")

        return {
            "success": True,
            "model": MODEL,
            "original_text": text,
            "corrected_text": corrected
        }

    except urllib.error.HTTPError as error:
        details = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Cloudflare HTTP {error.code}: {details[:500]}"
        ) from error


if __name__ == "__main__":
    sample = (
        "မင်္ဂ လာ ဟာ ဒီ နေ့ ရာ သီ ဥ တု က အ ရမ်း ကို "
        "သာ ယာ ပါ တယ်"
    )

    print(json.dumps(
        proofread_myanmar(sample),
        ensure_ascii=False,
        indent=2
    ))
