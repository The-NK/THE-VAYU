"""Explicit, pinned TinyASR downloads. Inference never invokes this module."""

import argparse
import hashlib
import shutil
import tempfile
from pathlib import Path
from urllib.request import HTTPRedirectHandler, build_opener

from .pins import MODELS, PACKS
from .tinyasr import VAD, verified_bytes


class HTTPSOnly(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise ValueError("Insecure download redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def install(root: Path, name: str):
    size, digest = PACKS[name]
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if (root / name).exists():
        verified_bytes(root, name)
        return
    if shutil.disk_usage(root).free < size:
        raise OSError("Insufficient storage")
    url = f"https://huggingface.co/TelegramMessenger/TinyASR/resolve/{MODELS}/models/{name}"
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        path = Path(tmp) / name
        with build_opener(HTTPSOnly()).open(url, timeout=45) as response, path.open("xb") as out:
            remaining = size
            sha = hashlib.sha256()
            while remaining:
                block = response.read(min(remaining, 65536))
                if not block:
                    raise ValueError("Incomplete download")
                remaining -= len(block)
                sha.update(block)
                out.write(block)
            if response.read(1) or sha.hexdigest() != digest:
                raise ValueError("Unexpected model data")
        verified_bytes(Path(tmp), name)
        (root / name).hardlink_to(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("pack", choices=sorted(set(PACKS) - {VAD}))
    parser.add_argument("--download", action="store_true")
    args = parser.parse_args()
    total = sum(PACKS[name][0] for name in (VAD, args.pack))
    print(f"Pack and VAD require up to {total:,} bytes on disk. Staging uses this same space.")
    if args.download:
        for name in (VAD, args.pack):
            install(args.folder, name)
    else:
        print("Dry run. Add --download to install.")
