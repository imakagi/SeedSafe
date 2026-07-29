"""
SeedSafe File Format
----------------------
Binary layout for .xxxx files:

Offset  Field               Size
------  -----               ----
0       Magic Bytes         4    b"SDVT"
4       Version             1
5       Seed Type           1    (12 or 24)
6       Salt                32
38      Nonce               12
50      Ciphertext Length   4    (uint32, big-endian)
54      Ciphertext+Tag      variable (includes 16-byte GCM tag)
"""

import struct

MAGIC_BYTES = b"SDVT"
CURRENT_VERSION = 1
SUPPORTED_VERSIONS = {1}
SUPPORTED_SEED_TYPES = {12, 24}

HEADER_STRUCT = ">4sBB32s12sI"  # magic, version, seed_type, salt, nonce, ct_len
HEADER_SIZE = struct.calcsize(HEADER_STRUCT)


class FileFormatError(Exception):
    """Raised for malformed, corrupted, or unsupported .xxxx files."""
    pass


def build_file(seed_type: int, salt: bytes, nonce: bytes, ciphertext_with_tag: bytes) -> bytes:
    if seed_type not in SUPPORTED_SEED_TYPES:
        raise FileFormatError(f"Invalid seed type: {seed_type}")
    if len(salt) != 32:
        raise FileFormatError("Invalid salt length.")
    if len(nonce) != 12:
        raise FileFormatError("Invalid nonce length.")

    header = struct.pack(
        HEADER_STRUCT,
        MAGIC_BYTES,
        CURRENT_VERSION,
        seed_type,
        salt,
        nonce,
        len(ciphertext_with_tag),
    )
    return header + ciphertext_with_tag


def parse_file(data: bytes):
    """
    Parses raw file bytes. Returns dict with keys:
    version, seed_type, salt, nonce, ciphertext_with_tag
    Raises FileFormatError on any structural problem.
    """
    if len(data) < HEADER_SIZE:
        raise FileFormatError("Invalid File: file too small to contain a valid header.")

    magic, version, seed_type, salt, nonce, ct_len = struct.unpack(
        HEADER_STRUCT, data[:HEADER_SIZE]
    )

    if magic != MAGIC_BYTES:
        raise FileFormatError("Invalid File: magic bytes do not match.")

    if version not in SUPPORTED_VERSIONS:
        raise FileFormatError(f"Version Not Supported: version {version} is not recognized.")

    if seed_type not in SUPPORTED_SEED_TYPES:
        raise FileFormatError("Header Invalid: unsupported seed type.")

    ciphertext_with_tag = data[HEADER_SIZE:]
    if len(ciphertext_with_tag) != ct_len:
        raise FileFormatError("Header Invalid: ciphertext length mismatch (file may be corrupted).")

    if len(ciphertext_with_tag) < 16:
        raise FileFormatError("Header Invalid: ciphertext too short to contain authentication tag.")

    return {
        "version": version,
        "seed_type": seed_type,
        "salt": salt,
        "nonce": nonce,
        "ciphertext_with_tag": ciphertext_with_tag,
    }
