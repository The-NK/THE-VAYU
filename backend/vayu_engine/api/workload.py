"""Bounded background work, scheduled provider retry, and storage size checks."""

from __future__ import annotations

import threading
import time
import uuid
from pathlib import Path
from typing import Any


def directory_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    total = 0
    for item in path.rglob("*"):
        if item.is_file():
            total += item.stat().st_size
    return total


class BackoffGate:
    """One scheduled provider retry that cancel can stop before the call."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._cancel = threading.Event()
        self._thread: threading.Thread | None = None
        self.calls = 0
        self.state = "idle"
        self.scheduled_mono: float | None = None
        self.due_mono: float | None = None
        self.attempts = 0

    def schedule(self, delay_s: float) -> dict[str, Any]:
        with self._lock:
            previous = self._thread
            self._cancel.set()
        if previous is not None:
            previous.join(timeout=1)
        with self._lock:
            if self.attempts >= 3:
                self.state = "retry_cap"
                return self.snapshot()
            self._cancel = threading.Event()
            self.state = "scheduled"
            self.scheduled_mono = time.monotonic()
            self.due_mono = self.scheduled_mono + delay_s
            self.attempts += 1
            cancel = self._cancel

            def run() -> None:
                if cancel.wait(delay_s):
                    with self._lock:
                        if self.state == "scheduled":
                            self.state = "cancelled"
                    return
                with self._lock:
                    if cancel.is_set():
                        self.state = "cancelled"
                        return
                    self.calls += 1
                    self.state = "called"

            self._thread = threading.Thread(target=run, daemon=True)
            self._thread.start()
            return self.snapshot()

    def cancel(self) -> dict[str, Any]:
        self._cancel.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout=1)
        with self._lock:
            if self.state == "scheduled":
                self.state = "cancelled"
            return self.snapshot()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self.state,
                "calls": self.calls,
                "attempts": self.attempts,
                "scheduled_mono": self.scheduled_mono,
                "due_mono": self.due_mono,
            }


class BoundedTaskQueue:
    """Run at most `cap` synthetic jobs and keep the rest queued."""

    def __init__(self, cap: int = 2) -> None:
        self.cap = cap
        self._lock = threading.Lock()
        self._active = 0
        self._jobs: dict[str, dict[str, Any]] = {}
        self._waiting: list[str] = []
        self.log: list[str] = []

    def enqueue(self, label: str) -> dict[str, Any]:
        job_id = "job_" + uuid.uuid4().hex[:10]
        with self._lock:
            self._jobs[job_id] = {"job_id": job_id, "label": label, "status": "queued"}
            self._waiting.append(job_id)
            self.log.append(f"queued {job_id}")
            self._pump_locked()
            return dict(self._jobs[job_id])

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "cap": self.cap,
                "active": self._active,
                "queued": len(self._waiting),
                "jobs": [dict(job) for job in self._jobs.values()],
                "log": list(self.log),
            }

    def _pump_locked(self) -> None:
        while self._active < self.cap and self._waiting:
            job_id = self._waiting.pop(0)
            self._jobs[job_id]["status"] = "running"
            self._active += 1
            self.log.append(f"running {job_id}")
            threading.Thread(target=self._run, args=(job_id,), daemon=True).start()

    def _run(self, job_id: str) -> None:
        time.sleep(0.25)
        with self._lock:
            self._jobs[job_id]["status"] = "completed"
            self._active = max(0, self._active - 1)
            self.log.append(f"completed {job_id}")
            self._pump_locked()
