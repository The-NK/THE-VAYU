#!/bin/sh
# Run with the verified base image and the pinned backend dependencies installed.
set -eu
cd "$(dirname "$0")/.."
test "$(docker image inspect vayu-validation:925eeb4 --format '{{.Id}}')" = sha256:c5eaaeb15a52725d62d1f195b0694fdc01edf1578f60e65e2831f3556fb9712d
python3 - <<'PY'
from importlib.metadata import distribution
from pathlib import Path
import shutil
import subprocess
import tempfile

package = distribution("tzdata")
if package.version != "2026.6":
    raise SystemExit("Install the pinned backend tzdata version first")
with tempfile.TemporaryDirectory() as tmp:
    for entry in ("tzdata", f"tzdata-{package.version}.dist-info"):
        shutil.copytree(package.locate_file(entry), Path(tmp)/entry,ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run(["docker","build","--network","none","--pull=false","--build-context",f"zones={tmp}",
                    "-f","staging/Dockerfile","-t","vayu-validation:wq-v2","backend"],check=True)
PY
