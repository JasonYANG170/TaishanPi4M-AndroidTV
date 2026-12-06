#!/usr/bin/env python3
"""Remove an unused duplicate camera-service label from an OEM vendor tree."""

import argparse
from pathlib import Path

SERVICE = b"android.hardware.camera.provider.ICameraProvider/virtual/0"
CONTEXT = b"u:object_r:hal_camera_service:s0"
COMMENT = b"# Unused OEM label; the platform owns virtual/0."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vendor_root", type=Path, help="mountpoint of a writable copy of the raw vendor image")
    root = parser.parse_args().vendor_root
    for directory in (root / "etc/vintf", root / "etc/init"):
        if not directory.is_dir():
            parser.error(f"required OEM configuration directory is missing: {directory}")
        for path in directory.rglob("*"):
            if path.is_file() and not path.is_symlink() and b"virtual/0" in path.read_bytes():
                parser.error(f"virtual/0 is declared by {path}")

    config = root / "etc/selinux/vendor_service_contexts"
    original = config.read_bytes()
    matches = []
    offset = 0
    for line in original.splitlines(keepends=True):
        fields = line.split()
        if fields and fields[0] == SERVICE:
            if fields != [SERVICE, CONTEXT] or not line.endswith(b"\n"):
                parser.error("the vendor service context does not match the tested entry")
            matches.append((offset, len(line) - 1))
        offset += len(line)

    if len(matches) != 1:
        parser.error("expected exactly one duplicate service entry")
    start, length = matches[0]
    if len(COMMENT) >= length:
        parser.error("the comment does not fit in the original entry")
    with config.open("r+b") as file:
        file.seek(start)
        file.write(COMMENT.ljust(length))


if __name__ == "__main__":
    main()
