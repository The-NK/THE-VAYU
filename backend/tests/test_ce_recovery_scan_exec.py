"""Recovery ancestry, exclusive branch, and path-only secret scan."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from ci_history import ensure_commit

ROOT = Path(__file__).resolve().parents[2]
RECOVERY = (
    "cd6cbd12568c217c5f9b99ceb625d77dd5caa04f",
    "8d72ba5b70eab2a6fbd0e9496469137ae5613806",
    "7ce418823de709cf84a89e47534a242c81096547",
    "80226e2b957afa42a0fa39404ed9ad2a59d9b7b2",
    "cbebb6822e277ef2f0c8053b60abd37e1fafdd34",
)
BASELINE = "caf5fb63cc7f546c77072e76631d86d7ad40d736"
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
    return result.stdout.strip()


def test_ce001_five_recovery_commits_are_reachable():
    head = _git("rev-parse", "HEAD")
    for sha in RECOVERY:
        ensure_commit(sha)
        subprocess.run(
            ["git", "merge-base", "--is-ancestor", sha, head],
            cwd=ROOT,
            check=True,
        )
    bundle = list(ROOT.glob("**/*.bundle"))
    assert bundle == []


def test_ce002_recovery_commit_is_an_ancestor_of_private_voice():
    missing = subprocess.run(
        ["git", "rev-parse", "--verify", "origin/vayu/private-voice"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if missing.returncode != 0:
        subprocess.run(
            [
                "git",
                "fetch",
                "origin",
                "+refs/heads/vayu/private-voice:refs/remotes/origin/vayu/private-voice",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    private = _git("rev-parse", "origin/vayu/private-voice")
    merge = subprocess.run(
        ["git", "merge-base", RECOVERY[-1], private],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if merge.returncode != 0:
        subprocess.run(
            ["git", "fetch", "--unshallow", "origin"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        private = _git("rev-parse", "origin/vayu/private-voice")
    assert _git("merge-base", RECOVERY[-1], private) == RECOVERY[-1]
    branch = _git("branch", "--show-current")
    if branch:
        assert branch == "cursor/intelligence-backend-3fc5"
        assert branch != "main"
    else:
        assigned = "origin/cursor/intelligence-backend-3fc5"
        missing = subprocess.run(
            ["git", "rev-parse", "--verify", assigned],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        if missing.returncode != 0:
            subprocess.run(
                [
                    "git",
                    "fetch",
                    "origin",
                    "+refs/heads/cursor/intelligence-backend-3fc5:refs/remotes/origin/cursor/intelligence-backend-3fc5",
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
        tip = _git("rev-parse", assigned)
        head = _git("rev-parse", "HEAD")
        contained = subprocess.run(
            ["git", "merge-base", "--is-ancestor", tip, head],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        assert contained.returncode == 0 or head == tip


def test_ce004_tracked_source_has_no_untriaged_credential_or_audio():
    listed = _git("ls-files").splitlines()
    audio = []
    untriaged = []
    for relative in listed:
        path = ROOT / relative
        if path.suffix.lower() in {".wav", ".mp3", ".m4a", ".ogg", ".flac"}:
            audio.append(relative)
            continue
        if path.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".ttf", ".otf", ".woff", ".woff2"}:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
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
                or (
                    token == token.lower()
                    and "-" in token[3:]
                    and len(token) <= 40
                )
            )
            if synthetic or labeled or test_fixture or FALSE_POSITIVE.search(window):
                continue
            untriaged.append(relative)
            break
    assert audio == []
    assert untriaged == []


def test_ax012_baseline_diff_lists_paths_and_keeps_evidence_free_of_tokens():
    ensure_commit(BASELINE)
    paths = _git("diff", "--name-only", BASELINE, "HEAD").splitlines()
    assert paths
    assert "backend/vayu_engine/api/app.py" in paths
    evidence = (ROOT / "docs" / "parallel" / "baseline-diff.md").read_text(encoding="utf-8")
    assert SECRET.search(evidence) is None
    for relative in paths:
        assert relative in evidence
