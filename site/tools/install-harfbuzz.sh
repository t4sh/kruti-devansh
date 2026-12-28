#!/usr/bin/env bash
# SPDX-License-Identifier: Apache-2.0
set -euo pipefail
: "${RUNNER_TEMP:?Run on a GitHub Actions Linux runner}"
: "${GITHUB_PATH:?Missing GitHub Actions path file}"
sudo apt-get update
sudo apt-get install -y --no-install-recommends libglib2.0-dev meson ninja-build
tools="$RUNNER_TEMP/specimen-harfbuzz"
mkdir -p "$tools"
curl --fail --silent --show-error --location \
  https://github.com/harfbuzz/harfbuzz/releases/download/15.1.0/harfbuzz-15.1.0.tar.xz \
  --output "$tools/harfbuzz.tar.xz"
printf '%s  %s\n' 0fc7c565443a5f4be7da65ac5ee5bd737d9b158dc908708b7689a0a5796b0c8d \
  "$tools/harfbuzz.tar.xz" | sha256sum --check
tar -xf "$tools/harfbuzz.tar.xz" -C "$tools"
meson setup "$tools/build" "$tools/harfbuzz-15.1.0" --buildtype=release \
  -Dauto_features=disabled -Dglib=enabled -Dutilities=enabled \
  -Dtests=disabled -Ddocs=disabled -Dsubset=disabled \
  -Dvector=disabled -Draster=disabled -Dgpu=disabled
meson compile -C "$tools/build" hb-shape
"$tools/build/util/hb-shape" --version
echo "$tools/build/util" >> "$GITHUB_PATH"
