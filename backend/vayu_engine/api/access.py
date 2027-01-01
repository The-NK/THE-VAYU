"""Single-owner pairing with device registry, expiring challenges, and account isolation."""

import asyncio
import os
import secrets
import time
import uuid
from collections import deque
from datetime import UTC, datetime
from urllib.parse import urlencode

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.requests import ClientDisconnect

from vayu_engine.voice.local_speech import MAX_BYTES as MAX_RECORDING_BYTES

SUPPORTED_CLIENTS = frozenset({"0.1.0", "0.2.0", "0.3.0", "0.4.0"})


def compatible_client(headers):
    # Native builds through 925eeb4 did not announce a version.
    versions = headers.getlist("x-vayu-client-version")
    return not versions or (len(versions) == 1 and versions[0].strip() in SUPPORTED_CLIENTS)


class PairingChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ttl_seconds: int = Field(default=120, ge=15, le=600)


class RedeemChallengeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=6, max_length=64)
    account_id: str = Field(default="owner", min_length=1, max_length=64)
    device_name: str = Field(default="Paired device", min_length=1, max_length=80)
    platform: str = Field(default="browser", pattern="^(browser|desktop|android)$")


class OwnerReauthRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pairing_key: str = Field(min_length=1, max_length=256)


REAUTH_TTL_SECONDS = 900
BODY_SECONDS = 10
RECORDING_PATH = "/voice/transcribe"
OWNER_SCOPES = ["*"]
USER_SCOPES = ["assistant:use", "research:use", "artifacts:use", "code:inspect"]


def _role_for_account(account_id: str) -> str:
    return "owner" if account_id == "owner" else "user"


def _scopes_for_role(role: str) -> list[str]:
    return list(OWNER_SCOPES if role == "owner" else USER_SCOPES)


