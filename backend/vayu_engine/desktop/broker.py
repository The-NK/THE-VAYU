"""Hands approved actions to one paired PC and accepts one result for each.

Jobs stay in memory only. A restart drops them instead of replaying input on
somebody's PC.
"""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

PRESENCE_SECONDS = 10.0
QUEUE_SECONDS = 20.0
RUN_SECONDS = 60.0


class DesktopUnavailable(RuntimeError):
    """No single PC is ready to take work for this account."""


class DesktopStopped(DesktopUnavailable):
    """The person turned PC control off after this work was approved."""


@dataclass
class DesktopJob:
    task_id: str
    step_id: str
    account_id: str
    device_id: str
    pc_id: str
    action: str
    params: dict[str, Any]
    queued_at: float
    # When a person last asked for or approved this work. Stop on the PC refuses anything older.
    authorised_at: float
    claimed_at: float | None = None
    stop: bool = False
    job_id: str = field(default_factory=lambda: f"job_{uuid.uuid4().hex}")


class DesktopControlAdapter(Protocol):
    def online(self, account_id: str) -> list[str]:
        """Return device ids currently present for one account."""
        ...

    def enqueue(
        self,
        *,
        account_id: str,
        task_id: str,
        step_id: str,
        action: str,
        params: dict[str, Any],
        authorised_at: float | None = None,
        only: str | None = None,
    ) -> DesktopJob:
        """Queue one approved desktop action for the account PC."""
        ...


class DesktopBroker:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        # (account_id, device_id) -> last poll
        self._seen: dict[tuple[str, str], float] = {}
        self._jobs: dict[str, DesktopJob] = {}
        self._turned_off: dict[str, float] = {}
        # (account_id, device_id) -> the running copy of Vayu on that PC
        self._runs: dict[tuple[str, str], str] = {}

    def _present(self, account_id: str, device_id: str) -> bool:
        seen = self._seen.get((account_id, device_id))
        return seen is not None and self._clock() - seen <= PRESENCE_SECONDS

    def online(self, account_id: str) -> list[str]:
        return [d for a, d in self._seen if a == account_id and self._present(a, d)]

    def enqueue(
        self,
        *,
        account_id: str,
        task_id: str,
        step_id: str,
        action: str,
        params: dict[str, Any],
        authorised_at: float | None = None,
        only: str | None = None,
    ) -> DesktopJob:
        """Queue work for the account's one PC.

        `only` names one running copy of Vayu. The record of what it moved lives in that copy,
        and it stays the same when the PC signs in again under a new device ID.
        """
        devices = [
            d for d in self.online(account_id) if only in (None, self._runs[(account_id, d)])
        ]
        turned_off = self._turned_off.get(account_id, float("-inf"))
        if not devices and authorised_at is not None and turned_off >= authorised_at:
            raise DesktopStopped("PC control was turned off on your PC, so the rest didn’t run.")
        if not devices and self.online(account_id):
            raise DesktopUnavailable(
                "The PC this started on isn’t connected. Turn on PC control there. Nothing ran."
            )
        if not devices:
            raise DesktopUnavailable(
                "Your PC isn’t connected. Open Vayu on the PC and turn on PC control. Nothing ran."
            )
        if len(devices) > 1:
            raise DesktopUnavailable(
                "More than one PC has PC control on. Turn it off on the others. Nothing ran."
            )
        if any(j.account_id == account_id for j in self._jobs.values()):
            raise DesktopUnavailable("Your PC is still busy with another action. Nothing ran.")
        job = DesktopJob(
            task_id=task_id,
            step_id=step_id,
            account_id=account_id,
            device_id=devices[0],
            pc_id=self._runs[(account_id, devices[0])],
            action=action,
            params=dict(params),
            queued_at=self._clock(),
            authorised_at=self._clock() if authorised_at is None else authorised_at,
        )
        self._jobs[job.job_id] = job
        return job

    def job(self, job_id: str) -> DesktopJob | None:
        return self._jobs.get(job_id)

    def now(self) -> float:
        return self._clock()

    def poll(
        self, account_id: str, device_id: str, pc_id: str | None = None
    ) -> tuple[DesktopJob | None, bool]:
        """Record presence, claim at most one job, and say whether to stop the current one."""
        run = pc_id or device_id
        # One PC that signed in again is still one PC, so its earlier sign-in stops counting.
        for earlier in [k for k, r in self._runs.items() if k[0] == account_id and r == run]:
            del self._runs[earlier]
            self._seen.pop(earlier, None)
        self._seen[(account_id, device_id)] = self._clock()
        self._runs[(account_id, device_id)] = run
        mine = [
            j for j in self._jobs.values() if (j.account_id, j.device_id) == (account_id, device_id)
        ]
        if any(j.claimed_at is not None for j in mine):
            return None, any(j.stop for j in mine)
        for job in mine:
            job.claimed_at = self._clock()
            return job, False
        return None, False

    def leave(self, account_id: str, device_id: str) -> None:
        if self._seen.pop((account_id, device_id), None) is not None:
            self._turned_off[account_id] = self._clock()

    def finish(self, job_id: str, account_id: str, device_id: str) -> DesktopJob:
        job = self._jobs.get(job_id)
        if job is None or (job.account_id, job.device_id) != (account_id, device_id):
            raise KeyError("unknown_job")
        if job.claimed_at is None:
            raise ValueError("job_not_claimed")
        return self._jobs.pop(job_id)

    def drop_unclaimed(self, account_id: str) -> list[DesktopJob]:
        """Remove jobs this account has not started. Claimed jobs stay and receive stop."""
        dropped = [
            job
            for job in self._jobs.values()
            if job.account_id == account_id and job.claimed_at is None
        ]
        for job in dropped:
            del self._jobs[job.job_id]
        for job in self._jobs.values():
            if job.account_id == account_id and job.claimed_at is not None:
                job.stop = True
        return dropped

    def cancel(self, task_id: str) -> bool:
        """Drop queued work. Returns True when the PC had already started it."""
        started = False
        for job in [j for j in self._jobs.values() if j.task_id == task_id]:
            if job.claimed_at is None:
                del self._jobs[job.job_id]
            else:
                job.stop = started = True
        return started

    def expired(self) -> list[DesktopJob]:
        """Remove and return jobs that can no longer produce a trustworthy result."""
        now = self._clock()
        gone = [
            j
            for j in self._jobs.values()
            if (
                now - j.claimed_at > RUN_SECONDS
                if j.claimed_at is not None
                else now - j.queued_at > QUEUE_SECONDS
                or not self._present(j.account_id, j.device_id)
            )
        ]
        for job in gone:
            del self._jobs[job.job_id]
        return gone
