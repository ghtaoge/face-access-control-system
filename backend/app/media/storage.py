import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from app.core.crypto import AESGCMCipher


@dataclass(frozen=True)
class MediaObject:
    content: bytes
    mime_type: str


class EncryptedMediaStore:
    def __init__(self, root: Path, cipher: AESGCMCipher):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.cipher = cipher

    def put(self, content: bytes, mime_type: str) -> str:
        object_id = f"{uuid.uuid4().hex}.enc"
        payload = self.cipher.encrypt(content, f"{object_id}:{mime_type}".encode())
        temp = self.root / f".{object_id}.tmp"
        temp.write_bytes(mime_type.encode() + b"\n" + payload)
        os.replace(temp, self.root / object_id)
        return object_id

    def get(self, object_id: str) -> MediaObject:
        path = self._path(object_id)
        mime, payload = path.read_bytes().split(b"\n", 1)
        content = self.cipher.decrypt(payload, f"{object_id}:{mime.decode()}".encode())
        return MediaObject(content, mime.decode())

    def delete(self, object_id: str) -> None:
        self._path(object_id).unlink(missing_ok=True)

    def _path(self, object_id: str) -> Path:
        if not object_id.endswith(".enc") or any(x in object_id for x in ("/", "\\", "..")):
            raise ValueError("invalid object id")
        return self.root / object_id
