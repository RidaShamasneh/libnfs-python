#!/bin/bash
# Build and install the C libnfs library as a static library into
# /tmp/libnfs-install (macOS runner, run by cibuildwheel before-all).
# Static, so the wheel needs no extra dylib.
set -euxo pipefail

LIBNFS_REF="${LIBNFS_REF:-master}"
LIBNFS_REPO="${LIBNFS_REPO:-https://github.com/sahlberg/libnfs.git}"
PREFIX=/tmp/libnfs-install
SRC="${RUNNER_TEMP:-/tmp}/libnfs-src"

rm -rf "$SRC" "$PREFIX"
git clone --depth 1 --branch "$LIBNFS_REF" "$LIBNFS_REPO" "$SRC"
git -C "$SRC" log -1 --format='Building libnfs %H %s'
# Native build (each arch has its own runner); CMake honours the
# MACOSX_DEPLOYMENT_TARGET that the workflow sets, so it matches the wheel.
cmake -S "$SRC" -B "$SRC/build" \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DCMAKE_INSTALL_LIBDIR=lib \
  -DCMAKE_POSITION_INDEPENDENT_CODE=ON \
  -DBUILD_SHARED_LIBS=OFF \
  -DENABLE_TESTS=OFF -DENABLE_EXAMPLES=OFF -DENABLE_UTILS=OFF
cmake --build "$SRC/build" -j"$(sysctl -n hw.ncpu)"
cmake --install "$SRC/build"
find "$PREFIX" -type f
