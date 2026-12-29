#!/bin/sh
# Vosk small English US 0.15, Apache 2.0. Run from desktop/.
set -eu
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [ -n "${1:-}" ]; then
 cp "$1" "$tmp/model.zip"
else
 curl -fsSL --retry 2 https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o "$tmp/model.zip"
fi
(cd "$tmp" && echo "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498  model.zip" | sha256sum -c -)
unzip -q "$tmp/model.zip" -d "$tmp"
mv "$tmp/vosk-model-small-en-us-0.15" "$tmp/model"
tar -czf "$tmp/english.tar.gz" -C "$tmp" model
mv "$tmp/english.tar.gz" public/
