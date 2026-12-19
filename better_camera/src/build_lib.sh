#!/bin/sh
# build_lib.sh — Compile libbetter_camera.so dans l'environnement WSL nac_simu
# Usage (depuis Windows) :
#   wsl -d nac_simu -- bash /mnt/c/dev/nac/MyNac/ANW4-main/better_camera/src/build_lib.sh
set -eu

ROOT=$(cd "$(dirname "$0")/.." && pwd)
SRC="$ROOT/src/better_camera_hook.c"
OUT="$ROOT/src/libbetter_camera.so"
FW_LIB="${FW_LIB:-/mnt/c/dev/nac/extracted_firmware/rootfs-emmc/lib}"

arm-linux-gnueabihf-gcc -shared -fPIC -std=gnu11 -O2 -Wall -Wextra \
  -U_TIME_BITS -U_FILE_OFFSET_BITS \
  "$SRC" -o "$OUT" \
  -nodefaultlibs -Wl,-z,defs \
  "$FW_LIB/libdl-2.18.so" \
  "$FW_LIB/libc-2.18.so" \
  "$FW_LIB/libpthread-2.18.so" \
  -lgcc

echo "[OK] $OUT"
sha256sum "$OUT"
arm-linux-gnueabihf-readelf -d "$OUT" | grep NEEDED
arm-linux-gnueabihf-readelf -V "$OUT" | grep -oE 'GLIBC_[0-9.]+' | sort -u
