"""
SeedSafe Crypto Engine
------------------------
Handles key derivation (Argon2id) and authenticated encryption (AES-256-GCM).
"""

import os
from argon2.low_level import hash_secret_raw, Type
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SALT_LEN = 32
NONCE_LEN = 12
TAG_LEN = 16
KEY_LEN = 32  # 256-bit

# Argon2id parameters (tuned for interactive desktop use, ~0.3-0.6s)
ARGON2_TIME_COST = 4
ARGON2_MEMORY_COST = 131072  # 128 MB in KiB
ARGON2_PARALLELISM = 2


class CryptoError(Exception):
    """Raised for any cryptographic failure (bad password, tampering, etc)."""
    pass


def generate_salt() -> bytes:
    return os.urandom(SALT_LEN)


def generate_nonce() -> bytes:
    return os.urandom(NONCE_LEN)


def derive_key(password: str, magic_number: str, salt: bytes) -> bytes:
    """
    Derive a 256-bit AES key from password + magic_number + salt using Argon2id.
    magic_number is treated as additional secret material (pepper), concatenated
    with the password prior to derivation.
    """
    if not isinstance(password, str) or not isinstance(magic_number, str):
        raise CryptoError("Password and magic number must be strings.")

    combined_secret = (password + "::" + magic_number).encode("utf-8")

    key = hash_secret_raw(
        secret=combined_secret,
        salt=salt,
        time_cost=ARGON2_TIME_COST,
        memory_cost=ARGON2_MEMORY_COST,
        parallelism=ARGON2_PARALLELISM,
        hash_len=KEY_LEN,
        type=Type.ID,
    )
    return key


def encrypt(plaintext: bytes, password: str, magic_number: str):
    """
    Encrypts plaintext bytes. Returns (salt, nonce, ciphertext_with_tag).
    ciphertext_with_tag already includes the 16-byte GCM tag appended by AESGCM.
    """
    salt = generate_salt()
    nonce = generate_nonce()
    key = derive_key(password, magic_number, salt)

    aesgcm = AESGCM(key)
    ciphertext_with_tag = aesgcm.encrypt(nonce, plaintext, associated_data=None)

    return salt, nonce, ciphertext_with_tag


def decrypt(ciphertext_with_tag: bytes, password: str, magic_number: str,
            salt: bytes, nonce: bytes) -> bytes:
    """
    Decrypts and verifies ciphertext. Raises CryptoError on any failure
    (wrong password, wrong magic number, tampering, corruption).
    """
    try:
        key = derive_key(password, magic_number, salt)
        aesgcm = AESGCM(key)
        plaintext = aesgcm.decrypt(nonce, ciphertext_with_tag, associated_data=None)
        return plaintext
    except Exception:
        # Never leak internal exception details - could aid attackers
        raise CryptoError("Authentication Failed: wrong password, wrong magic "
                           "number, or corrupted/tampered file.")
