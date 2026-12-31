"""Owner-requested NVIDIA model discovery. A listing grants no inference capability."""

import json
import re
from http.client import HTTPException, HTTPSConnection

from .vault import OwnerCredentialVault

MAX_RESPONSE = 1024 * 1024


def inventory(vault: OwnerCredentialVault) -> dict:
    secret = vault.get_enabled_secret("nvidia")
    if not secret:
        return {"status": "unconfigured", "models": []}
    # No configurable destination, redirects, retries, credential cycling or inference.
    conn = HTTPSConnection("integrate.api.nvidia.com", timeout=8)
    try:
        conn.request("GET", "/v1/models", headers={"Authorization": f"Bearer {secret}"})
        response = conn.getresponse()
        if response.status != 200:
            status = {
                401: "invalid_credentials",
                403: "entitlement_denied",
                404: "unsupported_model",
                408: "timeout",
                429: "rate_limited",
                502: "service_unavailable",
                503: "service_unavailable",
                504: "service_unavailable",
            }.get(response.status, f"http_{response.status}")
            return {"status": status, "models": [], "inference": "not_run", "available": False}
        body = response.read(MAX_RESPONSE + 1)
        if len(body) > MAX_RESPONSE:
            raise ValueError
        payload = json.loads(body)
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise TypeError
        ids = set()
        for item in payload["data"]:
            name = item.get("id") if isinstance(item, dict) else None
            if (
                not isinstance(name, str)
                or secret in name
                or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_./:-]{0,199}", name)
            ):
                raise ValueError
            ids.add(name)
        return {
            "status": "listed",
            "models": [
                {
                    "model_id": name,
                    "provider": "nvidia",
                    "verified_capabilities": [],
                    "available": False,
                }
                for name in sorted(ids)
            ],
        }
    except (OSError, HTTPException, TypeError, ValueError, RecursionError):
        return {"status": "discovery_failed", "models": []}
    finally:
        conn.close()
