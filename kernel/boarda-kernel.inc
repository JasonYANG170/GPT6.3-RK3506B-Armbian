#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Sourced by the BoardA Armbian board configuration.

# Avoid fetching the full vendor history into a shallow kernel cache.
function kernel_pre_prepare_git__rk3506b_boarda() {
	[[ ${OFFLINE_WORK:-no} != yes && $KERNELBRANCH == commit:* ]] || return 0
	local rev="${KERNELBRANCH#commit:}"
	local repo="${kernel_git_bare_tree:?}"
	[[ $repo == */shallow-kernel-* ]] || return 0
	git -C "$repo" cat-file -e "$rev^{commit}" 2> /dev/null && return 0
	improved_git -C "$repo" -c http.lowSpeedLimit=1 -c http.lowSpeedTime=300 \
		fetch --depth=1 --no-tags --no-recurse-submodules "$KERNELSOURCE" "$rev"
}

function custom_kernel_config__boarda() {
	# Armbian invokes this twice, first to compute the package cache key.
	local wifi="${SRC}/userpatches/boarda-kernel/rtl8xxxu"
	kernel_config_modifying_hashes+=("boarda_rtl8xxxu=$(<"$wifi/REVISION")")
	opts_y+=(WLAN_VENDOR_REALTEK USB_DWC2_DUAL_ROLE USB_CONFIGFS_ACM USB_CONFIGFS_ECM
		USB_CONFIGFS_RNDIS RD_GZIP RD_ZSTD RD_XZ RD_LZ4)
	# Exercise this same zImage and root filesystem on QEMU's ARM virt board.
	opts_y+=(ARCH_VIRT SERIAL_AMBA_PL011 SERIAL_AMBA_PL011_CONSOLE VIRTIO_MENU VIRTIO_BLK VIRTIO_MMIO)
	opts_m+=(CFG80211 MAC80211 RTL8XXXU USB_G_SERIAL AUTOFS_FS)
	opts_n+=(FIQ_DEBUGGER)

	[[ -f .config ]] || return 0
	# Keep the kernel's Kconfig symbol and module name. Never run DKMS on target.
	local driver="drivers/net/wireless/realtek/rtl8xxxu"
	run_host_command_logged cp "$wifi"/rtl8xxxu*.c "$wifi"/rtl8xxxu*.h "$driver/"
	cat > "$driver/Makefile" <<-'KBUILD'
		# SPDX-License-Identifier: GPL-2.0-only
		obj-$(CONFIG_RTL8XXXU) += rtl8xxxu.o
		rtl8xxxu-y := rtl8xxxu_core.o rtl8xxxu_8192e.o rtl8xxxu_8723b.o \
			rtl8xxxu_8723a.o rtl8xxxu_8192c.o rtl8xxxu_8188f.o \
			rtl8xxxu_8188e.o rtl8xxxu_8710b.o rtl8xxxu_8192f.o
	KBUILD
}

function post_family_tweaks_bsp__boarda_wifi() {
	# The updates path is searched before /lib/firmware and avoids a conflict
	# with a distro firmware-realtek package owning the same filename.
	: "${destination:?Expected an Armbian BSP package directory}"
	local fw="${SRC}/userpatches/boarda-kernel/rtl8xxxu/firmware"
	run_host_command_logged install -Dm644 "$fw/rtl8188fufw.bin" \
		"${destination}/usr/lib/firmware/updates/rtlwifi/rtl8188fufw.bin"
	run_host_command_logged install -Dm644 "$fw/LICENCE.rtlwifi_firmware.txt" \
		"${destination}/usr/share/doc/rk3506b-boarda/LICENCE.rtlwifi_firmware.txt"
}
