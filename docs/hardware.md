# EasyEDA-RK3506B-GPT6.3 接线、引导与验收

适用对象为嘉立创 EDA 中的 `RK3506B-BoardA`。以下连接来自原理图网表。未修改工程，也未把原始网表纳入仓库。焊接选件、器件批次和 PCB 实际连通性仍需核对实物。

系统板名、设备树型号和默认主机名为 `EasyEDA-RK3506B-GPT6.3`。构建时仍使用板型 ID `rk3506b-boarda` 和设备树文件 `rk3506b-boarda.dtb`。

## 引导相关电路

| 硬件 | 网表依据 | 软件设置 |
| --- | --- | --- |
| U1、Y1 | RK3506B、24 MHz 晶振 | 3 × Cortex-A7，armhf |
| U2 | MT41K256M16HA-125:E，DDR3L ×16 | 512 MiB，Rockchip DDR v1.09，由 U-Boot 传递实际容量 |
| U3 | KLM8G1GETF-B041，CLK/CMD/DAT0…3 接 GPIO3_A0…A5 | eMMC 4 位、最高 52 MHz，固定 3.3 V，不切换到 1.8 V |
| U5 | TPS62822，R102/R103 为 59 kΩ / 100 kΩ | 按约 0.954 V 固定 CPU 电压建模，Linux 最高 1.2 GHz，保留温控 |
| J1 | USB0 接 Type-C，两路 CC 均下拉 | USB0 设备模式，Maskrom 下载和 Linux 串口 |
| U4、U11 | BL-M8188FU3(VC) 接 USB1，R508 上拉 WIFI_EN | USB1 主机模式，不分配电源 GPIO。回移植 rtl8xxxu 和 RTL8188FU 固件 |
| SW1、SW2、SW3 | MR_N、SARADC0、SARADC1 | 复位、BOOT_SEL、RECOVERY。SW3 保留 ADC 输入，未承诺恢复菜单 |
| D6 | 通过 R605 连接 5 V | 仅指示供电，不代表系统启动完成 |

