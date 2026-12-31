#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Boot the shipped ARM zImage, initrd and GPT image on QEMU's virt machine."""

import argparse
from pathlib import Path
import re
import selectors
import subprocess
import sys
import time
from uuid import UUID


def run(args):
    # QEMU generates its own DT. The Rockchip DDR, SPL, eMMC and pinmux
    # are checked separately and still require testing on a physical board.
    root = f"UUID={args.uuid}" if args.uuid else "/dev/vda1"
    image = str(args.image.resolve(strict=True)).replace(",", ",,")
    cmd = [
        # The BSP issues SMC calls at boot. QEMU must provide its SMC PSCI
        # conduit so unsupported Rockchip SiP requests can return an error.
        "qemu-system-arm", "-machine", "virt,gic-version=2,virtualization=on", "-cpu", "cortex-a7",
        "-smp", "3", "-m", "512", "-accel", "tcg", "-no-reboot",
        "-nodefaults", "-display", "none", "-serial", "stdio", "-monitor", "none",
        "-nic", "none", "-kernel", args.kernel, "-initrd", args.initrd,
        "-drive", f"if=none,id=rootfs,format=raw,snapshot=on,file={image}",
        "-device", "virtio-blk-device,drive=rootfs",
        "-append", f"console=ttyAMA0,1500000n8 earlycon=pl011,0x09000000 root={root} "
                   # Mirror the BoardA DT reservation and armbianEnv.txt on virt.
                   "rootfstype=ext4 rootwait rw cma=16M coherent_pool=8M systemd.show_status=1 loglevel=7",
    ]
    checks = {
        "DMA pool": rb"DMA: preallocated 8192 KiB pool for atomic coherent allocations",
        "three CPUs": rb"SMP: Total of 3 processors activated",
        "ext4 root": rb"EXT4-fs \(vda1\): mounted filesystem",
        "systemd": rb"systemd\[1\]: systemd [0-9]+|Welcome to (?:Armbian|Debian)",
        "login": rb"Press Enter to start the first login setup|[\w.-]+ login:",
    }
    failed = re.compile(rb"DMA: failed to allocate|Kernel panic|Oops[: ][\s\S]*PC is at [^\n]+\n|Unable to mount root|"
                        rb"\(initramfs\)|You are in emergency mode|ALERT! .*does not exist")
    start = time.monotonic()
    log = plain = b""
    with selectors.DefaultSelector() as selector, subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT
    ) as vm:
        selector.register(vm.stdout, selectors.EVENT_READ)
        try:
            reason = "timeout"
            while time.monotonic() - start < args.timeout:
                if not selector.select(timeout=1):
                    continue
                chunk = vm.stdout.read1(65536)
                if not chunk:
                    reason = f"QEMU exited ({vm.wait()})"
                    break
                # A login prompt need not end in a newline.
                log = (log + chunk)[-65536:]
                plain = re.sub(rb"\x1b\[[0-9;?]*[a-zA-Z]", b"", log)
                if failed.search(plain):
                    reason = "guest boot failure"
                    break
                for stage, pattern in list(checks.items()):
                    if re.search(pattern, plain):
                        print(f"QEMU ARMv7: {stage} OK", flush=True)
                        del checks[stage]
                if not checks:
                    return
            print(plain[-5000:].decode(errors="replace"), file=sys.stderr)
            raise SystemExit(f"{reason}, missing {', '.join(checks)}")
        finally:
            vm.terminate()
            try:
                vm.wait(timeout=5)
            except subprocess.TimeoutExpired:
                vm.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="uncompressed raw image")
    parser.add_argument("kernel", type=Path, help="zImage")
    parser.add_argument("initrd", type=Path, help="initrd.img without the U-Boot header")
    parser.add_argument("uuid", type=UUID, nargs="?", help="ext4 root UUID")
    parser.add_argument("--timeout", type=int, default=240, help="seconds")
    run(parser.parse_args())
