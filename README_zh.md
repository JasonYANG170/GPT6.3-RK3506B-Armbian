[简体中文](README_zh.md) | [English](README.md)

# GPT6.3-RK3506B-Armbian

适用于 **EasyEDA-RK3506B-GPT6.3** 的 Armbian Minimal 镜像。

## 设备信息

- **板名和默认主机名** · `EasyEDA-RK3506B-GPT6.3`
- **SoC** · Rockchip RK3506B，三核 Cortex-A7，32 位 armhf
- **内存** · 512 MiB DDR3L，750 MHz（1500 MT/s）
- **存储** · 8 GB eMMC，4 位总线
- **系统** · Debian 13 Trixie，vendor Linux 6.1.172
- **引导** · U-Boot v2026.07
- **设备树** · `rk3506b-boarda.dtb`
- **Wi-Fi** · BL-M8188FU3(VC)，USB 接口，2.4 GHz，`rtl8xxxu` 驱动
- **串口** · 1500000，8N1，无流控。J2 为 3.3 V TTL 调试串口，J1 在 Linux 启动后提供 USB 串口。

首次调试将 CPU 上限设为 1.2 GHz。实机启动和外设仍待验证。详见[烧录与联网指南](docs/guide.md)和[硬件接线表](docs/hardware.md)。

## 构建

### GitHub Actions

推送到 `main` 或在 Actions 页面手动运行 [**Build Armbian**](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/actions/workflows/build.yml)。验证通过后，[Releases](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/releases) 提供整盘镜像、USB Loader、`SHA256SUMS` 和包含组件、许可证及验证记录的 `extras.zip`。

### 本地构建

使用 Ubuntu 26.04 x86-64 或具备 loop 设备和 sudo 的 WSL2。将源码放在 Linux 文件系统中。

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates device-tree-compiler u-boot-tools \
  fdisk kmod xz-utils zstd qemu-user-binfmt qemu-system-arm
sudo bash scripts/build.sh
```

产物位于 `output/`，进入该目录后执行 `sha256sum -c SHA256SUMS` 校验。
