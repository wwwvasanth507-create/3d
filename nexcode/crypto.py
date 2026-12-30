"""Authenticated encryption for NEXCODE containers using AES-256-GCM + scrypt KDF.

Each chunk is encrypted with a unique deterministic nonce derived from a random
12-byte base nonce XORed with the 64-bit chunk index, and authenticated with
Associated Data (AAD) binding the code ID, chunk index, plaintext length, and flags.
This prevents chunk swapping, reordering, truncation, and cross-container splicing.
"""

from __future__ import annotations

import base64
import os
import struct
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from .constants import (
    AES_NONCE_LEN,
    AES_SALT_LEN,
    SCRYPT_KEY_LEN,
    SCRYPT_N,
    SCRYPT_P,
    SCRYPT_R,
)


class DecryptionError(ValueError):
    """Raised when decryption fails due to wrong password or tampered ciphertext."""


@dataclass
class EncryptionContext:
    """Active AES-256-GCM encryption context for a single NEXCODE container."""

    key: bytes
    salt: bytes
    base_nonce: bytes
    n: int = SCRYPT_N
    r: int = SCRYPT_R
    p: int = SCRYPT_P

    @classmethod
    def create(cls, password: str) -> "EncryptionContext":
        if not password:
            raise ValueError("Encryption password cannot be empty.")
        salt = os.urandom(AES_SALT_LEN)
        base_nonce = os.urandom(AES_NONCE_LEN)
        key = derive_key(password, salt, SCRYPT_N, SCRYPT_R, SCRYPT_P)
        return cls(key=key, salt=salt, base_nonce=base_nonce)

    @classmethod
    def from_descriptor(cls, password: str, descriptor: dict[str, Any]) -> "EncryptionContext":
        if not password:
            raise DecryptionError("This NEXCODE is encrypted. A password is required to decode it.")
        try:
            salt = base64.b64decode(descriptor["salt_b64"], validate=True)
            base_nonce = base64.b64decode(descriptor["base_nonce_b64"], validate=True)
            n = int(descriptor.get("n", SCRYPT_N))
            r = int(descriptor.get("r", SCRYPT_R))
            p = int(descriptor.get("p", SCRYPT_P))
        except Exception as exc:
            raise DecryptionError(f"Malformed encryption metadata: {exc}") from exc

        if len(salt) != AES_SALT_LEN or len(base_nonce) != AES_NONCE_LEN:
            raise DecryptionError("Invalid salt or nonce length in encryption metadata.")
        if n < 1024 or n > 1 << 20 or (n & (n - 1)) != 0 or r < 1 or r > 64 or p < 1 or p > 16:
            raise DecryptionError("Unsafe or unsupported scrypt KDF parameters.")

        key = derive_key(password, salt, n, r, p)
        return cls(key=key, salt=salt, base_nonce=base_nonce, n=n, r=r, p=p)

    def to_descriptor(self) -> dict[str, Any]:
        return {
            "alg": "AES-256-GCM",
            "kdf": "scrypt",
            "salt_b64": base64.b64encode(self.salt).decode("ascii"),
            "base_nonce_b64": base64.b64encode(self.base_nonce).decode("ascii"),
            "n": self.n,
            "r": self.r,
            "p": self.p,
        }

    def _chunk_nonce(self, chunk_index: int) -> bytes:
        base_int = int.from_bytes(self.base_nonce, "big")
        mask = chunk_index & ((1 << (AES_NONCE_LEN * 8)) - 1)
        return (base_int ^ mask).to_bytes(AES_NONCE_LEN, "big")

    @staticmethod
    def _chunk_aad(code_id_bytes: bytes, chunk_index: int, raw_len: int, chunk_flags: int) -> bytes:
        return struct.pack(">16sQIB", code_id_bytes, chunk_index, raw_len, chunk_flags)

    def encrypt_chunk(
        self,
        plaintext: bytes,
        code_id_bytes: bytes,
        chunk_index: int,
        raw_len: int,
        chunk_flags: int,
    ) -> bytes:
        nonce = self._chunk_nonce(chunk_index)
        aad = self._chunk_aad(code_id_bytes, chunk_index, raw_len, chunk_flags)
        return AESGCM(self.key).encrypt(nonce, plaintext, aad)

    def decrypt_chunk(
        self,
        ciphertext: bytes,
        code_id_bytes: bytes,
        chunk_index: int,
        raw_len: int,
        chunk_flags: int,
    ) -> bytes:
        nonce = self._chunk_nonce(chunk_index)
        aad = self._chunk_aad(code_id_bytes, chunk_index, raw_len, chunk_flags)
        try:
            return AESGCM(self.key).decrypt(nonce, ciphertext, aad)
        except InvalidTag as exc:
            raise DecryptionError(
                "Authentication failed: wrong password or corrupted encrypted payload."
            ) from exc


def derive_key(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    kdf = Scrypt(salt=salt, length=SCRYPT_KEY_LEN, n=n, r=r, p=p)
    return kdf.derive(password.encode("utf-8"))
