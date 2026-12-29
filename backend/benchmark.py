"""Loopback-only smoke and profile for a fresh disposable Docker container."""

import json
import os
import statistics
import subprocess
import time
import uuid

import httpx


def usage():
    data = subprocess.check_output(
        ["docker", "exec", "vayu-verified", "cat", "/proc/1/stat"], text=True
    ).split()
    return (
        (int(data[13]) + int(data[14])) / os.sysconf("SC_CLK_TCK"),
        int(data[23]) * os.sysconf("SC_PAGE_SIZE") / 2**20,
    )


with httpx.Client(base_url="http://127.0.0.1:9372", timeout=10) as client:
    assert client.get("/health").is_success
    assert client.get("/tasks").status_code == 401
    token = client.post(
        "/pair", headers={"Authorization": "Bearer " + os.environ["VAYU_PAIRING_KEY"]}
    ).json()["token"]
    client.headers["Authorization"] = "Bearer " + token
    client.patch("/permissions/calendar.events", json={"granted": True}).raise_for_status()
    cpu, rss = usage()
    elapsed = []
    processing = []
    for _ in range(50):
        start = time.perf_counter()
        response = client.post(
            "/commands/stream",
            json={"text": "List events"},
            headers={"Idempotency-Key": uuid.uuid4().hex},
        )
        elapsed.append((time.perf_counter() - start) * 1000)
        event = json.loads(response.text.splitlines()[-1])
        assert event["task"]["status"] == "completed"
        processing.append(event["engine"])
    end, final = usage()
    print("CPU seconds", end - cpu, "RSS MiB", rss, final)
    for name, values in (("round trip", elapsed), ("engine", processing)):
        print(name, "median ms", statistics.median(values), "p95", sorted(values)[47])
