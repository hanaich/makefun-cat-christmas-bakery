#!/usr/bin/env python3
"""Entry for make.fun's "A Cat Secretly Running a Christmas Bakery".

The picture is bundled with this repository as ``entry.png``.  Running this
program validates that bundled PNG against the competition gate (a whole
PNG, at most 1024x1024 pixels and at most 1 MiB) and copies it, byte for
byte, to ``/output/entry.png``.  When ``/output`` is not writable (for
example on a developer machine), it falls back to a local ``output/``
folder next to this file so the same command works everywhere.

The image: a chubby orange tabby in a baker's hat and a red gingerbread
apron, caught mid "shhh" on its secret night shift -- rolling dough at a
flour-dusted counter, gingerbread men in the glowing oven, two mice in
aprons as staff, a "CLOSED" sign on the door, a chalkboard checklist that
ends with "Don't wake humans", and snowy night outside the window.
"""

from __future__ import annotations

import shutil
import struct
import sys
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576  # 1 MiB, the competition gate cap
MAX_SIDE = 1024  # pixels, the competition gate cap


def png_dimensions(data: bytes) -> tuple[int, int]:
    """Return (width, height) from the IHDR chunk of a PNG byte string."""
    if len(data) < 33 or not data.startswith(PNG_SIGNATURE):
        raise ValueError("not a PNG file (bad signature)")
    ihdr_length, ihdr_type = struct.unpack(">I4s", data[8:16])
    if ihdr_type != b"IHDR" or ihdr_length != 13:
        raise ValueError("first PNG chunk is not a 13-byte IHDR")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def check_chunks(data: bytes) -> None:
    """Walk every PNG chunk, verifying lengths and CRCs up to a final IEND.

    This proves the file is a *whole* PNG -- no truncation, no trailing
    junk, no corrupted chunk -- which is what the sealed gate scorer asks
    for, rather than trusting the signature and tail alone.
    """
    offset = len(PNG_SIGNATURE)
    seen_ihdr = False
    seen_idat = False
    while True:
        if offset + 8 > len(data):
            raise ValueError("entry.png ends inside a chunk header")
        length, chunk_type = struct.unpack(">I4s", data[offset : offset + 8])
        chunk_end = offset + 8 + length
        if chunk_end + 4 > len(data):
            raise ValueError(f"entry.png chunk {chunk_type!r} overruns the file")
        payload = data[offset + 8 : chunk_end]
        stored_crc = struct.unpack(">I", data[chunk_end : chunk_end + 4])[0]
        if zlib.crc32(chunk_type + payload) & 0xFFFFFFFF != stored_crc:
            raise ValueError(f"entry.png chunk {chunk_type!r} fails its CRC")
        seen_ihdr = seen_ihdr or chunk_type == b"IHDR"
        seen_idat = seen_idat or chunk_type == b"IDAT"
        offset = chunk_end + 4
        if chunk_type == b"IEND":
            break
    if offset != len(data):
        raise ValueError("entry.png has trailing bytes after IEND")
    if not (seen_ihdr and seen_idat):
        raise ValueError("entry.png is missing its IHDR or IDAT chunk")


def validate(data: bytes) -> tuple[int, int]:
    """Check the bundled picture against the gate; return its dimensions."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"entry.png is {len(data)} bytes, over the 1 MiB cap")
    width, height = png_dimensions(data)
    if not (1 <= width <= MAX_SIDE and 1 <= height <= MAX_SIDE):
        raise ValueError(f"entry.png is {width}x{height}, over the 1024 cap")
    check_chunks(data)
    return width, height


def output_path() -> Path:
    """Prefer the grader's /output, fall back to a local output/ folder."""
    grader_dir = Path("/output")
    try:
        grader_dir.mkdir(parents=True, exist_ok=True)
        probe = grader_dir / ".write-probe"
        probe.write_bytes(b"")
        probe.unlink()
        return grader_dir / "entry.png"
    except OSError:
        local = Path(__file__).resolve().parent / "output"
        local.mkdir(parents=True, exist_ok=True)
        return local / "entry.png"


def main() -> int:
    source = Path(__file__).resolve().parent / "entry.png"
    data = source.read_bytes()
    width, height = validate(data)
    destination = output_path()
    shutil.copyfile(source, destination)
    written = destination.read_bytes()
    if written != data:
        raise IOError("copied entry.png differs from the bundled picture")
    print(f"entry.png: {width}x{height}, {len(data)} bytes -> {destination}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
