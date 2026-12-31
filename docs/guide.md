[返回项目主页](../README_zh.md) | [硬件与验证](hardware.md)

# RK3506B-BoardA 烧录与构建指南

针对嘉立创 EDA 工程 **RK3506B-BoardA** 的独立板级适配。使用 [Armbian 社区构建框架](https://github.com/armbian/build/tree/97f46866ed8c651c859f8225ff16c9c6c272fdc4) 的 `rockchip` 家族和 `vendor` 分支。生成 Debian 13 Trixie armhf Minimal 镜像，适合 512 MiB 内存和 8 GB eMMC。这是社区适配版本。

**首次上板请保留 UART0 日志。** 自动检查覆盖镜像结构、引导数据和 QEMU 启动。DDR 训练、BootROM、eMMC 信号质量、板载 USB 和 Wi-Fi 还需在实物上确认。

## 烧录 eMMC

1. 打开 [Releases](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/releases)，将同一次发布的所有构建产物下载到空目录。进入含 `SHA256SUMS` 的目录，本地构建则进入 `output/`。核验后把 `.img.xz` 解压成原始 `.img`。Windows 可用 7-Zip。Linux 可执行下面的命令。

   ```sh
   sha256sum -c SHA256SUMS
   xz -dk Armbian-*.img.xz
   ```

2. 用 **3.3 V TTL** 串口接 J2。板上 8 脚 TX 接适配器 RX，10 脚 RX 接适配器 TX，6 脚接 GND。不要连接适配器电源脚。打开 **1500000 8N1，无流控**。从 DDR 初始化到 Linux 登录均使用该速率。启动日志应显示 `DDR3, 750MHz` 和 `Size=512MB`。
3. 按住 **SW2**，用带数据线的 USB-C 接入 J1 上电，或按一下 SW1 复位。在主机枚举出 Rockchip Maskrom 设备后松开 SW2。SW3 接 RECOVERY。正常启动时松开全部按键。
4. **写入会覆盖 eMMC 上的原有分区和数据。请先备份并核对目标设备。** 主机只连接这一块 Rockchip 板。不要把 Loader 当作磁盘镜像写入。

### Windows

使用带 Rockusb 驱动的 RKDevTool，在“下载镜像”页选择随包的 `rk3506_loader_v1.09.112.bin` 作为 Loader，原始 `.img` 作为整盘镜像，起始扇区为 **0**。取消其他分区镜像，选择按地址写入。确认目标是板载 eMMC 后执行。写完释放 SW2 再复位。

### Linux

使用 [Rockchip 版 rkdeveloptool](https://github.com/rockchip-linux/rkdeveloptool/blob/master/Readme.txt) 的短命令。确认 `ld` 只列出目标设备，`rfi` 读到约 8 GB 的 eMMC 后再写入。不同分支的命令名可能不同。

```sh
sudo rkdeveloptool ld
sudo rkdeveloptool db rk3506_loader_v1.09.112.bin
sudo rkdeveloptool rfi
```

```sh
sudo rkdeveloptool wl 0 Armbian-*.img && sudo rkdeveloptool rd
```

运行写入命令前，确认当前目录只有一个匹配 `Armbian-*.img` 的镜像。

## 首次启动和联网

- 板名和默认主机名均为 `EasyEDA-RK3506B-GPT6.3`。在 Bash 中用 `hostname` 和 `cat /proc/device-tree/model; echo` 核对。默认提示符显示完整主机名，包含结尾的 `.3`。
- UART0 可观察 SPL、U-Boot、Linux 和登录提示。Linux 加载 `g_serial` 后，J1 还会提供 USB CDC ACM 登录串口，终端同样设为 1500000 8N1。USB 串口的波特率是终端设置，实际传输使用 USB 协议。
- 等待文件系统扩展。按提示回车并设置 root 密码和普通用户。若出现手动登录提示，Armbian 默认首次凭据为 `root` / `1234`，请立即更改。参见 [Armbian 首次登录](https://docs.armbian.com/getting-started/first-boot-and-login/)。
- 使用 `lsusb`、`iw dev` 和 `rfkill list` 确认无线设备。预期 ID 为 `0bda:f179`，驱动为 `rtl8xxxu`。模块批次可能有差异。镜像未预置无线凭据。
- 使用 2.4 GHz 网络。最小系统使用 Netplan 与 systemd-networkd。若首次向导未完成联网，在板上用 `sudoedit /etc/netplan/30-wifi.yaml` 填写以下内容，将 `wlan0` 换成 `iw dev` 显示的接口。

```yaml
network:
  version: 2
  renderer: networkd
  wifis:
    wlan0:
      optional: true
      dhcp4: true
      access-points:
        "你的网络名":
          password: "你的无线密码"
```

```sh
sudo chmod 600 /etc/netplan/30-wifi.yaml
sudo netplan generate && sudo netplan apply
ip -br addr
```

把 [check-board.sh](../scripts/check-board.sh) 复制到板上，运行 `sudo sh check-board.sh`。脚本只读检查板型、核心数、内存、根分区、串口、I²C、SPI 和无线枚举。另请实测冷启动、断电后重启、文件写入以及 Wi-Fi 关联。排查步骤见 [硬件与验证](hardware.md)。

## 本地构建

推荐使用独立的 Ubuntu 26.04 x86-64 或 Debian 13 Linux 构建环境。预留 30 GiB 可用磁盘空间，建议 8 GiB 以上内存。构建框架会安装主机依赖、注册跨架构执行环境并使用 loop 设备。需要能访问 GitHub、GHCR 和 Debian 软件源。

```bash
sudo apt-get update
sudo apt-get install -y git curl ca-certificates device-tree-compiler u-boot-tools \
  fdisk kmod xz-utils zstd qemu-user-binfmt qemu-system-arm
sudo env BOARDA_WORK="$HOME/boarda-build" bash scripts/build.sh
```

在 WSL2 中从仓库根目录运行。将 `BOARDA_WORK` 设在有空间的 Linux 文件系统上，例如上例的家目录。此目录专用于本项目。不要将 Armbian 工作树放在 Windows 的 `/mnt/c`、`/mnt/d` 等共享文件系统上。

- `bash scripts/build.sh config` 也需以相同的 sudo 和环境变量运行，只解析板型配置并输出 JSON。
- `$BOARDA_WORK/framework/output/images/` 保留原始磁盘镜像。项目 `output/` 存放通过检查的压缩镜像、Loader、引导文件、设备树、验证记录、许可证和 SHA-256 清单。
- 在同一 Linux 构建主机上重新验证可信的原始镜像，执行 `sudo bash scripts/verify-image.sh /path/to/boarda.img`。脚本以只读方式挂载文件系统，并用 QEMU 临时快照启动。

## GitHub Actions

推送到 `main` 或在 [Actions](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/actions/workflows/build.yml) 页面手动运行 **Build Armbian**。[工作流](../.github/workflows/build.yml) 在 Ubuntu 26.04 上构建并验证镜像。通过后自动发布到 [Releases](https://github.com/JasonYANG170/GPT6.3-RK3506B-Armbian/releases)。

- 烧录时使用 `Armbian-*.img.xz` 解压出的整盘镜像和 `rk3506_loader_v1.09.112.bin`。整盘镜像已包含 U-Boot 与设备树，无需另行写入 `u-boot-rockchip.bin` 和 `rk3506b-boarda.dtb`。
- `extras.zip` 包含引导文件、内核、设备树、无线模块、`check-board.sh`、许可证及构建记录。`build-info.txt` 记录构建版本，`image-verification.txt` 记录镜像检查和 QEMU 启动结果。请保留同次发布的许可证和 `SHA256SUMS`。
