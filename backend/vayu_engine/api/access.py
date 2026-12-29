"""Single-owner pairing. One process per private deployment."""

import asyncio
import os
import secrets
import time
from collections import deque

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse


def protect(app, config):
    key = os.getenv("VAYU_PAIRING_KEY", "")
    enabled = key.isascii() and len(key) >= 32
    if config.env == "production" and (not enabled or not config.encryption_key):
        raise RuntimeError("Configure VAYU_PAIRING_KEY and VAYU_ENCRYPTION_KEY")
    sessions = {}
    attempts = deque()
    requests = deque()
    lock = asyncio.Lock()
    origins = set(config.cors_origins)
    if "*" in origins:
        raise ValueError("Provide exact client origins")

    app.state.lock = lock
    app.state.valid = lambda auth: sessions.get(auth, 0) > time.monotonic()

    @app.middleware("http")
    async def guard(request: Request, call_next):
        def error(status, code):
            return JSONResponse(
                {"detail": code}, status_code=status, headers={"Cache-Control": "no-store"}
            )

        start = time.monotonic()
        path = request.url.path
        origin = request.headers.get("origin")
        if origin and origin not in origins:
            return error(403, "origin_denied")
        if path == "/health":
            return await call_next(request)
        pairing = path == "/pair"
        auth = request.headers.get("authorization", "")
        if not enabled:
            return error(503, "pairing_unconfigured")
        if not pairing and sessions.get(auth, 0) <= start:
            return error(401, "pairing_required")
        bucket = attempts if pairing else requests
        while bucket and bucket[0] <= start - 60:
            bucket.popleft()
        if len(bucket) >= (20 if pairing else 240):
            return error(429, "slow_down")
        bucket.append(start)
        if pairing and not secrets.compare_digest(auth.encode(), f"Bearer {key}".encode()):
            return error(401, "invalid_pairing_key")
        if request.method in {"POST", "PATCH", "PUT", "DELETE"}:
            if request.headers.get("transfer-encoding"):
                return error(413, "fixed_length_required")
            length = request.headers.get("content-length", "0")
            if not length.isdigit() or len(length) > 6 or int(length) > 16384:
                return error(413, "payload_too_large")
        async with lock:
            if not pairing and sessions.get(auth, 0) <= time.monotonic():
                return error(401, "session_expired")
            response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["Server-Timing"] = f"engine;dur={(time.monotonic() - start) * 1000:.2f}"
        return response

    @app.post("/pair")
    async def pair():
        for token in list(sessions):
            if sessions[token] <= time.monotonic():
                del sessions[token]
        if len(sessions) >= 16:
            raise HTTPException(429, "session_limit")
        token = secrets.token_urlsafe(32)
        sessions["Bearer " + token] = time.monotonic() + 3600
        return {"token": token, "expires_in": 3600}

    @app.delete("/pairing")
    async def revoke(request: Request):
        sessions.pop(request.headers["authorization"], None)
        return {"revoked": True}
