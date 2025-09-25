from __future__ import annotations

import asyncio
import base64
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@dataclass(frozen=True)
class AESGCMKey:
    key: bytes

    @staticmethod
    def generate() -> "AESGCMKey":
        return AESGCMKey(AESGCM.generate_key(bit_length=256))

    @staticmethod
    def from_b64(s: str) -> "AESGCMKey":
        return AESGCMKey(base64.urlsafe_b64decode(s))

    @staticmethod
    def nonce_from_b64(s: str) -> bytes:
        return base64.urlsafe_b64decode(s)

    def to_b64(self) -> str:
        return base64.urlsafe_b64encode(self.key).decode()


async def encrypt_file_aes_gcm(src: Path, dst: Path, key: AESGCMKey, nonce: bytes, associated_data: Optional[bytes] = None) -> None:
    data = await asyncio.get_event_loop().run_in_executor(None, src.read_bytes)
    aesgcm = AESGCM(key.key)
    ct = aesgcm.encrypt(nonce, data, associated_data)
    await asyncio.get_event_loop().run_in_executor(None, dst.write_bytes, ct)


async def decrypt_file_aes_gcm(src: Path, dst: Path, key: AESGCMKey, nonce: bytes, associated_data: Optional[bytes] = None) -> None:
    data = await asyncio.get_event_loop().run_in_executor(None, src.read_bytes)
    aesgcm = AESGCM(key.key)
    pt = aesgcm.decrypt(nonce, data, associated_data)
    await asyncio.get_event_loop().run_in_executor(None, dst.write_bytes, pt)


