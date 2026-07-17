import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class AESGCMCipher:
    VERSION = b"FAC1"

    def __init__(self, key: bytes):
        if len(key) != 32:
            raise ValueError("AES-256 key must be 32 bytes")
        self._aes = AESGCM(key)

    @classmethod
    def from_text(cls, value: str):
        if not value:
            return cls(b"0" * 32)
        return cls(base64.urlsafe_b64decode(value))

    def encrypt(self, data: bytes, aad: bytes) -> bytes:
        nonce = os.urandom(12)
        return self.VERSION + nonce + self._aes.encrypt(nonce, data, aad)

    def decrypt(self, payload: bytes, aad: bytes) -> bytes:
        if payload[:4] != self.VERSION:
            raise ValueError("unsupported encrypted object")
        return self._aes.decrypt(payload[4:16], payload[16:], aad)
