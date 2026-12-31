#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
set -euo pipefail
project=$(cd -- "$(dirname -- "$0")/.." && pwd)
img=$(realpath "${1:?Expected an uncompressed BoardA .img file}")
[[ -f $img && $EUID == 0 ]] || { echo "Run as root with a regular image file." >&2; exit 1; }
trap 'echo "Image verification failed at line $LINENO: $BASH_COMMAND" >&2' ERR
python3 "$project/bootloader/verify.py" "$img"
sfdisk --verify "$img"
sfdisk --json "$img" | python3 -c '
import sys, json
t = json.load(sys.stdin)["partitiontable"]
if (t["label"] != "gpt" or t["sectorsize"] != 512 or len(t["partitions"]) != 1
        or t["partitions"][0]["start"] != 32768 or t["lastlba"] >= 7 * 2**21):
    sys.exit("Expected a single GPT partition starting at 16 MiB, image below 7 GiB")
'
root=$(mktemp -d)
cleanup() {
	if mountpoint -q "$root"; then umount "$root"; fi
	rmdir "$root"
}
trap cleanup EXIT
mount -t ext4 -o ro,noload,nodev,nosuid,loop,offset=16777216 "$img" "$root"
uuid=$(blkid -p -O 16777216 -s UUID -o value "$img")
python3 "$project/scripts/check-boot.py" "$root" "$uuid"
boot=$root/boot
cmp "$boot/boot.cmd" "$project/armbian/bootscripts/boot-rk3506.cmd"
modules=$root/usr/lib/modules
config=("$boot"/config-*)
wifi=$(find "$modules/" -name 'rtl8xxxu.ko*' -print -quit)
python3 "$project/kernel/verify.py" "$boot/dtb/rk3506b-boarda.dtb" --config "${config[0]}" --wifi "$wifi"
test -s "$root/usr/lib/firmware/updates/rtlwifi/rtl8188fufw.bin"
test -n "$(find "$modules/" -name 'g_serial.ko*' -print -quit)"
grep -qx g_serial "$root/etc/modules-load.d/boarda-usb.conf"
grep -Fq -- '--long-hostname' "$root/usr/lib/armbian/armbian-autologin-agetty"
grep -Fq -- '--autologin root 1500000 ' "$root/usr/lib/armbian/armbian-autologin-agetty"
grep -Fq -- '--long-hostname --local-line 1500000 ttyGS0 ' "$root/etc/systemd/system/serial-getty@ttyGS0.service.d/10-gadget.conf"
for tty in ttyS0 ttyGS0; do
	grep -Eq '^ExecStart=.*--long-hostname 1500000 ' "$root/usr/lib/systemd/system/serial-getty@$tty.service"
	grep -Fq "KERNEL==\"$tty\"" "$root/etc/udev/rules.d/99-armbian-serial-getty.rules"
done
echo 'BoardA serial getty config OK: ttyS0 and ttyGS0 at 1500000 baud'
grep -q '^BOARD=.*rk3506b-boarda' "$root/etc/armbian-release"
board_name=EasyEDA-RK3506B-GPT6.3
grep -Fxq "BOARD_NAME=\"$board_name\"" "$root/etc/armbian-release"
grep -Fxq "$board_name" "$root/etc/hostname"
awk -v host="$board_name" '$1 == "127.0.1.1" && $2 == host { found = 1 } END { exit !found }' "$root/etc/hosts"
for rc in etc/bash.bashrc etc/skel/.bashrc root/.bashrc; do
	grep -Fq '\u@\H' "$root/$rc"
done
echo "Board name, hostname and Bash prompt OK: $board_name"
# Smoke-test the actual ARM userspace with binfmt_misc, without starting services.
# shellcheck disable=SC2016
chroot "$root" /bin/sh -ec '
	test "$(dpkg --print-architecture)" = armhf
	test -x /sbin/init
	test -x /usr/sbin/wpa_supplicant
	test -x /usr/sbin/iw
	/usr/lib/systemd/systemd --version
	printf "BoardA Armbian armhf userspace OK\n"
'
initrd=("$boot"/initrd.img-*)
python3 "$project/scripts/qemu-smoke.py" "$img" "$boot/zImage" "${initrd[0]}" "$uuid"
if [[ -n ${2:-} ]]; then
	# Export the exact files that passed verification, including the eMMC boot area.
	uboot="$root/usr/lib/linux-u-boot-vendor-rk3506b-boarda/u-boot-rockchip.bin"
	cmp -n "$(stat -c %s "$uboot")" "$img" "$uboot" 32768 0
	install -m644 "$uboot" "$boot/dtb/rk3506b-boarda.dtb" "$wifi" "$2/"
	install -m644 "$boot/zImage" "$2/zImage"
	{
		grep -E '^(BOARD|BOARD_NAME|BOARDFAMILY|BUILD_REPOSITORY_COMMIT|BOOT_SOC)=' "$root/etc/armbian-release"
		echo "HOSTNAME=$(cat "$root/etc/hostname")"
		grep '^PRETTY_NAME=' "$root/etc/os-release"
		echo "KERNEL=$(basename "${config[0]}" | sed 's/^config-//')"
		echo "IMAGE_SHA256=$(sha256sum "$img" | cut -d' ' -f1)"
	} > "$2/build-info.txt"
fi