BOOT_SEL 的 R410/R411 为 10 kΩ / 12 kΩ，按 1.8 V 参考电压估算约 0.982 V，10 位 ADC 约为 558。对应 [RK3506 启动配置表的 LEVEL6](https://img03.71360.com/w3/3xpdwd/20250415/41b22b5dfafab44b5198de7875349cab.pdf#page=13)，优先从 SDMMC 上的 eMMC 启动。SW2 按下时经 100 Ω 下拉，选 USB Maskrom。参阅 [Rockchip RK3506 TRM 第 1 部分](https://rockchip.fr/Rockchip%20RK3506%20TRM%20V1.1%20Part1.pdf#page=18)。

## J2 扩展排针

针号按原理图 J2 定义，GPIO 为 3.3 V 域。不要参照其他 40 针板卡的复用表接线。

| J2 针号 | 信号 | Linux |
| --- | --- | --- |
| 8 / 10 | UART0 TX / RX，GPIO0_C6 / C7 | ttyS0，1500000 8N1 调试控制台 |
| 36 / 37 | UART5 TX / RX，GPIO1_D2 / D3 | ttyS5，M1 复用 |
| 3 / 5 | SDA / SCL，GPIO0_A0 / A1 | i2c-2，100 kHz |
| 27 / 28 | ID_SD / ID_SC，GPIO1_B1 / B2 | i2c-0，100 kHz |
| 19 / 21 / 23 | MOSI / MISO / CLK | SPI0 |
| 24 / 26 | CS0 / CS1 | SPI0，未绑定具体从设备，不会自动出现 spidev |
| 12 / 16 / 35 / 38 / 40 | SCLK / MCLK / LRCK / SDI / SDO | 预留 SAI1，未配置外接 codec |
| 6 / 9 / 14 / 20 / 25 / 30 / 34 / 39 | GND | 信号地 |

没有给未接线的以太网、SD 卡槽、显示器、蓝牙或可控状态 LED 添加节点。

## 构建来源

项目以 `userpatches` 方式接入，使用 [Armbian RK3506 系列定义](https://github.com/armbian/build/blob/97f46866ed8c651c859f8225ff16c9c6c272fdc4/config/sources/families/rockchip.conf)。构建时从上游拉取源码，不将上游完整仓库和二进制包放进 Git。以下组件固定 Git 修订，发行版软件源和基础系统缓存仍会更新。

| 组件 | 版本或代码 |
| --- | --- |
| 框架 | [armbian/build · 97f4686](https://github.com/armbian/build/tree/97f46866ed8c651c859f8225ff16c9c6c272fdc4) |
| U-Boot | [v2026.07 · ece349a](https://github.com/u-boot/u-boot/tree/ece349ade2973e220f524ce59e59711cc919263f)，应用 Armbian 的 v2026.07-rk3506 补丁 |
| 内核 | [armbian/linux-rockchip · 6e485b9](https://github.com/armbian/linux-rockchip/tree/6e485b9e802740573c04ebeece9c7a37bc8af940)，6.1.172 |
| DDR、OP-TEE、USB Loader | [armbian/rkbin · 4c487a6](https://github.com/armbian/rkbin/tree/4c487a6693403c13d852281edd6a4b883185bebc/rk35)，DDR 750 MHz v1.09、TEE v2.50、Loader v1.09.112 |
| USB Wi-Fi | [lwfinger/rtl8xxxu · b6411d6](https://github.com/lwfinger/rtl8xxxu/tree/b6411d673759740b5cf94f150937383dc2efeda6)，下载后核对 SHA-256 |

保留 Rockchip 和 Realtek 的原始许可证文本。固件与开源源码使用各自的许可。更新内核时务必同时更新配套模块、DTB 和 initramfs，重跑验证。通用 `linux-image-vendor-rockchip` 软件包不保证带有 BoardA 设备树和 Wi-Fi 回移植。

## 自动检查与实机排错

1. `bootloader/verify.py` 检查 LBA 64 的 RKNS、DDR/SPL 数据、LBA 16384 的 FIT、OP-TEE、U-Boot 设备树和默认启动命令。根分区从 LBA 32768 开始。
2. `scripts/verify-image.sh` 检查 GPT，按 16 MiB 偏移只读挂载 ext4。它核对 zImage、boot.scr 和 uInitrd 的内容、根分区 UUID、Linux DTB、Wi-Fi 模块与固件及登录配置。通过 binfmt 执行 ARM 用户空间程序。
3. `scripts/qemu-smoke.py` 用交付镜像中的 zImage、initrd 和根文件系统启动三核 Cortex-A7 虚拟机。虚拟机用 virtio 磁盘和 PL011 串口，磁盘改动只写临时快照。该测试从 Linux 开始，不执行 BootROM、DDR 训练或 Rockchip U-Boot。QEMU 没有 Rockchip SiP 和专用外设，不能依据虚拟机日志判断这些硬件的状态。

| 实机现象 | 优先检查 |
| --- | --- |
| J1 不枚举 Maskrom | 换 USB 数据线，核对供电和 SW2，复位瞬间测 BOOT_SEL 是否接近 0 V |
| Loader 下载后找不到 eMMC | 暂停写盘，检查 1.35 V DDR 供电、3.3 V VCCQ、U3 时钟和复位。保存 UART0 最早输出 |
| UART 有 SPL，无法加载内核 | 中断自动启动，依次执行 `mmc list`、`mmc dev 0`、`part list mmc 0`、`ls mmc 0:1 /boot/` |
| 停在等待根分区 | 核对 `mmcblk0p1`、`/boot/armbianEnv.txt` 的 rootdev、`/etc/fstab` 与实际文件系统 UUID |
| UART 正常，USB 无串口 | 检查 `ls /sys/class/udc`、`lsmod`、`systemctl status serial-getty@ttyGS0` 和主机 CDC ACM 驱动 |
| 没有无线接口 | 核对 U4 供电与实际 USB ID，运行 `lsusb`、`dmesg \| grep -Ei 'usb\|rtl\|firmware'`、`iw dev`，确认固件加载和天线 |
