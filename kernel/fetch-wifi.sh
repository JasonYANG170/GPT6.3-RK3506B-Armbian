#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# The 6.1 vendor tree predates RTL8188FU support in mainline rtl8xxxu.
set -euo pipefail

dest=${1:?Usage: fetch-wifi.sh OUTPUT_DIRECTORY}
rev=b6411d673759740b5cf94f150937383dc2efeda6
sha=44521ea11ac1996a15486be89e7ef4c6b55c60f631e20b633c26ab93ac494740
archive=$(mktemp)
trap 'rm -f -- "$archive"' EXIT
curl --fail --silent --show-error --location --retry 4 --connect-timeout 30 \
	"https://codeload.github.com/lwfinger/rtl8xxxu/tar.gz/$rev" -o "$archive"
printf '%s  %s\n' "$sha" "$archive" | sha256sum --check -
mkdir -p "$dest"
tar -xzf "$archive" --no-same-owner --strip-components=1 -C "$dest" \
	--wildcards "rtl8xxxu-$rev/rtl8xxxu*.c" "rtl8xxxu-$rev/rtl8xxxu*.h" \
	"rtl8xxxu-$rev/firmware/rtl8188fufw.bin" "rtl8xxxu-$rev/firmware/LICENCE.rtlwifi_firmware.txt"
printf '%s\n' "$rev" > "$dest/REVISION"
