"""
SeedSafe Core Vault Logic
---------------------------
Validation, JSON serialization, and orchestration of encrypt/decrypt flows.
"""

import json
import time

from . import crypto_engine
from . import file_format


class ValidationError(Exception):
    pass


def validate_words(words):
    for i, w in enumerate(words):
        if not w or not w.strip():
            raise ValidationError(f"Word {i + 1} is empty.")
    return True


def validate_password(password):
    if not password or not password.strip():
        raise ValidationError("Password cannot be empty.")
    return True


def validate_magic_number(magic_number):
    if not magic_number or not str(magic_number).strip():
        raise ValidationError("Magic number cannot be empty.")
    if not str(magic_number).strip().isdigit():
        raise ValidationError("Magic number must be an integer.")
    return True


def serialize_payload(seed_type: int, words: list, notes: str) -> bytes:
    payload = {
        "version": file_format.CURRENT_VERSION,
        "seed_type": seed_type,
        "words": words,
        "notes": notes or "",
        "timestamp": int(time.time()),
    }
    return json.dumps(payload, ensure_ascii=False).encode("utf-8")


def deserialize_payload(raw: bytes) -> dict:
    try:
        return json.loads(raw.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        raise file_format.FileFormatError("Invalid File: decrypted payload is not valid JSON.")


def encrypt_seed(seed_type: int, words: list, password: str, magic_number: str, notes: str) -> bytes:
    """
    Full encrypt pipeline: validate -> serialize -> derive key -> encrypt -> build file.
    Returns raw bytes ready to be written to a .xxxx file.
    """
    if seed_type not in file_format.SUPPORTED_SEED_TYPES:
        raise ValidationError(f"Seed type must be 12 or 24, got {seed_type}.")
    if len(words) != seed_type:
        raise ValidationError(f"Expected {seed_type} words, got {len(words)}.")

    validate_words(words)
    validate_password(password)
    validate_magic_number(magic_number)

    plaintext = serialize_payload(seed_type, words, notes)
    salt, nonce, ciphertext_with_tag = crypto_engine.encrypt(plaintext, password, str(magic_number))
    return file_format.build_file(seed_type, salt, nonce, ciphertext_with_tag)


def decrypt_seed(file_bytes: bytes, password: str, magic_number: str) -> dict:
    """
    Full decrypt pipeline: parse -> derive key -> decrypt -> verify -> deserialize.
    Returns the deserialized payload dict.
    """
    validate_password(password)
    validate_magic_number(magic_number)

    parsed = file_format.parse_file(file_bytes)

    plaintext = crypto_engine.decrypt(
        parsed["ciphertext_with_tag"],
        password,
        str(magic_number),
        parsed["salt"],
        parsed["nonce"],
    )

    payload = deserialize_payload(plaintext)

    # Cross-check declared seed type in header matches payload
    if payload.get("seed_type") != parsed["seed_type"]:
        raise file_format.FileFormatError("Header Invalid: seed type mismatch between header and payload.")

    return payload
