"""Phone pairing over the private network, against a real TLS listener."""

import base64
import json
import secrets
import socket
import ssl
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import uvicorn
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization

from vayu_engine.api import access
from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig
from vayu_engine.serve import LanIdentity, _Server, main, private_address

KEY = secrets.token_urlsafe(32)


def trust(identity: LanIdentity) -> ssl.SSLContext:
    return ssl.create_default_context(
        cadata=identity.cert.public_bytes(serialization.Encoding.PEM).decode()
    )


@pytest.fixture
def engine(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VAYU_PAIRING_KEY", KEY)
    app = create_app(VayuConfig.from_env(data_dir_override=tmp_path))
    identity = LanIdentity(tmp_path, app.state.vayu.memory._fernet)
    context = identity.server_context("127.0.0.1")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    server = _Server(
        uvicorn.Config(
            app,
            host="127.0.0.1",
            port=port,
            log_level="error",
            ssl_context_factory=lambda _config, _default: context,
        )
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        assert thread.is_alive()
        time.sleep(0.02)
    yield app, identity, port
    server.should_exit = True
    thread.join(10)


def call(port, context, path, body=None, token="", host="127.0.0.1"):
    request = urllib.request.Request(
        f"https://{host}:{port}{path}",
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, context=context, timeout=10) as response:
        return json.load(response)


def test_phone_pairs_with_the_link_and_a_one_time_code(engine) -> None:
    app, identity, port = engine
    context = trust(identity)
    owner = call(port, context, "/pair", {}, KEY)["token"]
    assert call(port, context, "/pairing/link", token=owner) == {"address": None, "link": None}

    app.state.lan = {"address": "192.168.1.20", "port": 8443, "fingerprint": identity.fingerprint}
    shown = call(port, context, "/pairing/link", token=owner)
    code = call(port, context, "/pairing/challenge", {}, owner)["code"]
    link = urlsplit(shown["link"])
    query = parse_qs(link.query)
    assert (link.scheme, link.netloc) == ("vayu", "pair")
    assert query["engine"] == ["192.168.1.20:8443"] and query["account"] == ["owner"]
    pin = base64.urlsafe_b64decode(query["ca"][0] + "=")
    assert pin == identity.cert.fingerprint(hashes.SHA256())
    assert code not in shown["link"] and KEY not in shown["link"]

    phone = call(
        port,
        context,
        "/pairing/redeem",
        {"code": code, "account_id": "owner", "platform": "android"},
    )
    assert call(port, context, "/session/me", token=phone["token"])["account_id"] == "owner"


def test_other_certificates_and_addresses_are_refused(engine, tmp_path: Path) -> None:
    _, identity, port = engine
    impostor_dir = tmp_path / "impostor"
    impostor_dir.mkdir()
    impostor = LanIdentity(impostor_dir, Fernet(Fernet.generate_key()))
    for context, host in ((trust(impostor), "127.0.0.1"), (trust(identity), "localhost")):
        with pytest.raises(urllib.error.URLError) as refused:
            call(port, context, "/health", host=host)
        assert isinstance(refused.value.reason, ssl.SSLCertVerificationError)


def test_link_needs_a_session(engine) -> None:
    _, identity, port = engine
    with pytest.raises(urllib.error.HTTPError) as refused:
        call(port, trust(identity), "/pairing/link")
    assert refused.value.code == 401


def test_an_unfinished_request_does_not_stop_other_clients(engine, monkeypatch) -> None:
    monkeypatch.setattr(access, "BODY_SECONDS", 1.5)
    _, identity, port = engine
    context = trust(identity)
    with (
        socket.create_connection(("127.0.0.1", port), timeout=10) as raw,
        context.wrap_socket(raw, server_hostname="127.0.0.1") as stalled,
    ):
        stalled.sendall(
            b"POST /pairing/redeem HTTP/1.1\r\nHost: vayu\r\nContent-Type: application/json\r\n"
            b"Content-Length: 100\r\n\r\n{"
        )
        time.sleep(0.3)
        started = time.monotonic()
        assert call(port, context, "/pair", {}, KEY)["token"]
        assert time.monotonic() - started < 1
        assert b" 408 " in stalled.recv(200)


def test_strangers_cannot_use_up_the_pcs_pairing_attempts(tmp_path: Path, monkeypatch) -> None:
    from fastapi.testclient import TestClient

    monkeypatch.setenv("VAYU_PAIRING_KEY", KEY)
    app = create_app(VayuConfig.from_env(data_dir_override=tmp_path))
    stranger = TestClient(app, client=("192.168.1.66", 5000))
    wrong = {"Authorization": "Bearer " + "x" * 40}
    codes = [stranger.post("/pair", headers=wrong).status_code for _ in range(21)]
    assert codes == [401] * 20 + [429]
    owner = TestClient(app, client=("127.0.0.1", 5000))
    assert owner.post("/pair", headers={"Authorization": "Bearer " + KEY}).status_code == 200


def test_the_ca_survives_restarts_and_stays_encrypted(tmp_path: Path) -> None:
    cipher = Fernet(Fernet.generate_key())
    first = LanIdentity(tmp_path, cipher)
    assert LanIdentity(tmp_path, cipher).fingerprint == first.fingerprint
    assert b"PRIVATE KEY" not in (tmp_path / "lan_ca.bin").read_bytes()
    with pytest.raises(RuntimeError, match="VAYU_ENCRYPTION_KEY"):
        LanIdentity(tmp_path, Fernet(Fernet.generate_key()))


@pytest.mark.parametrize("value", ["0.0.0.0", "127.0.0.1", "8.8.8.8", "172.32.0.1", "::1", "pc"])
def test_only_private_addresses_are_served(value: str) -> None:
    with pytest.raises(ValueError):
        private_address(value)


def test_lan_needs_a_strong_pairing_key(monkeypatch, capsys) -> None:
    monkeypatch.setenv("VAYU_PAIRING_KEY", "short")
    with pytest.raises(SystemExit):
        main(["--lan", "192.168.1.20"])
    assert "VAYU_PAIRING_KEY" in capsys.readouterr().err