def pairing_link(address: str, port: int, fingerprint: str, account_id: str) -> str:
    """Where the engine is and how to recognise it. The one-time code is never part of it."""
    query = urlencode({"engine": f"{address}:{port}", "ca": fingerprint, "account": account_id})
    return f"vayu://pair?{query}"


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
            if acct and acct != "owner" and sec.isascii() and len(sec) >= 32:
                account_keys[acct] = sec

    # token -> {"expires": float, "account_id": str, "principal_id": str, "role": str, "scopes": list[str], "device_id": str, "reauth_at": float}
    sessions: dict[str, dict] = {}
    # device_id -> metadata
    devices: dict[str, dict] = {}
    # code -> challenge metadata
    challenges: dict[str, dict] = {}
    # sanitized auth failure trail (never stores secrets)
    auth_failures: deque[dict] = deque(maxlen=100)

    # Counted apart so a stranger on the network can't use up this PC's own attempts.
    attempts = {"local": deque(), "network": deque()}
    lock = asyncio.Lock()
    origins = set(config.cors_origins)
    if "*" in origins:
        raise ValueError("Provide exact client origins")

    def _record_auth_failure(event: str, request_id: str = "", principal_id: str = "anonymous") -> None:
        auth_failures.append(
            {
                "event": event,
                "principal_id": principal_id,
                "request_id": request_id,
                "timestamp": datetime.now(UTC).isoformat(),
            }
        )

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

    def _issue_session(account_id: str, device_id: str, *, fresh_reauth: bool = False) -> dict:
        for token in list(sessions):
            if sessions[token]["expires"] <= time.monotonic():
                del sessions[token]
        if len(sessions) >= 16:
            raise HTTPException(429, "session_limit")
        role = _role_for_account(account_id)
        scopes = _scopes_for_role(role)
        principal_id = f"prn_{account_id}"
        token = secrets.token_urlsafe(32)
        now_mono = time.monotonic()
        sessions["Bearer " + token] = {
            "expires": now_mono + 3600,
            "account_id": account_id,
            "principal_id": principal_id,
            "role": role,
            "scopes": scopes,
            "device_id": device_id,
            # Counted per device, so a busy one can't hold up another's Stop or the PC's polling.
            "requests": deque(),
            "reauth_at": now_mono if (role == "owner" and fresh_reauth) else 0.0,
        }
        return {
            "token": token,
            "expires_in": 3600,
            "device_id": device_id,
            "account_id": account_id,
            "principal_id": principal_id,
            "role": role,
            "scopes": scopes,
        }

    def _match_key(auth_header: str) -> str | None:
        for acct, secret in account_keys.items():
            if secrets.compare_digest(auth_header.encode(), f"Bearer {secret}".encode()):
                return acct
        return None

    def _reauth_remaining(info: dict) -> int:
        if info.get("role") != "owner":
            return 0
        issued = info.get("reauth_at", 0.0)
        if issued <= 0:
            return 0
        rem = (issued + REAUTH_TTL_SECONDS) - time.monotonic()
        return int(rem) if rem > 0 else 0

    def require_owner(request: Request, *, require_fresh_reauth: bool = False) -> dict:
        auth = request.headers.get("authorization", "")
        info = session_info(auth)
        req_id = getattr(request.state, "request_id", "")
        if not info:
            raise HTTPException(401, "pairing_required")
        if info.get("role") != "owner":
            _record_auth_failure("owner_access_denied", req_id, info.get("principal_id", "unknown"))
            raise HTTPException(403, "owner_required")
        if require_fresh_reauth and _reauth_remaining(info) <= 0:
            _record_auth_failure("reauth_required", req_id, info.get("principal_id", "prn_owner"))
            raise HTTPException(403, "reauth_required")
        return info

    def expire_reauth(auth: str) -> None:
        info = sessions.get(auth)
        if info:
            info["reauth_at"] = 0.0

    app.state.lan = None
    app.state.lock = lock
    app.state.origins = origins
    app.state.valid = lambda auth: session_info(auth) is not None
    app.state.session_info = session_info
    app.state.require_owner = require_owner
    app.state.expire_reauth = expire_reauth
    app.state.auth_failures = auth_failures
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
        if path in {"/health", "/ready", "/version"}:
            response = await call_next(request)
            response.headers["X-Request-ID"] = req_id
            return response
        if not compatible_client(request.headers):
            return error(426, "upgrade_client")
        if path == "/auth/register":
            _record_auth_failure("public_owner_bootstrap_attempt", req_id, "anonymous")
            return error(403, "public_owner_bootstrap_forbidden")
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
        local = request.client is None or request.client.host in {"127.0.0.1", "::1", "testclient"}
        bucket = info["requests"] if info else attempts["local" if local else "network"]
        while bucket and bucket[0] <= start - 60:
            bucket.popleft()
        if len(bucket) >= (20 if (pairing or redeeming) else 240):
            return error(429, "slow_down")
        bucket.append(start)
        matched_account = None
        if pairing:
            matched_account = _match_key(auth)
            if not matched_account:
                _record_auth_failure("invalid_pairing_key", req_id, "anonymous")
                return error(401, "invalid_pairing_key")
            request.state.pair_account = matched_account
        elif info:
            request.state.account_id = info["account_id"]
            request.state.principal_id = info["principal_id"]
            request.state.role = info["role"]
            request.state.scopes = info["scopes"]
            request.state.device_id = info["device_id"]
        request.state.request_id = req_id

        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            if request.headers.get("transfer-encoding"):
                return error(413, "fixed_length_required")
            max_len = 65536 if path.startswith("/owner/") else 16384
            if path == "/providers/route":
                max_len = 90000
            if path == RECORDING_PATH:
                max_len = MAX_RECORDING_BYTES
            length = request.headers.get("content-length", "0")
            if not length.isdigit() or len(length) > 6 or int(length) > max_len:
                return error(413, "payload_too_large")
            # Read the body before taking the lock, or a client that never sends it stops everyone.
            try:
                async with asyncio.timeout(BODY_SECONDS):
                    await request.body()
            except TimeoutError:
                return error(408, "body_timeout")
            except ClientDisconnect:
                return error(400, "client_disconnected")
        critical_control = (
            request.method in {"GET", "HEAD"}
            or path in {"/owner/pause", "/owner/resume"}
            or (request.method == "DELETE" and path == "/pairing")
            or path.endswith(("/cancel", "/pause"))
        )

        async def admit():
            if not app.state.checkpoint_ok and path != "/pairing" and not (
                request.method == "DELETE" and path.startswith("/devices/")
            ):
                return error(503, "checkpoint_recovery_required")
            if not pairing and not redeeming and not session_info(auth):
                return error(401, "session_expired")
            return None

        # Slow provider work holds the request lock. Stop, pause, sign-out and reads must not wait.
        if path != RECORDING_PATH and critical_control:
            denied = await admit()
            if denied is not None:
                return denied
            response = await call_next(request)
        else:
            async with lock:
                denied = await admit()
                if denied is not None:
                    return denied
                # Recognition takes seconds and changes no shared state, so it must not hold up Stop.
                if path != RECORDING_PATH:
                    response = await call_next(request)
            if path == RECORDING_PATH:
                response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Request-ID"] = req_id
        response.headers["Server-Timing"] = f"engine;dur={(time.monotonic() - start) * 1000:.2f}"
        return response

    @app.post("/auth/register")
    async def block_public_register():
        raise HTTPException(403, "public_owner_bootstrap_forbidden")

    @app.post("/pair")
    async def pair(request: Request):
        account_id = getattr(request.state, "pair_account", "owner")
        dev = _register_device(account_id, "Primary client", "browser")
        return _issue_session(account_id, dev["device_id"], fresh_reauth=(account_id == "owner"))

    @app.get("/session/me")
    async def session_me(request: Request):
        info = session_info(request.headers.get("authorization"))
        if not info:
            raise HTTPException(401, "pairing_required")
        rem = _reauth_remaining(info)
        return {
            "principal_id": info["principal_id"],
            "account_id": info["account_id"],
            "role": info["role"],
            "scopes": info["scopes"],
            "device_id": info["device_id"],
            "reauth_fresh": rem > 0,
            "reauth_expires_in": rem,
        }

    @app.post("/owner/reauth")
    async def owner_reauth(req: OwnerReauthRequest, request: Request):
        info = require_owner(request, require_fresh_reauth=False)
        req_id = getattr(request.state, "request_id", "")
        if not secrets.compare_digest(req.pairing_key.encode(), key.encode()):
            _record_auth_failure("owner_reauth_failed", req_id, info["principal_id"])
            raise HTTPException(403, "invalid_reauth_credential")
        info["reauth_at"] = time.monotonic()
        return {
            "reauth_fresh": True,
            "reauth_expires_in": REAUTH_TTL_SECONDS,
            "principal_id": info["principal_id"],
            "role": info["role"],
        }

    @app.post("/pairing/challenge")
    async def create_challenge(req: PairingChallengeRequest, request: Request):
        account_id = getattr(request.state, "account_id", "owner")
        now = time.monotonic()
        for old in list(challenges):
            if challenges[old]["expires_mono"] <= now:
                del challenges[old]
        code = secrets.token_urlsafe(12)
        challenge_id = f"chg_{uuid.uuid4().hex[:10]}"
        exp_mono = time.monotonic() + req.ttl_seconds
        exp_iso = datetime.fromtimestamp(time.time() + req.ttl_seconds, tz=UTC).isoformat()
        challenges[code] = {
            "issuer_device": request.state.device_id,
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

    @app.get("/pairing/link")
    async def link(request: Request):
        """How a phone reaches this engine. It holds no secret; the one-time code stays separate."""
        lan = app.state.lan
        if not lan:
            return {"address": None, "link": None}
        return {
            "address": f"{lan['address']}:{lan['port']}",
            "link": pairing_link(
                lan["address"], lan["port"], lan["fingerprint"], request.state.account_id
            ),
        }

    @app.post("/pairing/redeem")
    async def redeem_challenge(req: RedeemChallengeRequest):
        record = challenges.get(req.code)
        if not record:
            raise HTTPException(401, "invalid_challenge")
        if record["used"]:
            raise HTTPException(409, "challenge_used")
        if time.monotonic() >= record["expires_mono"]:
            raise HTTPException(410, "challenge_expired")
        if record["account_id"] != req.account_id:
            raise HTTPException(403, "wrong_account")
        if not any(
            session["device_id"] == record["issuer_device"] and session["expires"] > time.monotonic()
            for session in sessions.values()
        ):
            raise HTTPException(401, "issuer_inactive")
        record["used"] = True
        dev = _register_device(record["account_id"], req.device_name, req.platform)
        return _issue_session(record["account_id"], dev["device_id"], fresh_reauth=False)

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
        app.state.device_removed(device_id)
        return {"revoked": True, "device_id": device_id}

    @app.delete("/pairing")
    async def revoke(request: Request):
        info = sessions.pop(request.headers["authorization"], None)
        if info and info["device_id"] in devices:
            devices[info["device_id"]]["revoked"] = True
            app.state.device_removed(info["device_id"])
        return {"revoked": True}
