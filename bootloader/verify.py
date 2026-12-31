#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Inspect BoardA's boot area in a raw Armbian image. Requires fdtget."""

import argparse
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import tempfile


IDB = 64 * 512
FIT = 0x4000 * 512  # CONFIG_SYS_MMCSD_RAW_MODE_U_BOOT_SECTOR
RESERVED = 16 * 1024 * 1024
FDT_MAGIC = bytes.fromhex("d00dfeed")
# Armbian rkbin: rk3506_ddr_750MHz_v1.09.bin and rk3506_tee_v2.50.bin.
DDR_BYTES = 19385  # rkbin file length before mkimage adds sector padding
DDR_HASH = "95b37dbac6058f513923bbc4ea74c3b95521db6915c4230a7f74a3862b638240"
TEE_HASH = "25ecab701828b2c0381b026b3e3ab7b00a76114b92415208a1e8d3c8fbdb7065"


def require(valid, message):
    if not valid:
        raise ValueError(message)


def get(blob, node, prop, fmt="s"):
    result = subprocess.run(
        ["fdtget", "-t", fmt, blob, node, prop], capture_output=True, text=True
    )
    require(result.returncode == 0, f"{blob.name} {node}/{prop}: {result.stderr.strip()}")
    return result.stdout.strip()


def check_board(blob):
    mmc = "/soc/mmc@ff480000"
    uart = "/soc/serial@ff0a0000"
    require(get(blob, "/", "model") == "EasyEDA-RK3506B-GPT6.3", f"{blob.name}: wrong board name")
    require(get(blob, "/", "compatible").split() == ["rockchip,rk3506b-boarda", "rockchip,rk3506"],
            f"{blob.name}: wrong board")
    require(get(blob, "/aliases", "mmc0") == mmc and get(blob, mmc, "status") == "okay",
            f"{blob.name}: eMMC is not mmc0")
    require(get(blob, mmc, "bus-width", "u") == "4"
            and get(blob, mmc, "max-frequency", "u") == "52000000",
            f"{blob.name}: invalid eMMC bus")
    for flag in ("non-removable", "no-1-8-v", "cap-mmc-highspeed"):
        get(blob, mmc, flag)
    require(get(blob, "/aliases", "serial0") == uart and get(blob, uart, "status") == "okay"
            and get(blob, "/chosen", "stdout-path") == "serial0:1500000n8",
            f"{blob.name}: expected UART0 1500000 8N1")


def check_idb(data, tmp):
    # U-Boot tools/rkcommon.c, Rockchip header0_info_v2, units of 512 bytes.
    require(data[:4] == b"RKNS", "missing RKNS at LBA 64")
    require(struct.unpack_from("<II", data, 8) == (0x20180, 1), "unexpected RKNS layout")
    require(sha256(data[:1536]).digest() == data[1536:1568], "bad RKNS header hash")
    next_block = 4
    for i, name in enumerate(("DDR", "SPL")):
        entry = 120 + i * 88
        start, length = struct.unpack_from("<HH", data, entry)
        require(start == next_block and length > 0, f"invalid {name} placement")
        next_block = start + length
        require(next_block * 512 <= len(data), f"{name} overlaps FIT")
        contents = data[start * 512:next_block * 512]
        require(sha256(contents).digest() == data[entry + 24:entry + 56], f"bad {name} hash")
        if name == "DDR":
            require(sha256(contents[:DDR_BYTES]).hexdigest() == DDR_HASH,
                    "expected rk3506 DDR 750 MHz v1.09")
        else:
            # SPL contains an appended control DT followed by sector padding.
            offset = contents.rfind(FDT_MAGIC)
            require(offset > 0, "missing SPL control DT")
            dt = tmp / "spl.dtb"
            dt.write_bytes(contents[offset:])
            check_board(dt)
            require("/soc/mmc@ff480000" in get(dt, "/chosen", "u-boot,spl-boot-order").split(),
                    "eMMC missing from SPL boot order")


def check_fit(data, tmp):
    require(data[:4] == FDT_MAGIC, "missing U-Boot FIT at LBA 16384")
    size = struct.unpack_from(">I", data, 4)[0]
    require(40 <= size < len(data), "invalid FIT size")
    fit = tmp / "u-boot.itb"
    fit.write_bytes(data[:size])
    config = "/configurations/" + get(fit, "/configurations", "default")
    require(get(fit, config, "firmware") == "op-tee"
            and get(fit, config, "loadables") == "u-boot", "invalid OP-TEE handoff")
    fdt = get(fit, config, "fdt")
    require(fdt.startswith("fdt-"), "invalid FIT control DT reference")
    for name, address in (("op-tee", 0x1000), ("u-boot", 0x800000), (fdt, None)):
        node = "/images/" + name
        # External FIT data-offset is relative to the end of the padded header.
        start = size + int(get(fit, node, "data-offset", "u"))
        length = int(get(fit, node, "data-size", "u"))
        require(length and start + length <= len(data), f"invalid FIT range for {name}")
        contents = data[start:start + length]
        digest = sha256(contents).digest()
        expected = bytes(int(x, 16) for x in get(fit, node + "/hash", "value", "bx").split())
        require(get(fit, node + "/hash", "algo") == "sha256" and digest == expected,
                f"bad FIT hash for {name}")
        if address is not None:
            for prop in ("load", "entry"):
                require(int(get(fit, node, prop, "u")) == address, f"invalid {name} {prop}")
        if name == "op-tee":
            require(digest.hex() == TEE_HASH, "expected rk3506 OP-TEE v2.50")
        elif name == "u-boot":
            for setting in (b"bootcmd=bootflow scan -lb mmc0", b"baudrate=1500000",
                            b"fdtfile=rk3506b-boarda.dtb"):
                require(setting + b"\0" in contents, f"missing default {setting.decode()}")
        else:
            dt = tmp / "u-boot.dtb"
            dt.write_bytes(contents)
            check_board(dt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    args = parser.parse_args()
    try:
        with args.image.open("rb") as stream:
            data = stream.read(RESERVED)
        require(len(data) == RESERVED, "truncated boot area, expected raw .img")
        with tempfile.TemporaryDirectory() as folder:
            check_idb(data[IDB:FIT], Path(folder))
            check_fit(data[FIT:], Path(folder))
    except (ValueError, OSError, struct.error) as error:
        parser.exit(1, f"BoardA boot area verification failed: {error}\n")
    print("BoardA boot area OK: RKNS, DDR3L 750 MHz, SPL, FIT, OP-TEE, U-Boot, eMMC, UART0")


if __name__ == "__main__":
    main()
