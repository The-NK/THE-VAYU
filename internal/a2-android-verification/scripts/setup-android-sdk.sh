#!/usr/bin/env bash
# Idempotent Android SDK setup for the A2 Android-verification worker.
# Installs free SDK packages only. Does not boot an emulator and does not
# attempt software-only emulation.
set -euo pipefail

ANDROID_HOME="${ANDROID_HOME:-$HOME/Android/Sdk}"
CMDLINE_ZIP="commandlinetools-linux-17093898_latest.zip"
CMDLINE_URL="https://dl.google.com/android/repository/${CMDLINE_ZIP}"
CMDLINE_SHA1="004febf4fc1c08a429c3a8bb9811ce5b48c69652"
WORKDIR="${TMPDIR:-/tmp}/vayu-android-sdk-dl"

mkdir -p "$WORKDIR" "$ANDROID_HOME/cmdline-tools"
cd "$WORKDIR"

if [[ ! -x "$ANDROID_HOME/cmdline-tools/latest/bin/sdkmanager" ]]; then
  curl -fL --retry 4 --retry-delay 4 -o "$CMDLINE_ZIP" "$CMDLINE_URL"
  echo "${CMDLINE_SHA1}  ${CMDLINE_ZIP}" | sha1sum -c -
  rm -rf cmdline-tools
  unzip -q "$CMDLINE_ZIP"
  rm -rf "$ANDROID_HOME/cmdline-tools/latest"
  mkdir -p "$ANDROID_HOME/cmdline-tools/latest"
  mv cmdline-tools/* "$ANDROID_HOME/cmdline-tools/latest/"
fi

export ANDROID_HOME ANDROID_SDK_ROOT="$ANDROID_HOME"
export PATH="$ANDROID_HOME/cmdline-tools/latest/bin:$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"

sdkmanager --sdk_root="$ANDROID_HOME" \
  "platform-tools" \
  "emulator" \
  "platforms/android-35" \
  "build-tools/35.0.0" \
  "system-images/android-35/google_apis/x86_64"

if ! avdmanager list avd | grep -q "Name: vayu_api35"; then
  echo no | avdmanager create avd -n vayu_api35 -k "system-images;android-35;google_apis;x86_64" -d pixel_6 --force
fi

echo "Android SDK ready at $ANDROID_HOME"
echo "AVD vayu_api35 is defined. Do not boot it until nested virtualization exposes /dev/kvm."
