"""Run the engine for this PC and, only when asked, for phones on the private network.

    python -m vayu_engine.serve                     this PC only, http://127.0.0.1:8420
    python -m vayu_engine.serve --lan [ADDRESS]     also HTTPS on one private address

Both listeners share one process because sessions, approvals and PC jobs live in memory.
Phones trust a private CA through the fingerprint in the pairing link, so nothing is added
to any system trust store.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import contextlib
import ipaddress
import json
import os
import secrets
import signal
import socket
import ssl
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

import uvicorn
from cryptography import x509
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

PRIVATE_NETWORKS = tuple(
    ipaddress.ip_network(net)
    # 100.64.0.0/10 is what private VPNs such as Tailscale use.
    for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10")
)
LEAF_DAYS = 397


def private_address(value: str) -> str:
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        raise ValueError(f"{value!r} is not an IPv4 address") from None
    if not any(address in net for net in PRIVATE_NETWORKS):
        raise ValueError(f"{address} is not a private network address")
    return str(address)


def detect_address() -> str:
    """The address this PC uses on its main network. Connecting a UDP socket sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(("192.0.2.1", 9))
        return private_address(sock.getsockname()[0])


def _certificate(name: str, public_key, issuer: x509.Name | None, days: int):
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
    now = datetime.now(UTC)
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer or subject)
        .public_key(public_key)
        .serial_number(x509.random_serial_number())
        # Phones with a slightly slow clock must still accept a new certificate.
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=days))
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(public_key), critical=False)
    )


def _usage(*, signs_certificates: bool) -> x509.KeyUsage:
    return x509.KeyUsage(
        digital_signature=not signs_certificates,
        content_commitment=False,
        key_encipherment=False,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=signs_certificates,
        crl_sign=signs_certificates,
        encipher_only=False,
        decipher_only=False,
    )


class LanIdentity:
    """This engine's private CA. Its key is stored encrypted and never leaves the PC."""

    def __init__(self, data_dir: Path, cipher: Fernet) -> None:
        self.path = data_dir / "lan_ca.bin"
        if self.path.exists():
            try:
                saved = json.loads(cipher.decrypt(self.path.read_bytes()))
            except InvalidToken:
                raise RuntimeError(
                    "lan_ca.bin was made with a different VAYU_ENCRYPTION_KEY. Restore that key, "
                    "or delete the file and pair phones again."
                ) from None
            self.key = serialization.load_pem_private_key(saved["key"].encode(), None)
            self.cert = x509.load_pem_x509_certificate(saved["cert"].encode())
            if self.cert.not_valid_after_utc > datetime.now(UTC) + timedelta(days=LEAF_DAYS):
                return
        self.key = ec.generate_private_key(ec.SECP256R1())
        self.cert = (
            _certificate("Vayu private engine", self.key.public_key(), None, 3650)
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(_usage(signs_certificates=True), critical=True)
            .sign(self.key, hashes.SHA256())
        )
        body = {
            "key": self.key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            ).decode(),
            "cert": self.cert.public_bytes(serialization.Encoding.PEM).decode(),
        }
        pending = self.path.with_suffix(".tmp")
        pending.write_bytes(cipher.encrypt(json.dumps(body).encode()))
        os.chmod(pending, 0o600)
        os.replace(pending, self.path)

    @property
    def fingerprint(self) -> str:
        return base64.urlsafe_b64encode(self.cert.fingerprint(hashes.SHA256())).rstrip(b"=").decode()

    def server_context(self, address: str) -> ssl.SSLContext:
        """A fresh certificate for this address, so a new address never needs a new CA."""
        key = ec.generate_private_key(ec.SECP256R1())
        leaf = (
            _certificate("Vayu engine", key.public_key(), self.cert.subject, LEAF_DAYS)
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .add_extension(_usage(signs_certificates=False), critical=True)
            .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
            .add_extension(
                x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address(address))]),
                critical=False,
            )
            .add_extension(
                x509.AuthorityKeyIdentifier.from_issuer_public_key(self.key.public_key()),
                critical=False,
            )
            .sign(self.key, hashes.SHA256())
        )
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        # ssl only loads keys from files, so this one is encrypted with a password that is
        # never written down, and removed straight away.
        password = secrets.token_bytes(32).hex().encode()
        with tempfile.TemporaryDirectory(prefix="vayu-") as folder:
            chain = Path(folder) / "chain.pem"
            chain.write_bytes(
                key.private_bytes(
                    serialization.Encoding.PEM,
                    serialization.PrivateFormat.PKCS8,
                    serialization.BestAvailableEncryption(password),
                )
                + leaf.public_bytes(serialization.Encoding.PEM)
                + self.cert.public_bytes(serialization.Encoding.PEM)
            )
            context.load_cert_chain(chain, password=password)
        return context


class _Server(uvicorn.Server):
    @contextlib.contextmanager
    def capture_signals(self):
        # serve() stops both listeners together.
        yield


async def serve(servers: list[uvicorn.Server]) -> None:
    def stop(*_: object) -> None:
        for server in servers:
            server.should_exit = True

    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), stop)
    running = [asyncio.create_task(server.serve()) for server in servers]
    await asyncio.wait(running, return_when=asyncio.FIRST_COMPLETED)
    stop()
    await asyncio.gather(*running)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m vayu_engine.serve", description="Run Vayu.")
    parser.add_argument("--port", type=int, help="loopback port (default: VAYU_PORT or 8420)")
    parser.add_argument(
        "--lan",
        nargs="?",
        const="auto",
        metavar="ADDRESS",
        help="also accept paired phones over HTTPS on this private address",
    )
    parser.add_argument("--lan-port", type=int, default=8443)
    args = parser.parse_args(argv)

    address = None
    if args.lan:
        if len(os.getenv("VAYU_PAIRING_KEY", "")) < 32:
            parser.error("set VAYU_PAIRING_KEY to at least 32 characters before using --lan")
        try:
            address = detect_address() if args.lan == "auto" else private_address(args.lan)
        except (OSError, ValueError) as exc:
            parser.error(f"no usable private address: {exc}")

    from vayu_engine.api.app import app

    runtime = app.state.vayu
    port = args.port or runtime.config.port
    servers = [_Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False))]
    if address:
        identity = LanIdentity(runtime.config.data_dir, runtime.memory._fernet)
        context = identity.server_context(address)
        servers.append(
            _Server(
                uvicorn.Config(
                    app,
                    host=address,
                    port=args.lan_port,
                    access_log=False,
                    lifespan="off",
                    limit_concurrency=64,
                    proxy_headers=False,
                    server_header=False,
                    ssl_context_factory=lambda _config, _default: context,
                )
            )
        )
        app.state.lan = {
            "address": address,
            "port": args.lan_port,
            "fingerprint": identity.fingerprint,
        }
    asyncio.run(serve(servers))


if __name__ == "__main__":
    main()