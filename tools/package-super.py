#!/usr/bin/env python3
"""Pack externally supplied Android 14 partitions for the Taishan Pi 4M."""

import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

PARTITIONS = (
    "system", "system_dlkm", "system_ext", "vendor", "vendor_dlkm",
    "odm", "odm_dlkm", "product",
)
GROUP = "rockchip_dynamic_partitions"
MIB = 1024 * 1024


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ("stock", "system", "system-ext", "product", "vendor", "parameter", "output"):
        parser.add_argument(f"--{option}", type=Path, required=True)
    parser.add_argument("--lpmake", default="lpmake")
    args = parser.parse_args()

    images = {name: args.stock / f"{name}.img" for name in PARTITIONS}
    images.update(system=args.system, system_ext=args.system_ext,
                  product=args.product, vendor=args.vendor)
    sizes = {name: path.stat().st_size for name, path in images.items()}
    for name, size in sizes.items():
        if not images[name].is_file() or size == 0 or size % 4096:
            parser.error(f"{name} must be a nonempty, 4 KiB-aligned raw partition image")
        with images[name].open("rb") as image:
            if image.read(4) == bytes.fromhex("3aff26ed"):
                parser.error(f"{name} is sparse. Convert it to a raw image with simg2img.")

    parameter = args.parameter.read_text(encoding="ascii")
    pattern = r"0x([0-9a-fA-F]+)@0x([0-9a-fA-F]+)\(super\),-@0x([0-9a-fA-F]+)\(userdata:grow\)"
    table = re.search(pattern, parameter)
    if "MACHINE_MODEL: TSPI_4M" not in parameter or table is None:
        parser.error("expected the Rockchip Android 14 parameter.txt for TSPI_4M")
    old_sectors, start, userdata = (int(value, 16) for value in table.groups())
    if start + old_sectors != userdata:
        parser.error("the super and userdata partitions in parameter.txt are not adjacent")

    needed = sum(sizes.values()) + 16 * MIB
    sectors = max(old_sectors, ((needed + MIB - 1) // MIB) * 2048)
    start_userdata = start + sectors
    updated = (
        parameter[:table.start()]
        + f"0x{sectors:08x}@0x{start:08x}(super),-@0x{start_userdata:08x}(userdata:grow)"
        + parameter[table.end():]
    )

    args.output.mkdir(parents=True, exist_ok=True)
    if any((args.output / filename).exists() for filename in ("super.img", "parameter.txt")):
        parser.error("the output directory already contains super.img or parameter.txt")
    with TemporaryDirectory(dir=args.output) as scratch:
        work = Path(scratch)
        command = [
            args.lpmake, "--metadata-size", "65536", "--metadata-slots", "2",
            "--device-size", str(sectors * 512), "--group", f"{GROUP}:{sectors * 512 - 4 * MIB}",
            "--sparse", "--output", work / "super.img",
        ]
        for name, path in images.items():
            command += ["--partition", f"{name}:readonly:{sizes[name]}:{GROUP}", "--image", f"{name}={path}"]
        subprocess.run(command, check=True)
        (work / "parameter.txt").write_text(updated, encoding="ascii")
        for filename in ("super.img", "parameter.txt"):
            (work / filename).rename(args.output / filename)


if __name__ == "__main__":
    main()
