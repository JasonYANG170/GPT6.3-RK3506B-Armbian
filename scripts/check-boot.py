#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Check Armbian's kernel, legacy uImages and root device in a mounted image."""
import argparse
from pathlib import Path
import struct
from zlib import crc32


def check(ok, message):
    if not ok:
        raise ValueError(message)


def uimage(path, kind):
    data = path.read_bytes()
    header, body = data[:64], data[64:]
    magic, crc, _, size, _, _, dcrc, _, arch, image_type = struct.unpack_from(">7I3B", header)
    check(magic == 0x27051956 and image_type == kind and arch == 2, f"Invalid {path.name} header")
    check(crc32(header[:4] + bytes(4) + header[8:]) == crc, f"Invalid {path.name} header CRC")
    check(0 < size == len(body) and crc32(body) == dcrc, f"Invalid {path.name} data CRC")
    return body


def verify(root, uuid):
    boot = root / "boot"
    kernel = (boot / "zImage").read_bytes()
    check(kernel[36:40] == bytes.fromhex("18286f01"), "Expected an ARM zImage")
    check(0x400000 + len(kernel) < 0x2800000, "Kernel overlaps initramfs")
    ramdisk = uimage(boot / "uInitrd", 3)
    check(ramdisk == next(boot.glob("initrd.img-*")).read_bytes(), "Stale uInitrd")
    script = uimage(boot / "boot.scr", 6)
    n, end = struct.unpack_from(">II", script)
    check(end == 0 and script[8:8+n] == (boot / "boot.cmd").read_bytes(), "Stale boot.scr")
    for word in (b"console=ttyS0,1500000n8", b"/boot/dtb/${fdtfile}", b"bootz ", b"rootwait"):
        check(word in script, f"Missing {word!r} in boot.scr")
    env = dict(s.split("=", 1) for s in (boot / "armbianEnv.txt").read_text().splitlines()
               if s and not s.startswith("#") and "=" in s)
    check("coherent_pool=8M" in env["extraargs"].split(), "Wrong coherent DMA pool")
    check(env["fdtfile"] == "rk3506b-boarda.dtb", "Wrong Linux DTB")
    check(env["rootdev"] == "UUID=" + uuid, "Root UUID in armbianEnv.txt does not match ext4")
    check(any(line.split()[:3] == [env["rootdev"], "/", "ext4"]
              for line in (root / "etc/fstab").read_text().splitlines()), "Incorrect /etc/fstab")
    print(f"BoardA boot files OK: zImage, uInitrd, boot.scr, root UUID {uuid}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("uuid")
    args = parser.parse_args()
    verify(args.root, args.uuid)
