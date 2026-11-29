#!/bin/bash
# Build and install the C libnfs library as a static library into
# C:/libnfs-install (Windows runner, run from Git Bash by cibuildwheel).
# Static, so the wheel needs no extra DLL.
set -euxo pipefail

LIBNFS_REF="${LIBNFS_REF:-master}"
LIBNFS_REPO="${LIBNFS_REPO:-https://github.com/sahlberg/libnfs.git}"
SRC="${RUNNER_TEMP:-C:/Temp}/libnfs-src"

rm -rf "$SRC"
git clone --depth 1 --branch "$LIBNFS_REF" "$LIBNFS_REPO" "$SRC"
git -C "$SRC" log -1 --format='Building libnfs %H %s'
cmake -S "$SRC" -B "$SRC/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX=C:/libnfs-install \
  -DBUILD_SHARED_LIBS=OFF \
  -DENABLE_TESTS=OFF -DENABLE_EXAMPLES=OFF -DENABLE_UTILS=OFF
cmake --build "$SRC/build" --config Release
cmake --install "$SRC/build" --config Release
find C:/libnfs-install -type f
