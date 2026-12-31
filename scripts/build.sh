#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
project=$(cd -- "$(dirname -- "$0")/.." && pwd)
work=${BOARDA_WORK:-"$project/.work"}
mkdir -p "$work"
work=$(cd "$work" && pwd)
src="$work/framework"
rev=97f46866ed8c651c859f8225ff16c9c6c272fdc4

if (( EUID != 0 )); then
	echo "Run with sudo on Ubuntu 26.04 or Debian 13 (native build)." >&2
	exit 1
fi
case $(stat -f -c %T "$work") in
	9p|drvfs|ntfs*|fuseblk) echo "Set BOARDA_WORK to a Linux filesystem." >&2; exit 1 ;;
esac
if [[ ! -e $src ]]; then
	git init -q "$src"
	git -C "$src" remote add origin https://github.com/armbian/build.git
fi
cd "$src"
[[ -d .git && $(git remote get-url origin) == 'https://github.com/armbian/build.git' ]] ||
	{ echo "Expected a dedicated armbian/build checkout in $src" >&2; exit 1; }
if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
	git fetch --depth=1 origin "$rev"
	git checkout -q --detach "$rev"
fi
[[ $(git rev-parse HEAD) == "$rev" ]] ||
	{ echo "Unexpected framework version. Use an empty BOARDA_WORK." >&2; exit 1; }

python3 tools/validate-board-config.py "$project/armbian/config/boards/rk3506b-boarda.csc" >&2
mkdir -p userpatches
cp -R "$project/armbian/." userpatches/
uboot=userpatches/u-boot/v2026.07-rk3506
mkdir -p "$uboot"
cp -R "$project/bootloader/"{dt,defconfig} "$uboot/"
install -Dm644 "$project/kernel/rk3506b-boarda.dts" userpatches/kernel/rk35xx-vendor-6.1/dt/rk3506b-boarda.dts
install -Dm644 "$project/kernel/boarda-kernel.inc" userpatches/boarda-kernel/boarda-kernel.inc
bash "$project/kernel/fetch-wifi.sh" userpatches/boarda-kernel/rtl8xxxu >&2

opts=(BOARD=rk3506b-boarda BRANCH=vendor RELEASE=trixie BUILD_MINIMAL=yes BUILD_DESKTOP=no
	KERNEL_CONFIGURE=no KERNEL_BTF=no KERNEL_GIT=shallow EXTRAWIFI=no
	PREFER_DOCKER=no MANAGE_ACNG=no SYNC_CLOCK=no INSTALL_ARMBIAN_FIRMWARE=no
	ROOTFS_TYPE=ext4 COMPRESS_OUTPUTIMAGE=sha SHARE_LOG=no)
case ${1:-build} in
	config) CI=false ./compile.sh config-dump-json "${opts[@]}"; exit ;;
	build) ALLOW_ROOT=yes ./compile.sh build "${opts[@]}" ;;
	*) echo "Usage: $0 [config|build]" >&2; exit 2 ;;
esac
bash "$project/scripts/package.sh" "$src" "$project/output"
