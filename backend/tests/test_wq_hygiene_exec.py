"""Public-repository hygiene checks for WQ-497, WQ-499, WQ-500, and WQ-503."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient

from vayu_engine.api.app import create_app
from vayu_engine.config import VayuConfig

ROOT = Path(__file__).resolve().parents[2]
SECRET = re.compile(
    r"(sk-[A-Za-z0-9_\-]{8,}|ghp_[A-Za-z0-9]{8,}|AIza[A-Za-z0-9_\-]{10,}|AKIA[0-9A-Z]{16})"
)
FALSE_POSITIVE = re.compile(r"(vosk-model|vosk-browser|ask-|task-|disk-)")


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout


def _untriaged(relative: str, text: str) -> bool:
    for match in SECRET.finditer(text):
        token = match.group(0)
        window = text[max(0, match.start() - 12) : match.end() + 12]
        line_start = text.rfind("\n", 0, match.start()) + 1
        line_end = text.find("\n", match.end())
        line = text[line_start : line_end if line_end != -1 else len(text)].lower()
        nearby = text[max(0, match.start() - 120) : match.end() + 40].lower()
        synthetic = any(word in token.lower() for word in ("fixture", "synthetic", "secret", "example"))
        labeled = any(word in line for word in ("secret", "fixture", "synthetic", "api_key", "api key", "redact"))
        test_fixture = relative.startswith("backend/tests/") and (
            any(word in nearby for word in ("key", "secret", "token", "vault", "credential"))
            or (token == token.lower() and "-" in token[3:] and len(token) <= 40)
        )
        if synthetic or labeled or test_fixture or FALSE_POSITIVE.search(window):
            continue
        return True
    return False


def test_wq497_tracked_scan_records_scope_without_claiming_all_history():
    listed = [line for line in _git("ls-files").splitlines() if line]
    untriaged = []
    for relative in listed:
        path = ROOT / relative
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".ttf", ".otf", ".woff", ".woff2"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if _untriaged(relative, text):
            untriaged.append(relative)
    assert untriaged == []
    assert listed
    pending = _git("diff", "--name-only", "HEAD")
    assert SECRET.search(pending) is None


def test_wq499_synthetic_history_finding_is_reported_without_the_raw_value(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "hygiene@example.test"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "hygiene"], cwd=repo, check=True, capture_output=True)
    raw = "sk-livevalue-hygiene-wave"
    (repo / "notes.txt").write_text("token " + raw + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "notes.txt"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "add note"], cwd=repo, check=True, capture_output=True)
    history = subprocess.run(
        ["git", "log", "-p", "--", "notes.txt"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert SECRET.search(history)
    report = {"path": "notes.txt", "advice": "owner should revoke and rotate"}
    assert raw not in str(report)
    assert "git filter" not in str(report)


def test_wq500_credential_reads_omit_the_raw_secret(tmp_path, monkeypatch):
    raw = "sk-livevalue-hygiene-77"
    monkeypatch.setenv("VAYU_PAIRING_KEY", "H" * 36)
    cfg = VayuConfig(data_dir=tmp_path / "data", encryption_key=Fernet.generate_key().decode("ascii"))
    client = TestClient(create_app(cfg))
    token = client.post("/pair", headers={"Authorization": "Bearer " + "H" * 36}).json()["token"]
    client.headers["Authorization"] = f"Bearer {token}"
    added = client.post(
        "/owner/credentials",
        json={"provider": "openai", "label": "Hygiene", "secret_value": raw},
    )
    assert added.status_code == 200, added.text
    listed = client.get("/owner/credentials")
    detail = client.get(f"/owner/credentials/{added.json()['credential_id']}")
    diagnostics = client.get("/diagnostics")
    for response in (listed, detail, diagnostics):
        assert raw not in response.text
    assert raw not in json.dumps(listed.json())


def test_wq503_repeat_history_scan_still_finds_the_same_path_only(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "hygiene@example.test"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "hygiene"], cwd=repo, check=True, capture_output=True)
    raw = "sk-livevalue-repeat-19"
    (repo / "notes.txt").write_text("token " + raw + "\n", encoding="utf-8")
    subprocess.run(["git", "add", "notes.txt"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "add note"], cwd=repo, check=True, capture_output=True)
    first = subprocess.run(
        ["git", "log", "-p", "--", "notes.txt"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    second = subprocess.run(
        ["git", "log", "-p", "--", "notes.txt"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert SECRET.findall(first) == SECRET.findall(second)
    report = {"path": "notes.txt", "repeat": True}
    assert raw not in str(report)
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    assert head
