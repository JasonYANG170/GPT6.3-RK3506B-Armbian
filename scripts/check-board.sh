#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Run on BoardA after first login. Read-only, no active network scan.
set -eu
errors=0
check() {
	label=$1
	shift
	if "$@"; then
		printf 'OK    %s\n' "$label"
	else
		printf 'FAIL  %s\n' "$label"
		errors=$((errors+1))
	fi
}

uname -a
model=$(tr -d '\000' < /proc/device-tree/model)
check 'BoardA device tree' test "$model" = EasyEDA-RK3506B-GPT6.3
check 'Hostname matches board name' test "$(uname -n)" = "$model"
check '3 online CPU cores' test "$(getconf _NPROCESSORS_ONLN)" -eq 3
# shellcheck disable=SC2016
check 'RAM consistent with 512 MiB' awk '/^MemTotal:/ { ok=($2>393216 && $2<=524288) } END { exit !ok }' /proc/meminfo
check 'Root on eMMC' test "$(findmnt -n -o SOURCE /)" = /dev/mmcblk0p1
check 'Root mounted read-write' findmnt -n -O rw -T /
check 'UART0 console' grep -Eq '(^| )console=ttyS0,1500000n8( |$)' /proc/cmdline
check 'UART0 line speed' test "$(stty -F /dev/ttyS0 speed)" = 1500000
for dev in ttyS0 ttyS5 ttyGS0 i2c-0 i2c-2; do
	check "/dev/$dev" test -c "/dev/$dev"
done
check 'SPI0 controller' test -d /sys/class/spi_master/spi0
check 'RTL8188FU USB enumeration' lsusb -d 0bda:f179
check 'rtl8xxxu driver' test -d /sys/module/rtl8xxxu
check 'Wireless interface' sh -c 'iw dev | grep -q "Interface "'
lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT
iw dev
printf 'Failed checks: %d\n' "$errors"
test "$errors" -eq 0
