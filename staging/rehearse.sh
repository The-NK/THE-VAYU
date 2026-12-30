#!/bin/sh
set -eu
cd "$(dirname "$0")"
{ printf 'import pathlib\npathlib.Path("/tmp/launch.py").write_bytes('
  python3 -c 'print(repr(open("launch.py","rb").read()) + ")")'
  cat rehearse.py
} | docker run --rm -i --network none --read-only --user 10001:10001 --cap-drop ALL \
 --security-opt no-new-privileges --tmpfs /tmp:rw,noexec,nosuid,size=32m \
 --tmpfs /var/lib/vayu:uid=10001,gid=10001,mode=0700 \
 --tmpfs /run/stage:uid=10001,gid=10001,mode=0700 "${1:?supply verified local image ID}" python -
