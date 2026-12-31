# EasyEDA-RK3506B-GPT6.3, 512 MiB DDR3L, 8 GB eMMC, USB RTL8188FU
BOARD_NAME="EasyEDA-RK3506B-GPT6.3"
BOARD_VENDOR="generic"
BOARDFAMILY="rockchip"
BOARD_MAINTAINER="JasonYANG170"
INTRODUCED="2026"
BOOT_SOC="rk3506b"
BOOTCONFIG="boarda-rk3506b_defconfig"
BOOT_SCENARIO="spl-blobs"
BOOT_FDT_FILE="rk3506b-boarda.dtb"
IMAGE_PARTITION_TABLE="gpt"
KERNEL_TARGET="vendor"
KERNEL_TEST_TARGET="vendor"
DESKTOP_SUPPORT="no"
SERIALCON="ttyS0:1500000,ttyGS0:1500000"
PACKAGE_LIST_BOARD="wpasupplicant iw rfkill wireless-regdb usbutils i2c-tools"

source "${SRC}/userpatches/boarda-kernel/boarda-kernel.inc"

function post_family_config__boarda() {
	declare -g HOST="$BOARD_NAME"
	declare -g KERNELBRANCH="commit:6e485b9e802740573c04ebeece9c7a37bc8af940"
	declare -g BOOTBRANCH="commit:ece349ade2973e220f524ce59e59711cc919263f"
	declare -g CPUMAX="1200000"
}

function post_customize_image__boarda_prompt() {
	# Bash \h omits the .3 suffix. Use \H for root, new users and interactive shells.
	local root="${SDCARD:?Expected a mounted Armbian root filesystem}"
	sed -i '/PS1=/s/\\h/\\H/g' "$root/etc/bash.bashrc" "$root/etc/skel/.bashrc" "$root/root/.bashrc"
	# Pin both consoles to a single rate rather than keeping an inherited speed.
	sed -Ei '/^ExecStart=/s/--keep-baud [0-9,]+/--long-hostname 1500000/' \
		"$root/usr/lib/systemd/system/serial-getty@"{ttyS0,ttyGS0}.service
	# Armbian uses a separate agetty command while the first-login wizard is active.
	sed -i -e '/^set -- /s/--autologin root "/--autologin root 1500000 "/' \
		-e '/^exec \/sbin\/agetty / { /--long-hostname/!s/agetty /agetty --long-hostname /; }' \
		"$root/usr/lib/armbian/armbian-autologin-agetty"
}

function post_family_tweaks_bsp__boarda_serial() {
	# Let udev start the USB getty when g_serial creates ttyGS0.
	: "${destination:?Expected an Armbian BSP package directory}"
	mkdir -p "${destination}/etc/modules-load.d"
	printf '%s\n' g_serial > "${destination}/etc/modules-load.d/boarda-usb.conf"
	# Keep systemd from waiting for DTR while holding the console lock.
	local dropin="${destination}/etc/systemd/system/serial-getty@ttyGS0.service.d"
	mkdir -p "$dropin"
	cat > "$dropin/10-gadget.conf" <<-'UNIT'
		[Service]
		TTYPath=
		TTYReset=no
		TTYVHangup=no
		StandardInput=null
		StandardOutput=journal
		StandardError=journal
		ExecStart=
		ExecStart=-/sbin/agetty -o '-p -- \u' --long-hostname --local-line 1500000 ttyGS0 $TERM
	UNIT
}
