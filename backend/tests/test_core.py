import numpy as np
from fastapi.testclient import TestClient

from app.core.crypto import AESGCMCipher
from app.doors.interfaces import UnlockCommand
from app.doors.mock import MockDoorController
from app.main import app
from app.recognition.index import FaceIndex, IndexedTemplate


def test_health_and_login():
    with TestClient(app) as client:
        assert client.get("/api/health/live").json() == {"status": "alive"}
        response = client.post("/api/auth/login", json={"username": "admin", "password": "ChangeMe123!"})
        assert response.status_code == 200
        assert client.get("/api/auth/me").json()["role"] == "system_admin"


def test_face_index_threshold():
    index = FaceIndex(0.60)
    index.replace([IndexedTemplate("p1", "t1", np.array([1.0, 0.0], dtype=np.float32))])
    assert index.search(np.array([0.5, 0.866], dtype=np.float32)) is None
    assert index.search(np.array([1.0, 0.0], dtype=np.float32)).person_id == "p1"


def test_encryption_and_door_confirmation():
    cipher = AESGCMCipher(b"k" * 32)
    payload = cipher.encrypt(b"secret-face", b"object")
    assert b"secret-face" not in payload
    assert cipher.decrypt(payload, b"object") == b"secret-face"
    assert not MockDoorController("timeout").unlock(UnlockCommand("x", "main")).confirmed
