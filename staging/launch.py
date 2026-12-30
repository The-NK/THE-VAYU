"""Start the unmodified FastAPI engine under TLS, or probe it via loopback."""

import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import sys
import tempfile
from pathlib import Path

BASE = Path("/run/stage")
DATA = Path("/var/lib/vayu")


def check(host):
    context = ssl.create_default_context(cafile=str(BASE / "trust.pem"))
    for route in ("health", "ready"):
        with (
            socket.create_connection(("127.0.0.1", 8443), timeout=3) as sock,
            context.wrap_socket(sock, server_hostname=host) as tls,
        ):
            tls.sendall(
                f"GET /{route} HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
            )
            response = http.client.HTTPResponse(tls)
            response.begin()
            body = json.loads(response.read(4096))
            if response.status != 200 or (
                body.get("status") != "ok"
                if route == "health"
                else body.get("status") != "ready"
                or body.get("checkpoint_ok") is not True
            ):
                raise RuntimeError(f"Unhealthy {route}")
    with tempfile.TemporaryFile(dir=DATA) as probe:
        probe.write(b"probe")
        probe.flush()
        os.fsync(probe.fileno())


def start():
    import uvicorn
    from cryptography.fernet import Fernet

    ip = ipaddress.IPv4Address(os.environ["STAGE_IP"])
    if not any(
        ip in ipaddress.ip_network(net)
        for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")
    ):
        raise ValueError("Private VPN address required")
    if not os.path.ismount(DATA) or not (DATA / ".vayu-staging").is_file():
        raise RuntimeError("Expected initialized staging volume")
    os.umask(0o077)
    pairing, key, device = (
        (BASE / name).read_text("ascii").strip()
        for name in ("owner", "fernet", "device")
    )
    if (
        Fernet(key.encode()).decrypt((DATA / ".vayu-staging").read_bytes())
        != b"vayu-staging-v1"
    ):
        raise RuntimeError("Wrong staging volume")
    if (
        not all(re.fullmatch("[0-9a-f]{64}", v) for v in (pairing, device))
        or pairing == device
    ):
        raise ValueError("Use independent random 32-byte hex pairing keys")
    os.environ.update(
        VAYU_PAIRING_KEY=pairing,
        VAYU_ENCRYPTION_KEY=key,
        VAYU_SECONDARY_KEYS="tester:" + device,
    )
    uvicorn.run(
        "vayu_engine.api.app:app",
        host="0.0.0.0",
        port=8443,
        workers=1,
        ssl_certfile=str(BASE / "fullchain.pem"),
        ssl_keyfile=str(BASE / "key.pem"),
        access_log=False,
        proxy_headers=False,
    )


def initialize():
    from cryptography.fernet import Fernet

    if not os.path.ismount(DATA) or any(DATA.iterdir()):
        raise RuntimeError("Initialization requires an empty staging mount")
    os.umask(0o077)
    cipher = Fernet((BASE / "fernet").read_bytes().strip())
    with (DATA / ".vayu-staging").open("xb") as marker:
        marker.write(cipher.encrypt(b"vayu-staging-v1"))
        marker.flush()
        os.fsync(marker.fileno())


if __name__ == "__main__":
    if sys.argv[1:] == ["check"]:
        check(os.environ["STAGE_HOST"])
    elif sys.argv[1:] == ["initialize"]:
        initialize()
    elif not sys.argv[1:]:
        start()
    else:
        raise SystemExit(2)
