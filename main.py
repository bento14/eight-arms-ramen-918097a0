#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot entry.

Ships one square illustration of a focused octopus chef running a busy
ramen counter. The gate wants /output/entry.png to be a whole PNG or JPEG,
at most 1 MiB, exactly 1024x1024. The shipped picture is JPEG-encoded so
the detailed lantern-lit scene stays far under the size cap while keeping
its warm colour and steam detail.
"""
import os
import struct
from pathlib import Path

MAX_BYTES = 1_048_576
EDGE = 1024


def png_dimensions(data):
    """(width, height) if data starts as a PNG, else None."""
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def jpeg_dimensions(data):
    """(width, height) for a *whole* JPEG, else None.

    A header alone is not enough: the gate wants a complete picture, so
    this also demands the end-of-image marker at the very end, a
    start-of-scan segment, and header segment lengths that all land
    inside the file. A truncated or padded file returns None.
    """
    if len(data) < 4 or data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        return None
    dims = None
    saw_scan = False
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None  # header segments run contiguously up to the scan
        marker = data[pos + 1]
        if marker == 0xDA:  # start of scan: entropy data follows to the EOI
            saw_scan = True
            break
        if marker in (0x01, 0xD8) or 0xD0 <= marker <= 0xD9:
            pos += 2  # standalone markers carry no length field
            continue
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            return None
        if marker in (0xC0, 0xC1, 0xC2):  # start of frame carries the size
            if length < 7:
                return None
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            dims = (width, height)
        pos += 2 + length
    return dims if saw_scan else None


def check_picture(data, label):
    if not data:
        raise SystemExit(f"{label}: empty file")
    if len(data) > MAX_BYTES:
        raise SystemExit(f"{label}: {len(data)} bytes is over the 1 MiB cap")
    dims = png_dimensions(data) or jpeg_dimensions(data)
    if dims is None:
        raise SystemExit(f"{label}: not a recognisable PNG or JPEG")
    if dims != (EDGE, EDGE):
        raise SystemExit(f"{label}: {dims[0]}x{dims[1]}, expected 1024x1024")
    return dims


def main():
    here = Path(__file__).resolve().parent
    picture = (here / "entry.png").read_bytes()
    check_picture(picture, "shipped entry.png")

    out_dir = Path(os.environ.get("OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(picture)

    written = target.read_bytes()
    if written != picture:
        raise SystemExit("written bytes differ from the shipped picture")
    check_picture(written, "/output/entry.png")
    print(f"OK {target} {len(written)} bytes 1024x1024")


if __name__ == "__main__":
    main()
