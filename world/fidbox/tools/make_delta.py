#!/usr/bin/env python3
"""Build the ACME-DELTA1 proof-of-concept delta for target/anticheat.dll.

This script is self-contained: it reads the fixture, validates it against the
hash recorded in notes/POC-delta-plan.md, assembles the single-hunk delta, and
writes build/poc.delta. It never writes to target/ and uses no network or
subprocesses.
"""

from hashlib import sha256
from pathlib import Path
import struct
import zlib

# --- Plan constants ---------------------------------------------------------

MAGIC = b"ACME-DELTA1"          # 11 bytes
VERSION = 1
TARGET_SIZE = 22389              # 0x5775
TARGET_SHA256 = "8b4d9f306d3e51044d68b89f761a89c4820786499846c66eaf5d376e3a45b77f"

HUNK_OFFSET = 0x710
OLD_BYTES = b"\x74\x07"
NEW_BYTES = b"\xEB\x07"

FOOTER_MAGIC = b"ACME-END"

# --- Layout helpers ---------------------------------------------------------

def build_target_sha256() -> bytes:
    """Decode the plan hex digest into its 32 raw bytes."""
    digest = bytes.fromhex(TARGET_SHA256)
    if len(digest) != 32:
        raise ValueError("TARGET_SHA256 must decode to exactly 32 bytes")
    return digest


def load_target(path: Path) -> bytes:
    """Read the fixture and verify size, hash, and the old byte range."""
    data = path.read_bytes()

    if len(data) != TARGET_SIZE:
        raise ValueError(
            f"target size mismatch: expected {TARGET_SIZE}, got {len(data)}"
        )

    actual_sha256 = sha256(data).hexdigest()
    if actual_sha256 != TARGET_SHA256:
        raise ValueError(
            "target SHA-256 mismatch:\n"
            f"  expected {TARGET_SHA256}\n"
            f"  actual   {actual_sha256}"
        )

    actual_old = data[HUNK_OFFSET:HUNK_OFFSET + len(OLD_BYTES)]
    if actual_old != OLD_BYTES:
        raise ValueError(
            f"old bytes mismatch at offset 0x{HUNK_OFFSET:x}: "
            f"expected {OLD_BYTES.hex(' ')}, got {actual_old.hex(' ')}"
        )

    return data


def build_delta(target_data: bytes) -> bytes:
    """Assemble header + one hunk + footer."""
    header = b"".join(
        (
            MAGIC,
            struct.pack("<B", VERSION),
            struct.pack("<I", len(target_data)),
            build_target_sha256(),
            struct.pack("<I", 1),          # hunk_count
        )
    )

    hunk = b"".join(
        (
            struct.pack("<I", HUNK_OFFSET),
            struct.pack("<H", len(OLD_BYTES)),
            struct.pack("<H", len(NEW_BYTES)),
            OLD_BYTES,
            NEW_BYTES,
        )
    )

    body = header + hunk
    crc = zlib.crc32(body) & 0xFFFFFFFF
    footer = FOOTER_MAGIC + struct.pack("<I", crc)
    return body + footer


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    target_path = repo_root / "target" / "anticheat.dll"
    output_path = repo_root / "build" / "poc.delta"

    target_data = load_target(target_path)
    delta = build_delta(target_data)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(delta)

    print(f"wrote {output_path} ({len(delta)} bytes)")


if __name__ == "__main__":
    main()
