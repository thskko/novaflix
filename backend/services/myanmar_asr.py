import json
import os
import time
import uuid
import urllib.request
import urllib.error

SPACE_URL = "https://freococo-myanmar-asr-demo.hf.space"
API_URL = f"{SPACE_URL}/gradio_api"


class MyanmarASRError(Exception):
    pass


def transcribe_myanmar(audio_path, expected_ref="", timeout=300):
    if not os.path.isfile(audio_path):
        raise FileNotFoundError(audio_path)

    boundary = "----NovaFlix" + uuid.uuid4().hex
    filename = os.path.basename(audio_path)

    with open(audio_path, "rb") as f:
        audio_data = f.read()

    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="files"; filename="{filename}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + audio_data + f"\r\n--{boundary}--\r\n".encode()

    upload_req = urllib.request.Request(
        f"{API_URL}/upload",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(upload_req, timeout=timeout) as response:
            uploaded = json.loads(response.read().decode("utf-8"))

        if not uploaded or not uploaded[0]:
            raise MyanmarASRError("Audio upload failed")

        audio_server_path = uploaded[0]

        payload = json.dumps({
            "data": [
                {
                    "path": audio_server_path,
                    "meta": {"_type": "gradio.FileData"},
                },
                expected_ref,
            ]
        }).encode("utf-8")

        predict_req = urllib.request.Request(
            f"{API_URL}/call/transcribe",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(predict_req, timeout=timeout) as response:
            event = json.loads(response.read().decode("utf-8"))

        event_id = event.get("event_id")
        if not event_id:
            raise MyanmarASRError(f"No event_id returned: {event}")

        result_req = urllib.request.Request(
            f"{API_URL}/call/transcribe/{event_id}",
            headers={"Accept": "text/event-stream"},
        )

        started = time.time()

        with urllib.request.urlopen(result_req, timeout=timeout) as response:
            for raw_line in response:
                if time.time() - started > timeout:
                    raise TimeoutError("Myanmar ASR timed out")

                line = raw_line.decode("utf-8").strip()

                if not line.startswith("data:"):
                    continue

                result = json.loads(line[5:].strip())

                if isinstance(result, list) and len(result) >= 3:
                    return {
                        "success": True,
                        "model": "freococo/myanmar_asr",
                        "text": result[0],
                        "status": result[1],
                        "reference_check": result[2],
                    }

        raise MyanmarASRError("No transcription result received")

    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise MyanmarASRError(
            f"Hugging Face HTTP {exc.code}: {details}"
        ) from exc
    except urllib.error.URLError as exc:
        raise MyanmarASRError(f"Connection failed: {exc}") from exc
