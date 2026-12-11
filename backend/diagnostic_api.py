import os
import hmac
import json
import urllib.request
import urllib.parse
import urllib.error

from fastapi import APIRouter, Header, HTTPException, Query

router = APIRouter()

@router.get("/api/diagnostics/cloudflare-models")
async def cloudflare_models(
    search: str = Query(default="whisper", max_length=100),
    diagnostic_key: str = Header(default="", alias="X-Diagnostic-Key")
):
    expected_key = os.getenv("NOVAFLIX_DIAGNOSTIC_KEY", "")
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "")

    if not expected_key or not hmac.compare_digest(
        diagnostic_key, expected_key
    ):
        raise HTTPException(status_code=401, detail="Unauthorized")

    if not account_id or not api_token:
        raise HTTPException(
            status_code=503,
            detail="Cloudflare environment configuration missing"
        )

    params = urllib.parse.urlencode({
        "search": search,
        "per_page": 20,
        "hide_experimental": "true"
    })

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/models/search?{params}"
    )

    request = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {api_token}",
            "Accept": "application/json"
        },
        method="GET"
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            data = json.loads(response.read().decode("utf-8"))

        if not data.get("success"):
            raise HTTPException(
                status_code=502,
                detail="Cloudflare API returned an unsuccessful response"
            )

        models = []
        for item in data.get("result", []):
            if isinstance(item, dict):
                models.append({
                    "id": item.get("name") or item.get("id"),
                    "description": item.get("description"),
                    "task": item.get("task"),
                    "source": item.get("source")
                })

        return {
            "success": True,
            "search": search,
            "total": len(models),
            "models": models
        }

    except HTTPException:
        raise
    except urllib.error.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Cloudflare HTTP error: {exc.code}"
        )
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Cloudflare model search failed"
        )
