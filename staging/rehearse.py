"""Offline only. Pipe into a disposable, network-disabled Docker container."""

import datetime as dt
import hashlib
import http.client
import io
import json
import os
import secrets
import shutil
import ssl
import subprocess
import sys
import tarfile
import time
from pathlib import Path

from cryptography import x509
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

base = Path("/run/stage")
data = Path("/var/lib/vayu")
assert os.getuid() == 10001 and os.path.ismount(data)
assert not list(data.iterdir()) and not list(base.iterdir())
assert set(os.listdir("/sys/class/net")) == {"lo"}
os.umask(0o077)
os.environ.update(
    STAGE_HOST="localhost",
    STAGE_IP="10.0.0.8",
    VAYU_CORS_ORIGINS="http://tauri.localhost,https://tauri.localhost",
    VAYU_ALLOWED_HOSTS="",
)
key = ec.generate_private_key(ec.SECP256R1())
name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
now = dt.datetime.now(dt.UTC)
cert = (
    x509.CertificateBuilder()
    .subject_name(name)
    .issuer_name(name)
    .public_key(key.public_key())
    .serial_number(x509.random_serial_number())
    .not_valid_before(now - dt.timedelta(minutes=1))
    .not_valid_after(now + dt.timedelta(hours=1))
    .add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), False)
    .sign(key, hashes.SHA256())
)
for filename in ("trust.pem", "fullchain.pem"):
    (base / filename).write_bytes(cert.public_bytes(serialization.Encoding.PEM))
(base / "key.pem").write_bytes(
    key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
)
owner, device = secrets.token_hex(32), secrets.token_hex(32)
(base / "owner").write_text(owner)
(base / "device").write_text(device)
(base / "fernet").write_bytes(Fernet.generate_key())

ctx = ssl.create_default_context(cafile=str(base / "trust.pem"))
cmd = [sys.executable, "/tmp/launch.py"]


def request(path, expected=200, token="", body=None, method="GET", extra=None):
    client = http.client.HTTPSConnection("localhost", 8443, context=ctx, timeout=5)
    headers = {"Content-Type": "application/json", **(extra or {})}
    if token:
        headers["Authorization"] = "Bearer " + token
    client.request(method, path, json.dumps(body) if body else None, headers)
    res = client.getresponse()
    raw = res.read()
    client.close()
    assert res.status == expected, (path, res.status)
    if method == "OPTIONS":
        assert res.getheader("access-control-allow-origin") == headers.get("Origin")
        return
    return json.loads(raw)


def checksums(root):
    return {
        p.relative_to(root): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*")
        if p.is_file()
    }


subprocess.run(cmd + ["initialize"], check=True)
backup = Path("/tmp/backup.enc")
cipher = Fernet(Fernet.generate_key())
saved = {}
secret = secrets.token_hex(32)
for phase in ("baseline", "restart", "restore"):
    if phase == "restore":
        failed = Path("/tmp/failed")
        failed.mkdir()
        for file in data.iterdir():
            shutil.move(file, failed / file.name)
        blob = backup.read_bytes()
        for label, reader, source in [
            ("wrong backup key", Fernet(Fernet.generate_key()), blob),
            ("damaged archive", cipher, blob[:30] + bytes([blob[30] ^ 1]) + blob[31:]),
        ]:
            try:
                reader.decrypt(source)
            except InvalidToken:
                assert not list(data.iterdir())
                print(label, "rejected before extraction", flush=True)
            else:
                raise AssertionError(label)
        with tarfile.open(fileobj=io.BytesIO(cipher.decrypt(blob))) as archive:
            archive.extractall(data, filter="data")
        assert checksums(data) == saved
        print(
            "Matched restored files",
            len(saved),
            "manifest sha256",
            hashlib.sha256(repr(sorted(saved.items())).encode()).hexdigest(),
            flush=True,
        )
        original = (base / "fernet").read_bytes()
        (base / "fernet").write_bytes(Fernet.generate_key())
        negative = subprocess.run(cmd, check=False, capture_output=True, timeout=10)
        assert negative.returncode and b"InvalidToken" in negative.stderr
        assert checksums(data) == saved
        (base / "fernet").write_bytes(original)
        print(
            "Wrong key blocked before startup, all restored file digests unchanged",
            flush=True,
        )
    proc = subprocess.Popen(cmd)
    try:
        for _ in range(150):
            assert proc.poll() is None
            try:
                request("/health")
                break
            except ConnectionRefusedError:
                time.sleep(0.1)
        subprocess.run(cmd + ["check"], check=True)
        request("/tasks", 401)
        request(
            "/pair",
            method="OPTIONS",
            extra={
                "Origin": "http://tauri.localhost",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        request(
            "/pair",
            method="OPTIONS",
            extra={
                "Origin": "https://tauri.localhost",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        request(
            "/pair",
            403,
            owner,
            method="POST",
            extra={"Origin": "https://other.invalid"},
        )
        user = request("/pair", token=device, method="POST")["token"]
        path = "/owner/credentials"
        request(path, 403, user)
        auth = request("/pair", token=owner, method="POST")["token"]
        if phase == "baseline":
            request(
                path,
                token=auth,
                method="POST",
                body={"provider": "nvidia", "label": "fixture", "secret_value": secret},
            )
        if phase == "baseline":
            reminder = request(
                "/reminders",
                token=user,
                method="POST",
                body={
                    "title": "Synthetic schedule",
                    "due_at": "2032-02-10T09:00",
                    "timezone": "Asia/Calcutta",
                },
            )
            assert reminder["due_at_utc"] == "2032-02-10T03:30:00+00:00"
            request(
                "/notes",
                token=user,
                method="POST",
                body={"title": "Restore test", "content": "Blue lake"},
            )
            request(
                "/commands",
                token=user,
                method="POST",
                body={"mode": "plan", "text": "List events"},
            )
            notes = request("/notes", token=user)
            tasks = request("/tasks", token=user)
            assert len(notes) == len(tasks) == 1
        assert request("/reminders", token=user) == [reminder]
        assert not request("/reminders", token=auth)
        print(phase, "India time alias and account schedule verified", flush=True)
        assert notes == request("/notes", token=user) and tasks == request(
            "/tasks", token=user
        )
        assert not request("/notes", token=auth) and not request("/tasks", token=auth)
        print(phase, "tester note and task verified, owner lists empty", flush=True)
        result = request(path, token=auth)
        assert result["total"] == 1 and secret not in str(result)
        if phase == "baseline":
            credential_id = result["items"][0]["credential_id"]
        else:
            assert result["items"][0]["credential_id"] == credential_id
        if phase == "restart":
            request(
                path,
                token=auth,
                method="POST",
                body={
                    "provider": "nvidia",
                    "label": "second",
                    "secret_value": secrets.token_hex(32),
                },
            )
            assert request(path, token=auth)["total"] == 2
        print(
            phase,
            "TLS ready, CORS and role checks passed, records",
            request(path, token=auth)["total"],
            flush=True,
        )
    finally:
        proc.terminate()
        proc.wait(timeout=10)
    if phase == "baseline":
        saved = checksums(data)
        buf = io.BytesIO()
        with tarfile.open(mode="w", fileobj=buf) as archive:
            for child in data.iterdir():
                archive.add(child, arcname=child.name)
        backup.write_bytes(cipher.encrypt(buf.getvalue()))
