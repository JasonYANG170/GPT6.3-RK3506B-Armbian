[简体中文](README_zh.md) | [English](README.md)

# GPT6.3-RK3506B-Armbian

Armbian Minimal for **EasyEDA-RK3506B-GPT6.3**.

## Device Info

- **Board name and default hostname** · `EasyEDA-RK3506B-GPT6.3`
- **SoC** · Rockchip RK3506B, triple-core Cortex-A7, 32-bit armhf
- **RAM** · 512 MiB DDR3L at 750 MHz (1500 MT/s)
- **Storage** · 8 GB eMMC, 4-bit bus
- **OS** · Debian 13 Trixie with vendor Linux 6.1.172
- **Bootloader** · U-Boot v2026.07
- **DTB** · `rk3506b-boarda.dtb`
- **Wi-Fi** · BL-M8188FU3(VC), USB, 2.4 GHz, `rtl8xxxu`
- **Serial** · 1500000 baud, 8N1, no flow control. J2 UART0 uses 3.3 V TTL. J1 provides USB serial after Linux starts.

The image limits the CPU to 1.2 GHz for initial testing. Hardware validation is pending. See the [flashing guide](docs/guide.md) and [pinout](docs/hardware.md) in Chinese.

## Build

### GitHub Actions

Push to `main` or run [**Build Armbian**](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/actions/workflows/build.yml) in Actions. After verification, [Releases](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/releases) provides the disk image, USB loader, `SHA256SUMS` and `extras.zip` with components, licenses and test reports.

### Local Build

Use Ubuntu 26.04 x86-64 or WSL2 with loop devices and sudo. Keep the checkout on a Linux filesystem.

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates device-tree-compiler u-boot-tools \
  fdisk kmod xz-utils zstd qemu-user-binfmt qemu-system-arm
sudo bash scripts/build.sh
```

Find the artifacts in `output/`. Run `sha256sum -c SHA256SUMS` there to verify them.
