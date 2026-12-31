# SPDX-License-Identifier: GPL-2.0-only
# BoardA has one eMMC. Armbian installs boot.scr in /boot on GPT partition 1.
setenv devtype mmc
setenv devnum 0
setenv prefix /boot/
setenv load_addr 0x02000000
setenv ramdisk_addr_r 0x02800000
setenv rootdev /dev/mmcblk0p1
setenv rootfstype ext4
setenv verbosity 6
setenv fdtfile rk3506b-boarda.dtb
if load mmc 0:1 ${load_addr} /boot/armbianEnv.txt; then
	env import -t ${load_addr} ${filesize}
fi
setenv consoleargs console=ttyS0,1500000n8
if test "${earlycon}" = "on"; then
	setenv consoleargs "earlycon=uart8250,mmio32,0xff0a0000 ${consoleargs}"
fi
setenv bootargs "root=${rootdev} rootwait rootfstype=${rootfstype} ${consoleargs} loglevel=${verbosity} ${extraargs} ${extraboardargs}"
echo "BoardA: ${fdtfile} root=${rootdev}"
if load mmc 0:1 ${kernel_addr_r} /boot/zImage && load mmc 0:1 ${ramdisk_addr_r} /boot/uInitrd && load mmc 0:1 ${fdt_addr_r} /boot/dtb/${fdtfile}; then
	bootz ${kernel_addr_r} ${ramdisk_addr_r} ${fdt_addr_r}
fi
echo "BoardA: boot failed. Check mmc 0:1 /boot and armbianEnv.txt."
false
