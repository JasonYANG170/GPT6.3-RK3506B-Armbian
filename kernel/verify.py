#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check the installed BoardA Linux DT, kernel options and USB Wi-Fi driver."""

import argparse
from pathlib import Path
import subprocess
import tempfile


def expect(actual, wanted, what):
    if actual != wanted:
        raise ValueError(f"{what}: expected {wanted!r}, found {actual!r}")


def check_dtb(dtb):
    def prop(node, name, fmt="s"):
        return subprocess.check_output(
            ["fdtget", "-t", fmt, dtb, node, name], text=True
        ).strip()

    def numbers(node, name):
        return [int(value) for value in prop(node, name, "u").split()]

    def check_bus(alias, node, groups, pins):
        expect(prop("/aliases", alias), node, alias)
        expect(prop(node, "status"), "okay", node)
        selectors, actual = [], []
        for group in groups:
            path = f"/pinctrl/{group}"
            selectors.extend(numbers(path, "phandle"))
            cells = numbers(path, "rockchip,pins")
            # The fourth cell of each tuple is a generated pad config handle.
            for bank, pin, mux, _ in zip(*[iter(cells)] * 4, strict=True):
                actual.append((bank, pin, mux))
        expect(sorted(numbers(node, "pinctrl-0")), sorted(selectors), alias + " pinctrl")
        expect(sorted(actual), sorted(pins), alias + " mux")

    expect(prop("/", "model"), "EasyEDA-RK3506B-GPT6.3", "board name")
    expect(prop("/", "compatible"), "rockchip,rk3506b-boarda rockchip,rk3506", "board")
    expect(prop("/chosen", "stdout-path"), "serial0:1500000n8", "console")
    check_bus("serial0", "/serial@ff0a0000", ["uart0/uart0-xfer-pins"],
              [(0, 22, 1), (0, 23, 1)])
    check_bus("serial5", "/serial@ff4e0000", ["uart5/uart5m1-xfer-pins"],
              [(1, 26, 6), (1, 27, 6)])
    check_bus("i2c0", "/i2c@ff040000", ["rm_io24/rm-io24-i2c0-sda", "rm_io25/rm-io25-i2c0-scl"],
              [(1, 9, 31), (1, 10, 30)])
    check_bus("i2c2", "/i2c@ff060000", ["rm_io0/rm-io0-i2c2-sda", "rm_io1/rm-io1-i2c2-scl"],
              [(0, 0, 35), (0, 1, 34)])
    check_bus("spi0", "/spi@ff120000", [f"spi0/spi0-{s}-pins" for s in ("clk", "csn0", "csn1")],
              [(0, n, 2) for n in range(15, 20)])

    cma = "/reserved-memory/linux,cma"
    expect(prop(cma, "compatible"), "shared-dma-pool", "CMA binding")
    expect(prop(cma, "linux,cma-default"), "", "default CMA")
    expect(prop(cma, "reusable"), "", "reusable CMA")
    expect(numbers(cma, "size"), [16 * 1024 * 1024], "CMA size")

    mmc = "/mmc@ff480000"
    check_bus("mmc0", mmc, [f"sdmmc/sdmmc-{s}-pins" for s in ("clk", "cmd", "bus4")],
              [(3, n, 1) for n in range(6)])
    expect(numbers(mmc, "bus-width"), [4], "eMMC bus")
    expect(numbers(mmc, "max-frequency"), [52000000], "eMMC clock limit")
    for flag in ("non-removable", "no-sd", "no-sdio", "no-1-8-v", "cap-mmc-highspeed"):
        expect(prop(mmc, flag), "", flag)
    for supply in ("vmmc-supply", "vqmmc-supply"):
        expect(numbers(mmc, supply), numbers("/regulator-3v3", "phandle"), supply)
    for rail, uv in (("3v3", 3300000), ("cpu", 954000)):
        for bound in ("min", "max"):
            expect(numbers(f"/regulator-{rail}", f"regulator-{bound}-microvolt"), [uv], rail)
    for hz in (1296000000, 1416000000, 1512000000, 1608000000):
        expect(prop(f"/cpu0-opp-table/opp-{hz}", "status"), "disabled", f"OPP {hz}")

    phy = "/usb2-phy@ff2b0000"
    expect(prop(phy, "status"), "okay", phy)
    for node, role, port in (("/usb@ff740000", "peripheral", "otg-port"),
                             ("/usb@ff780000", "host", "host-port")):
        expect(prop(node, "status"), "okay", node)
        expect(prop(node, "dr_mode"), role, node)
        expect(prop(f"{phy}/{port}", "status"), "okay", port)
        expect(numbers(node, "phys"), numbers(f"{phy}/{port}", "phandle"), node)


def check_config(config):
    opts = dict(line.split("=", 1) for line in config.read_text().splitlines()
                if line.startswith("CONFIG_"))
    for key in ("CPU_RK3506", "CMA", "DMA_CMA", "ARM_PSCI", "BLK_DEV_INITRD", "RD_GZIP", "EFI_PARTITION",
                "MMC", "MMC_BLOCK", "MMC_DW", "MMC_DW_ROCKCHIP", "EXT4_FS",
                "SERIAL_8250_CONSOLE", "SERIAL_8250_DW", "USB_DWC2_DUAL_ROLE"):
        expect(opts.get("CONFIG_" + key), "y", key)
    for key in ("USB_G_SERIAL", "RTL8XXXU", "AUTOFS_FS"):
        expect(opts.get("CONFIG_" + key), "m", key)
    for key in ("USB_DWC2", "PHY_ROCKCHIP_INNO_USB2", "CFG80211", "MAC80211"):
        if opts.get("CONFIG_" + key) not in ("y", "m"):
            raise ValueError(f"{key} is disabled")
    expect(opts.get("CONFIG_FIQ_DEBUGGER", "n"), "n", "FIQ debugger")


def check_wifi(wifi):
    # kmod builds differ in compression support, especially for gzip.
    formats = {".gz": "gzip", ".xz": "xz", ".zst": "zstd"}
    with tempfile.TemporaryDirectory() as tmp:
        module = wifi.resolve(strict=True)
        if wifi.suffix in formats:
            module = Path(tmp, "rtl8xxxu.ko")
            with module.open("wb") as out:
                subprocess.run([formats[wifi.suffix], "-dc", wifi], stdout=out, check=True)
        aliases = subprocess.check_output(["modinfo", "-F", "alias", module], text=True)
        firmware = subprocess.check_output(["modinfo", "-F", "firmware", module], text=True)
        if "usb:v0BDApF179" not in aliases or "rtlwifi/rtl8188fufw.bin" not in firmware.splitlines():
            raise ValueError("rtl8xxxu is missing RTL8188FU support")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dtb", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--wifi", type=Path)
    args = parser.parse_args()
    check_dtb(args.dtb)
    if args.config:
        check_config(args.config)
    if args.wifi:
        check_wifi(args.wifi)
    print("BoardA Linux checks passed")
