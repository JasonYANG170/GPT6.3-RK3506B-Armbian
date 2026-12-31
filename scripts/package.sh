#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
project=$(cd -- "$(dirname -- "$0")/.." && pwd)
src=$(realpath "${1:?Expected the Armbian build directory}")
out=${2:?Expected an output directory}
shopt -s nullglob nocaseglob
images=("$src"/output/images/*rk3506b-boarda*trixie*vendor*.img)
if (( ${#images[@]} != 1 )); then
	echo "Expected exactly one BoardA image under $src/output/images" >&2
	exit 1
fi
img=${images[0]}
mkdir -p "$out"
out=$(realpath "$out")
bash "$project/scripts/verify-image.sh" "$img" "$out" | sed "s|^$src/output/images/||" | tee "$out/image-verification.txt"
echo "ARMBIAN_BUILD=$(git -C "$src" rev-parse HEAD)" >> "$out/build-info.txt"
rkbin=$src/cache/sources/rkbin-tools
loader=rk3506_loader_v1.09.112.bin
echo "605ff6b38244b8d69ab0867d6623b16bd9ec73f0527917876837e4441d2c8a1b  $rkbin/rk35/$loader" | sha256sum -c -
cd "$out"
name=$(basename "$img")
xz -T0 -3 -c "$img" > "$name.xz.tmp"
xz -t --format=xz "$name.xz.tmp"
mv "$name.xz.tmp" "$name.xz"
cp "$rkbin/rk35/$loader" .
cp "$rkbin/LICENSE.TXT" LICENSE.rkbin.txt
cp "$src/userpatches/boarda-kernel/rtl8xxxu/firmware/LICENCE.rtlwifi_firmware.txt" .
cp "$project/scripts/check-board.sh" .
sha256sum "$name.xz" "$loader" LICENSE.rkbin.txt LICENCE.rtlwifi_firmware.txt check-board.sh \
	u-boot-rockchip.bin rk3506b-boarda.dtb zImage rtl8xxxu.ko* build-info.txt image-verification.txt > SHA256SUMS
sha256sum -c SHA256SUMS
