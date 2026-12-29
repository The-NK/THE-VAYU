"""Single-owner pairing with device registry, expiring challenges, and account isolation."""

import asyncio
import os
import secrets
import time
import uuid
from collections import deque
from datetime import UTC, datetime

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field


class PairingChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ttl_seconds: int = Field(default=120, ge=15, le=600)


class RedeemChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=64)
    account_id: str = Field(default="owner", min_length=1, max_length=64)
    device_name: str = Field(default="Paired device", min_length=1, max_length=80)
    platform: str = Field(default="browser", pattern="^(browser|desktop|android)$")


def protect(app, config):
    key = os.getenv("VAYU_PAIRING_KEY", "")
    enabled = key.isascii() and len(key) >= 32
    if config.env == "production" and (not enabled or not config.encryption_key):
        raise RuntimeError("Configure VAYU_PAIRING_KEY and VAYU_ENCRYPTION_KEY")

    # Optional secondary account keys for multi-account isolation tests (format: acct:key,acct2:key2)
    account_keys: dict[str, str] = {}
    if enabled:
        account_keys["owner"] = key
    for item in os.getenv("VAYU_SECONDARY_KEYS", "").split(","):
        if ":" in item:
            acct, sec = item.split(":", 1)
            acct, sec = acct.strip(), sec.strip()
            if acct and sec.isascii() and len(sec) >= 32:
                account_keys[acct] = sec

    # token -> {"expires": float, "account_id": str, "device_id": str}
    sessions: dict[str, dict] = {}
    # device_id -> metadata
    devices: dict[str, dict] = {}
    # code -> challenge metadata
    challenges: dict[str, dict] = {}

    attempts = deque()
    requests = deque()
    lock = asyncio.Lock()
    origins = set(config.cors_origins)
    if "*" in origins:
        raise ValueError("Provide exact client origins")

    def session_info(auth: str | None) -> dict | None:
        if not auth:
            return None
        info = sessions.get(auth)
        if not info:
            return None
        if info["expires"] <= time.monotonic():
            sessions.pop(auth, None)
            return None
        dev = devices.get(info["device_id"])
        if dev and dev.get("revoked"):
            sessions.pop(auth, None)
            return None
        if dev:
            dev["last_seen"] = datetime.now(UTC).isoformat()
        return info

    def _register_device(account_id: str, device_name: str, platform: str) -> dict:
        device_id = f"dev_{uuid.uuid4().hex[:10]}"
        now_iso = datetime.now(UTC).isoformat()
        dev = {
            "device_id": device_id,
            "device_name": device_name[:80],
            "platform": platform,
            "account_id": account_id,
            "paired_at": now_iso,
            "last_seen": now_iso,
            "revoked": False,
        }
        devices[device_id] = dev
        return dev

    def _issue_session(account_id: str, device_id: str) -> dict:
        for token in list(sessions):
            if sessions[token]["expires"] <= time.monotonic():
                del sessions[token]
        if len(sessions) >= 16:
            raise HTTPException(429, "session_limit")
        token = secrets.token_urlsafe(32)
        sessions["Bearer " + token] = {
            "expires": time.monotonic() + 3600,
            "account_id": account_id,
            "device_id": device_id,
        }
        return {"token": token, "expires_in": 3600, "device_id": device_id, "account_id": account_id}

    def _match_key(auth_header: str) -> str | None:
        for acct, secret in account_keys.items():
            if secrets.compare_digest(auth_header.encode(), f"Bearer {secret}".encode()):
                return acct
        return None

    app.state.lock = lock
    app.state.origins = origins
    app.state.valid = lambda auth: session_info(auth) is not None
    app.state.session_info = session_info
    app.state.devices = devices
    app.state.sessions = sessions

    @app.middleware("http")
    async def guard(request: Request, call_next):
        req_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex[:10]}"

        def error(status, code):
            return JSONResponse(
                {"detail": code, "request_id": req_id},
                status_code=status,
                headers={"Cache-Control": "no-store", "X-Request-ID": req_id},
            )

        start = time.monotonic()
        path = request.url.path
        origin = request.headers.get("origin")
        if origin and origin not in origins:
            return error(403, "origin_denied")
        if path in {"/health", "/ready"}:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            return response
        pairing = path == "/pair"
        redeeming = path == "/pairing/redeem"
        auth = request.headers.get("authorization", "")
        if not enabled:
            return error(503, "pairing_unconfigured")
        info = None
        if not pairing and not redeeming:
            info = session_info(auth)
            if not info:
                return error(401, "pairing_required")
        bucket = attempts if (pairing or redeeming) else requests
        while bucket and bucket[0] <= start - 60:
            bucket.popleft()
        if len(bucket) >= (20 if (pairing or redeeming) else 240):
            return error(429, "slow_down")
        bucket.append(start)
        matched_account = None
        if pairing:
            matched_account = _match_key(auth)
            if not matched_account:
                return error(401, "invalid_pairing_key")
            request.state.pair_account = matched_account
        elif info:
            request.state.account_id = info["account_id"]
            request.state.device_id = info["device_id"]
        request.state.request_id = req_id

        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            if request.headers.get("transfer-encoding"):
                return error(413, "fixed_length_required")
            length = request.headers.get("content-length", "0")
            if not length.isdigit() or len(length) > 6 or int(length) > 16384:
                return error(413, "payload_too_large")
        async with lock:
            if not pairing and not redeeming and not session_info(auth):
                return error(401, "session_expired")
            response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Request-ID"] = req_id
        response.headers["Server-Timing"] = f"engine;dur={(time.monotonic() - start) * 1000:.2f}"
        return response

    @app.post("/pair")
    async def pair(request: Request):
        account_id = getattr(request.state, "pair_account", "owner")
        dev = _register_device(account_id, "Primary client", "browser")
        return _issue_session(account_id, dev["device_id"])

    @app.post("/pairing/challenge")
    async def create_challenge(req: PairingChallengeRequest, request: Request):
        account_id = getattr(request.state, "account_id", "owner")
        code = secrets.token_urlsafe(12)
        challenge_id = f"chg_{uuid.uuid4().hex[:10]}"
        exp_mono = time.monotonic() + req.ttl_seconds
        exp_iso = datetime.fromtimestamp(time.time() + req.ttl_seconds, tz=UTC).isoformat()
        challenges[code] = {
            "challenge_id": challenge_id,
            "account_id": account_id,
            "expires_mono": exp_mono,
            "expires_at": exp_iso,
            "used": False,
        }
        return {
            "challenge_id": challenge_id,
            "code": code,
            "account_id": account_id,
            "expires_at": exp_iso,
        }

    @app.post("/pairing/redeem")
    async def redeem_challenge(req: RedeemChallengeRequest):
        record = challenges.get(req.code)
        if not record:
            raise HTTPException(401, "invalid_challenge")
        if record["used"]:
            raise HTTPException(409, "challenge_used")
        if time.monotonic() > record["expires_mono"]:
            raise HTTPException(410, "challenge_expired")
        if record["account_id"] != req.account_id:
            raise HTTPException(403, "wrong_account")
        record["used"] = True
        dev = _register_device(record["account_id"], req.device_name, req.platform)
        return _issue_session(record["account_id"], dev["device_id"])

    @app.get("/devices")
    async def list_devices(request: Request):
        account_id = getattr(request.state, "account_id", "owner")
        return [d for d in devices.values() if d["account_id"] == account_id]

    @app.delete("/devices/{device_id}")
    async def revoke_device(device_id: str, request: Request):
        account_id = getattr(request.state, "account_id", "owner")
        dev = devices.get(device_id)
        if not dev or dev["account_id"] != account_id:
            raise HTTPException(404, "unknown_device")
        dev["revoked"] = True
        for tok in list(sessions):
            if sessions[tok]["device_id"] == device_id:
                del sessions[tok]
        return {"revoked": True, "device_id": device_id}

    @app.delete("/pairing")
    async def revoke(request: Request):
        info = sessions.pop(request.headers["authorization"], None)
        if info and info["device_id"] in devices:
            devices[info["device_id"]]["revoked"] = True
        return {"revoked": True}
