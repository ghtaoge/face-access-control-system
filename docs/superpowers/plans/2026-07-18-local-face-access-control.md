# Local Face Access Control Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a fully offline, Docker-deployed, single-door face access control MVP for up to 100 employees, with local liveness detection, encrypted biometric data, audited administration, and a replaceable door controller.

**Architecture:** A Vue 3 administration SPA talks to a modular FastAPI API backed by PostgreSQL and encrypted file storage. A separate Python recognition worker owns camera capture and local ONNX inference, while explicit `RecognitionEngine` and `DoorController` interfaces isolate models and physical hardware. The API is the authority for personnel, access decisions, auditing, and retention; failures default to keeping the door locked.

**Tech Stack:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 async, Alembic, PostgreSQL 16, OpenCV, ONNX Runtime, NumPy, cryptography/AES-GCM, Argon2, Vue 3, TypeScript, Vite, Pinia, Vitest, Playwright, pytest, Ruff, mypy, Docker Compose.

---

## File Map

Create these focused units. Do not put recognition, authorization, persistence, and hardware control into one service file.

```text
backend/
  pyproject.toml
  alembic.ini
  alembic/env.py
  alembic/versions/0001_initial.py
  app/
    main.py                    # FastAPI assembly and lifespan only
    core/config.py             # validated environment settings
    core/database.py           # engine/session lifecycle
    core/security.py           # Argon2 passwords and opaque sessions
    core/crypto.py             # AES-GCM envelope format
    domain/enums.py            # stable persisted enum values
    domain/models.py           # SQLAlchemy entities
    domain/schemas.py          # shared API/domain value objects
    auth/service.py            # login, session lookup, RBAC dependencies
    audit/service.py           # append-only audit writes
    people/repository.py       # employees and biometric templates
    people/service.py          # lifecycle and enrollment orchestration
    media/storage.py           # encrypted image object store
    media/retention.py         # expiry and employee-data deletion
    recognition/interfaces.py  # RecognitionEngine protocol and results
    recognition/quality.py     # deterministic capture quality gates
    recognition/opencv_onnx.py # detector/embedder/liveness adapters
    recognition/index.py       # in-memory cosine index <=100 employees
    recognition/worker.py      # camera loop, preview publisher, and API event client
    access/policy.py            # employee/time/status authorization
    access/orchestrator.py      # recognition-to-unlock transaction flow
    doors/interfaces.py        # DoorController protocol
    doors/mock.py              # configurable simulated controller
    doors/factory.py           # adapter selection
    api/auth.py
    api/people.py
    api/access.py
    api/events.py
    api/settings.py
    api/health.py
  tests/                       # mirrors app package boundaries
frontend/
  package.json
  src/api/client.ts
  src/stores/session.ts
  src/router/index.ts
  src/views/LiveAccessView.vue
  src/views/PeopleView.vue
  src/views/EnrollmentView.vue
  src/views/EventsView.vue
  src/views/SettingsView.vue
  src/components/DeviceStatus.vue
  src/components/RemoteUnlockDialog.vue
  src/styles/tokens.css
  src/styles/global.css
  tests/
models/
  manifest.example.json        # required filenames, hashes, licenses; no weights
deploy/
  nginx.conf
  entrypoint-api.ps1
  entrypoint-api.sh
scripts/
  import_models.py             # offline package verification/import
  create_admin.py
  privacy_scan.py
docker-compose.yml
.env.example
.gitignore
README.md
docs/model-sources.md
docs/operations.md
docs/hardware-adapters.md
```

### Task 1: Bootable API, Configuration, and Quality Gates

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/main.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/api/health.py`
- Create: `backend/tests/test_config.py`
- Create: `backend/tests/test_health.py`
- Create: `.gitignore`
- Create: `.env.example`

- [ ] **Step 1: Write failing configuration and health tests**

```python
# backend/tests/test_config.py
import pytest
from pydantic import ValidationError
from app.core.config import Settings

def test_production_requires_liveness_and_secret_material(tmp_path):
    with pytest.raises(ValidationError):
        Settings(environment="production", liveness_enabled=False,
                 data_key_file=tmp_path / "missing", session_secret="short")

# backend/tests/test_health.py
from fastapi.testclient import TestClient
from app.main import app

def test_liveness_endpoint_reports_process_only():
    response = TestClient(app).get("/api/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "alive"}
```

- [ ] **Step 2: Run tests and verify the imports fail**

Run: `cd backend; python -m pytest tests/test_config.py tests/test_health.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'app.core.config'`.

- [ ] **Step 3: Add package metadata, validated settings, and app assembly**

```python
# backend/app/core/config.py
from functools import lru_cache
from pathlib import Path
from typing import Literal
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    environment: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+asyncpg://access:access@db/access"
    data_key_file: Path = Path("/run/secrets/data_key")
    session_secret: str = Field(default="development-only-secret-change-me", min_length=24)
    liveness_enabled: bool = True
    capture_retention_days: int = Field(default=30, ge=1, le=30)
    recognition_threshold: float = Field(default=0.55, gt=0, lt=1)

    @model_validator(mode="after")
    def validate_production(self):
        if self.environment == "production" and not self.liveness_enabled:
            raise ValueError("production requires liveness detection")
        if self.environment == "production" and not self.data_key_file.is_file():
            raise ValueError("production data key file is missing")
        return self

@lru_cache
def get_settings() -> Settings:
    return Settings()
```

```python
# backend/app/main.py
from fastapi import FastAPI
from app.api.health import router as health_router

app = FastAPI(title="Local Face Access Control", docs_url=None, redoc_url=None)
app.include_router(health_router, prefix="/api/health", tags=["health"])
```

Add exact runtime/dev dependencies and Ruff/mypy/pytest configuration to `backend/pyproject.toml`. Add Python, Node, model weights, keys, `.env`, encrypted media, and test artifacts to `.gitignore`. Document every setting without real secrets in `.env.example`.

- [ ] **Step 4: Run quality gates**

Run: `cd backend; python -m pytest -v; python -m ruff check .; python -m mypy app`

Expected: all tests PASS and both static checks exit 0.

- [ ] **Step 5: Commit the bootable API**

```bash
git add backend .gitignore .env.example
git commit -m "feat: scaffold offline access control API"
```

### Task 2: Database Schema and Migrations

**Files:**
- Create: `backend/app/core/database.py`
- Create: `backend/app/domain/enums.py`
- Create: `backend/app/domain/models.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/0001_initial.py`
- Create: `backend/tests/test_database.py`

- [ ] **Step 1: Write schema invariants as failing tests**

```python
async def test_employee_number_and_event_request_key_are_unique(session):
    session.add_all([Employee(employee_no="E001", name="A"), Employee(employee_no="E001", name="B")])
    with pytest.raises(IntegrityError):
        await session.commit()

def test_persisted_enum_values_are_stable():
    assert AccessResult.GRANTED.value == "granted"
    assert AccessResult.UNLOCK_FAILED.value == "unlock_failed"
    assert EventSource.REMOTE.value == "remote"
```

- [ ] **Step 2: Verify the schema tests fail**

Run: `cd backend; python -m pytest tests/test_database.py -v`

Expected: FAIL because `Employee`, `AccessResult`, and migration tables do not exist.

- [ ] **Step 3: Implement entities and initial migration**

```python
# backend/app/domain/enums.py
from enum import StrEnum
class Role(StrEnum): SYSTEM_ADMIN = "system_admin"; ACCESS_ADMIN = "access_admin"
class AccessResult(StrEnum): GRANTED = "granted"; DENIED = "denied"; LIVENESS_FAILED = "liveness_failed"; UNKNOWN = "unknown"; UNLOCK_FAILED = "unlock_failed"
class EventSource(StrEnum): FACE = "face"; REMOTE = "remote"
```

Define typed SQLAlchemy models for `Admin`, `Session`, `Employee`, `FaceTemplate`, `Door`, `Device`, `AccessGrant`, `AccessEvent`, `UnlockAttempt`, `Setting`, and `AuditEvent`. Use UUID primary keys, UTC timestamps, foreign keys, explicit unique constraints, and indexes for employee number, active templates, event time/result/person, session token hash, and unlock idempotency key. `AuditEvent` has no update/delete repository method.

- [ ] **Step 4: Apply and reverse the migration against PostgreSQL**

Run: `docker compose up -d db; cd backend; alembic upgrade head; alembic downgrade base; alembic upgrade head; python -m pytest tests/test_database.py -v`

Expected: migration commands exit 0 and tests PASS.

- [ ] **Step 5: Commit the schema**

```bash
git add backend/app/core/database.py backend/app/domain backend/alembic* backend/tests/test_database.py
git commit -m "feat: add access control data model"
```

### Task 3: Encryption, Media Storage, and Retention

**Files:**
- Create: `backend/app/core/crypto.py`
- Create: `backend/app/media/storage.py`
- Create: `backend/app/media/retention.py`
- Create: `backend/tests/media/test_storage.py`
- Create: `backend/tests/media/test_retention.py`

- [ ] **Step 1: Write failing encryption and deletion tests**

```python
def test_encrypted_store_never_writes_plaintext(tmp_path):
    store = EncryptedMediaStore(tmp_path, AESGCMCipher(b"k" * 32))
    object_id = store.put(b"recognizable-image", "image/jpeg")
    raw = (tmp_path / object_id).read_bytes()
    assert b"recognizable-image" not in raw
    assert store.get(object_id).content == b"recognizable-image"

async def test_employee_purge_removes_templates_and_images(session, store, employee):
    await purge_employee_biometrics(session, store, employee.id)
    assert await template_count(session, employee.id) == 0
    assert not store.exists(employee.registration_object_id)
```

- [ ] **Step 2: Verify tests fail before storage exists**

Run: `cd backend; python -m pytest tests/media -v`

Expected: FAIL with missing `EncryptedMediaStore` and `purge_employee_biometrics`.

- [ ] **Step 3: Implement a versioned AES-GCM envelope**

```python
class AESGCMCipher:
    VERSION = b"FAC1"
    def __init__(self, key: bytes):
        if len(key) != 32: raise ValueError("AES-256 key must be 32 bytes")
        self._aes = AESGCM(key)
    def encrypt(self, plaintext: bytes, aad: bytes) -> bytes:
        nonce = os.urandom(12)
        return self.VERSION + nonce + self._aes.encrypt(nonce, plaintext, aad)
    def decrypt(self, payload: bytes, aad: bytes) -> bytes:
        if payload[:4] != self.VERSION: raise ValueError("unsupported envelope")
        return self._aes.decrypt(payload[4:16], payload[16:], aad)
```

Use random UUID object names, atomic rename, fixed storage-root containment checks, authenticated MIME metadata, and no direct static serving. Implement `delete_expired_captures(now)` and `purge_employee_biometrics(employee_id)` as idempotent operations; commit database deletion only after file deletion succeeds or the object is already absent.

- [ ] **Step 4: Run media tests and privacy scan**

Run: `cd backend; python -m pytest tests/media -v; python ../scripts/privacy_scan.py .`

Expected: PASS; scan reports no image, model, key, or biometric artifacts.

- [ ] **Step 5: Commit encrypted storage**

```bash
git add backend/app/core/crypto.py backend/app/media backend/tests/media scripts/privacy_scan.py
git commit -m "feat: encrypt biometric media and enforce retention"
```

### Task 4: Authentication, RBAC, and Append-Only Audit

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/app/auth/service.py`
- Create: `backend/app/audit/service.py`
- Create: `backend/app/api/auth.py`
- Create: `backend/tests/auth/test_auth.py`
- Create: `backend/tests/auth/test_rbac.py`
- Create: `scripts/create_admin.py`

- [ ] **Step 1: Write failing session and role tests**

```python
async def test_access_admin_cannot_disable_liveness(client, access_admin_cookie):
    response = await client.patch("/api/settings/security", json={"liveness_enabled": False}, cookies=access_admin_cookie)
    assert response.status_code == 403

async def test_remote_unlock_requires_recent_session(client, expired_cookie):
    response = await client.post("/api/access/remote-unlock", json={"door_id": str(DOOR_ID), "reason": "identity verified"}, cookies=expired_cookie)
    assert response.status_code == 401
```

- [ ] **Step 2: Run tests and confirm authorization is absent**

Run: `cd backend; python -m pytest tests/auth -v`

Expected: FAIL because auth routes and dependencies are missing.

- [ ] **Step 3: Implement opaque sessions and role dependencies**

Hash passwords with Argon2id. Generate 32-byte random session tokens, store only SHA-256 token hashes, expire sessions after 30 minutes idle and 8 hours absolute, rotate on login, and set `HttpOnly`, `SameSite=Strict`, configurable `Secure` cookies. Provide `require_role(Role.SYSTEM_ADMIN)` and `require_any_role(...)`. Audit login failures by normalized username and source address without storing passwords or tokens.

```python
async def append_audit(session, actor_id, action, target_type, target_id, details):
    event = AuditEvent(actor_id=actor_id, action=action, target_type=target_type,
                       target_id=target_id, details=redact(details))
    session.add(event)
    await session.flush()
    return event
```

- [ ] **Step 4: Run auth tests**

Run: `cd backend; python -m pytest tests/auth -v`

Expected: PASS, including login, logout, expiry, cookie flags, role denial, and audit assertions.

- [ ] **Step 5: Commit authentication and audit**

```bash
git add backend/app/core/security.py backend/app/auth backend/app/audit backend/app/api/auth.py backend/tests/auth scripts/create_admin.py
git commit -m "feat: add audited administrator authentication"
```

### Task 5: Personnel Lifecycle and Enrollment Validation

**Files:**
- Create: `backend/app/people/repository.py`
- Create: `backend/app/people/service.py`
- Create: `backend/app/recognition/quality.py`
- Create: `backend/app/api/people.py`
- Create: `backend/tests/people/test_service.py`
- Create: `backend/tests/people/test_api.py`

- [ ] **Step 1: Write failing lifecycle and upload tests**

```python
async def test_deleting_employee_purges_biometrics_but_keeps_redacted_events(service, employee):
    await service.delete(employee.id, actor_id=ADMIN_ID)
    assert await service.get(employee.id) is None
    assert await event_subject(employee.id) == "deleted employee"

async def test_enrollment_rejects_multiple_faces(client, admin_cookie, two_face_jpeg):
    response = await client.post(f"/api/people/{PERSON_ID}/enrollments", files={"image": ("x.jpg", two_face_jpeg, "image/jpeg")}, data={"source": "upload"}, cookies=admin_cookie)
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "face_count_invalid"
```

- [ ] **Step 2: Verify personnel tests fail**

Run: `cd backend; python -m pytest tests/people -v`

Expected: FAIL because the people service and routes do not exist.

- [ ] **Step 3: Implement CRUD and strict image validation**

Accept JPEG/PNG only, maximum 8 MiB and 20 megapixels, decode in a bounded worker, require exactly one face, minimum face size 112x112, configurable blur/pose/occlusion gates, and mark source as `camera` or `upload`. Before insertion, compare the embedding against all other active employees; return `possible_duplicate` with an opaque review token, never another employee's details to an access administrator.

```python
@dataclass(frozen=True)
class QualityResult:
    accepted: bool
    code: str
    face_box: tuple[int, int, int, int] | None
    metrics: dict[str, float]
```

- [ ] **Step 4: Run people tests and API schema checks**

Run: `cd backend; python -m pytest tests/people -v`

Expected: PASS for create/edit/disable/delete, camera/upload source, malformed images, multiple faces, quality failure, duplicate warning, encryption, purge, and audit.

- [ ] **Step 5: Commit personnel management**

```bash
git add backend/app/people backend/app/recognition/quality.py backend/app/api/people.py backend/tests/people
git commit -m "feat: add secure personnel enrollment"
```

### Task 6: Recognition Interfaces, ONNX Adapters, and Local Index

**Files:**
- Create: `backend/app/recognition/interfaces.py`
- Create: `backend/app/recognition/opencv_onnx.py`
- Create: `backend/app/recognition/index.py`
- Create: `backend/tests/recognition/test_index.py`
- Create: `backend/tests/recognition/test_engine.py`
- Create: `models/manifest.example.json`
- Create: `scripts/import_models.py`
- Create: `docs/model-sources.md`

- [ ] **Step 1: Write failing deterministic recognition tests**

```python
def test_index_rejects_below_threshold():
    index = FaceIndex(threshold=0.60)
    index.replace([IndexedTemplate("p1", "t1", np.array([1.0, 0.0], np.float32))])
    assert index.search(np.array([0.5, 0.866], np.float32)) is None

def test_manifest_rejects_wrong_hash(tmp_path):
    manifest = ModelManifest.single("embedder.onnx", "0" * 64, "Apache-2.0")
    (tmp_path / "embedder.onnx").write_bytes(b"wrong")
    with pytest.raises(ModelIntegrityError): verify_models(tmp_path, manifest)
```

- [ ] **Step 2: Verify recognition tests fail**

Run: `cd backend; python -m pytest tests/recognition/test_index.py tests/recognition/test_engine.py -v`

Expected: FAIL with missing recognition interfaces/index.

- [ ] **Step 3: Implement typed engine and normalized cosine search**

```python
class RecognitionEngine(Protocol):
    def inspect(self, frame: NDArray[np.uint8]) -> InspectionResult: ...
    def embed(self, aligned_face: NDArray[np.uint8]) -> NDArray[np.float32]: ...
    def check_liveness(self, face: NDArray[np.uint8]) -> LivenessResult: ...

@dataclass(frozen=True)
class Match:
    person_id: UUID
    template_id: UUID
    similarity: float
```

Normalize embeddings on insertion and query, choose the highest cosine similarity, and return no identity below threshold. Serialize encrypted float32 embeddings with model/version metadata. The ONNX adapter must use local paths only and disable graph downloads or custom remote code.

`scripts/import_models.py --package <directory> --manifest <json>` verifies SHA-256 and declared license metadata before atomically copying files. `models/manifest.example.json` contains schema-valid example names and fake hashes only; `docs/model-sources.md` requires security/legal approval and records source URL, upstream revision, license, file hash, input normalization, output meaning, and test dataset. Do not commit model weights.

- [ ] **Step 4: Run recognition and model-import tests**

Run: `cd backend; python -m pytest tests/recognition -v`

Expected: PASS for normalization, threshold boundary, tie behavior, empty index, replacement, corrupted model, wrong hash, and offline-only session configuration.

- [ ] **Step 5: Commit recognition boundaries**

```bash
git add backend/app/recognition backend/tests/recognition models scripts/import_models.py docs/model-sources.md
git commit -m "feat: add offline recognition engine and face index"
```

### Task 7: Camera Worker and Fail-Closed Liveness Flow

**Files:**
- Create: `backend/app/recognition/worker.py`
- Create: `backend/tests/recognition/test_worker.py`
- Modify: `backend/app/core/config.py`

- [ ] **Step 1: Write failing worker-state tests**

```python
async def test_liveness_error_never_emits_candidate(worker, fake_engine, sink):
    fake_engine.liveness_error = RuntimeError("model unavailable")
    await worker.process_frame(valid_frame())
    assert sink.candidates == []
    assert sink.health.liveness == "failed"

async def test_same_track_is_cooled_down(worker, sink):
    await worker.process_frame(valid_frame(track_id="7"))
    await worker.process_frame(valid_frame(track_id="7"))
    assert len(sink.candidates) == 1
```

- [ ] **Step 2: Run worker tests and observe failure**

Run: `cd backend; python -m pytest tests/recognition/test_worker.py -v`

Expected: FAIL because `RecognitionWorker` is missing.

- [ ] **Step 3: Implement a bounded frame loop and explicit health state**

Use a capture thread with a queue size of one so stale frames are dropped. Reconnect USB/RTSP sources with capped exponential backoff. Process a track only after consecutive quality-valid frames, require liveness when enabled, and apply configurable 5-second track cooldown. Report camera, detector, embedder, liveness, model version, latency, and last-success timestamps separately.

Publish a separately rate-limited preview frame at no more than 5 FPS to an in-memory latest-frame slot. The preview is JPEG-encoded at bounded dimensions, contains no identity label, is never persisted by the worker, and is exposed only through the authenticated API added in Task 10. Camera failure replaces it with an explicit offline state rather than replaying an old frame.

```python
if settings.environment == "production" and not settings.liveness_enabled:
    raise UnsafeConfiguration("production recognition requires liveness")
try:
    live = engine.check_liveness(face)
except Exception as exc:
    health.fail("liveness", exc)
    return
if not live.accepted:
    await sink.rejected("liveness_failed", live.score)
    return
```

- [ ] **Step 4: Run worker tests**

Run: `cd backend; python -m pytest tests/recognition/test_worker.py -v`

Expected: PASS for disconnect/reconnect, stale-frame dropping, quality rejection, liveness rejection/error, cooldown, and health transitions.

- [ ] **Step 5: Commit the recognition worker**

```bash
git add backend/app/recognition/worker.py backend/app/core/config.py backend/tests/recognition/test_worker.py
git commit -m "feat: add fail-closed camera recognition worker"
```

### Task 8: Access Policy and Recognition Event Orchestration

**Files:**
- Create: `backend/app/access/policy.py`
- Create: `backend/app/access/orchestrator.py`
- Create: `backend/app/api/access.py`
- Create: `backend/tests/access/test_policy.py`
- Create: `backend/tests/access/test_orchestrator.py`

- [ ] **Step 1: Write failing authorization and outage tests**

```python
@pytest.mark.parametrize("state", ["disabled", "deleted", "expired"])
def test_invalid_employee_is_denied(state, policy_context):
    assert decide(policy_context.employee(state=state), policy_context.now).allowed is False

async def test_database_failure_never_calls_unlock(orchestrator, door):
    orchestrator.repository.fail_reads = True
    with pytest.raises(AuthorizationUnavailable):
        await orchestrator.handle(candidate())
    door.unlock.assert_not_awaited()
```

- [ ] **Step 2: Verify access tests fail**

Run: `cd backend; python -m pytest tests/access/test_policy.py tests/access/test_orchestrator.py -v`

Expected: FAIL because policy and orchestrator are missing.

- [ ] **Step 3: Implement explicit decisions and event states**

```python
@dataclass(frozen=True)
class AccessDecision:
    allowed: bool
    reason: str

def decide(employee, grant, now) -> AccessDecision:
    if employee is None or not employee.active: return AccessDecision(False, "employee_inactive")
    if employee.valid_until and employee.valid_until < now: return AccessDecision(False, "employee_expired")
    if grant is None or not grant.allows(now): return AccessDecision(False, "permission_denied")
    return AccessDecision(True, "authorized")
```

The orchestrator loads current database state for every candidate, creates an access event, calls the door only for allowed decisions, then records a separate unlock attempt. Database read failure raises `AuthorizationUnavailable`; it must not consult a stale grant cache. Unknown/denied events may enter a bounded encrypted spool only after ensuring no unlock command was issued.

- [ ] **Step 4: Run access tests**

Run: `cd backend; python -m pytest tests/access -v`

Expected: PASS for active, disabled, expired, deleted, outside schedule, below threshold, duplicate event, database outage, and event-state transitions.

- [ ] **Step 5: Commit authorization flow**

```bash
git add backend/app/access backend/app/api/access.py backend/tests/access
git commit -m "feat: enforce fail-closed access decisions"
```

### Task 9: Door Adapter, Idempotent Unlock, and Remote Unlock

**Files:**
- Create: `backend/app/doors/interfaces.py`
- Create: `backend/app/doors/mock.py`
- Create: `backend/app/doors/factory.py`
- Create: `backend/tests/doors/test_mock.py`
- Create: `backend/tests/access/test_remote_unlock.py`
- Modify: `backend/app/api/access.py`

- [ ] **Step 1: Write failing controller confirmation tests**

```python
async def test_sent_command_is_not_reported_as_opened():
    door = MockDoorController(mode="timeout")
    result = await door.unlock(UnlockCommand(idempotency_key="event-1", door_id=DOOR_ID))
    assert result.confirmed is False
    assert result.status == "timeout"

async def test_remote_unlock_requires_reason(client, access_admin_cookie):
    response = await client.post("/api/access/remote-unlock", json={"door_id": str(DOOR_ID), "reason": ""}, cookies=access_admin_cookie)
    assert response.status_code == 422
```

- [ ] **Step 2: Run controller tests and verify failure**

Run: `cd backend; python -m pytest tests/doors tests/access/test_remote_unlock.py -v`

Expected: FAIL because controller implementations and endpoint behavior are absent.

- [ ] **Step 3: Implement the hardware contract and simulator**

```python
class DoorController(Protocol):
    async def health(self) -> DoorHealth: ...
    async def unlock(self, command: UnlockCommand) -> UnlockResult: ...

@dataclass(frozen=True)
class UnlockResult:
    confirmed: bool
    status: Literal["opened", "rejected", "timeout", "offline"]
    controller_reference: str | None = None
```

The mock supports environment-selected modes `success`, `reject`, `timeout`, and `offline`, plus deterministic latency. Cache completed results by idempotency key for the controller timeout window. Remote unlock requires a 5-200 character reason, a non-expired administrator session, current door health display, confirmation in the UI, and a dedicated audit event. It creates `EventSource.REMOTE`, never `FACE`.

- [ ] **Step 4: Run door and remote-unlock tests**

Run: `cd backend; python -m pytest tests/doors tests/access/test_remote_unlock.py -v`

Expected: PASS for each simulator mode, retries with the same key, different keys, role checks, reason validation, audit, and correct source.

- [ ] **Step 5: Commit device control**

```bash
git add backend/app/doors backend/app/api/access.py backend/tests/doors backend/tests/access/test_remote_unlock.py
git commit -m "feat: add audited idempotent door control"
```

### Task 10: Events, Settings, Health, and Scheduled Cleanup APIs

**Files:**
- Create: `backend/app/api/events.py`
- Create: `backend/app/api/settings.py`
- Modify: `backend/app/api/health.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/api/test_events.py`
- Create: `backend/tests/api/test_settings.py`
- Create: `backend/tests/api/test_health.py`

- [ ] **Step 1: Write failing filter, redaction, and safety tests**

```python
async def test_unknown_event_does_not_expose_nearest_person(client, access_admin_cookie):
    body = (await client.get("/api/events?result=unknown", cookies=access_admin_cookie)).json()
    assert "candidate_person_id" not in body["items"][0]

async def test_retention_cannot_exceed_30_days(client, system_admin_cookie):
    response = await client.patch("/api/settings/retention", json={"capture_retention_days": 31}, cookies=system_admin_cookie)
    assert response.status_code == 422
```

- [ ] **Step 2: Run API tests and verify failure**

Run: `cd backend; python -m pytest tests/api -v`

Expected: FAIL because event/settings readiness APIs are incomplete.

- [ ] **Step 3: Implement paginated APIs and component readiness**

Events support cursor pagination and filters for UTC time range, person, result, source, and door. Responses include signed, short-lived media API URLs only when the caller is authorized. Security setting changes require system-admin role, validate safe ranges, publish an index/worker refresh revision, and append before/after audit values with secrets redacted.

Expose `/api/access/preview` as an authenticated, no-store MJPEG stream backed by the worker's latest-frame slot. Limit concurrent viewers and frame rate, return `503 camera_offline` before streaming when no current frame exists, stop promptly on client disconnect, and never include the preview in access-event storage. Add API tests proving anonymous requests receive 401 and stale frames are not served after camera disconnect.

Return readiness as independent components:

```json
{"status":"degraded","components":{"database":"ready","camera":"offline","detector":"ready","embedder":"ready","liveness":"ready","door":"offline"}}
```

Wire a retention command callable by a dedicated daily container and ensure concurrent executions use a PostgreSQL advisory lock.

- [ ] **Step 4: Run API and complete backend suites**

Run: `cd backend; python -m pytest -v; python -m ruff check .; python -m mypy app`

Expected: all checks PASS.

- [ ] **Step 5: Commit operational APIs**

```bash
git add backend/app/api backend/app/main.py backend/tests/api
git commit -m "feat: add event settings and readiness APIs"
```

### Task 11: Vue Administration Application

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/stores/session.ts`
- Create: `frontend/src/router/index.ts`
- Create: `frontend/src/views/LiveAccessView.vue`
- Create: `frontend/src/views/PeopleView.vue`
- Create: `frontend/src/views/EnrollmentView.vue`
- Create: `frontend/src/views/EventsView.vue`
- Create: `frontend/src/views/SettingsView.vue`
- Create: `frontend/src/components/DeviceStatus.vue`
- Create: `frontend/src/components/RemoteUnlockDialog.vue`
- Create: `frontend/src/styles/tokens.css`
- Create: `frontend/src/styles/global.css`
- Create: `frontend/tests/remote-unlock.spec.ts`
- Create: `frontend/tests/permissions.spec.ts`

- [ ] **Step 1: Write failing UI tests for the riskiest workflows**

```ts
test('remote unlock requires confirmation and reason', async ({ page }) => {
  await page.goto('/live');
  await page.getByRole('button', { name: '远程开门' }).click();
  await expect(page.getByRole('button', { name: '确认开门' })).toBeDisabled();
  await page.getByLabel('开门原因').fill('已通过人工核验');
  await page.getByRole('button', { name: '确认开门' }).click();
  await expect(page.getByText('控制器已确认开门')).toBeVisible();
});

test('access administrator cannot see unsafe settings', async ({ page }) => {
  await loginAs(page, 'access_admin');
  await page.goto('/settings');
  await expect(page.getByLabel('关闭活体检测')).toHaveCount(0);
});
```

- [ ] **Step 2: Run tests and verify the application is missing**

Run: `cd frontend; npm ci; npx playwright test`

Expected: FAIL because the routes and controls do not exist.

- [ ] **Step 3: Implement the compact operations UI**

Use a fixed left navigation on desktop and a compact drawer on mobile. The first screen is the live access workspace, not a landing page. Show the camera feed unframed in the main work area, a stable device-status strip, and a dense recent-event list. Use Lucide icons for familiar actions with tooltips. Use tables for people/events, a focused enrollment workflow for camera/upload quality feedback, and explicit empty/loading/error/offline states.

`client.ts` uses same-origin `/api`, includes credentials, converts structured API errors into typed errors, and never retries unlock POSTs without preserving the server-issued idempotency key. Session expiry redirects to login. Route metadata removes Settings security controls for `access_admin`; the API remains the final authority.

- [ ] **Step 4: Run unit, browser, and production build checks**

Run: `cd frontend; npm run test:unit; npx playwright test; npm run build`

Expected: all tests PASS and `dist/` builds without TypeScript errors.

- [ ] **Step 5: Commit the administration UI**

```bash
git add frontend
git commit -m "feat: add face access administration console"
```

### Task 12: Offline Deployment, Fault Drills, and Acceptance Documentation

**Files:**
- Create: `docker-compose.yml`
- Create: `deploy/nginx.conf`
- Create: `deploy/entrypoint-api.sh`
- Create: `deploy/entrypoint-api.ps1`
- Create: `docs/operations.md`
- Create: `docs/hardware-adapters.md`
- Create: `README.md`
- Create: `backend/tests/system/test_faults.py`
- Create: `backend/tests/system/test_retention_job.py`

- [ ] **Step 1: Write failing system contract tests**

```python
async def test_camera_failure_degrades_readiness_but_api_stays_live(system):
    await system.camera.disconnect()
    assert (await system.get("/api/health/live")).status_code == 200
    readiness = (await system.get("/api/health/ready")).json()
    assert readiness["status"] == "degraded"
    assert readiness["components"]["camera"] == "offline"

async def test_database_outage_blocks_automatic_unlock(system):
    await system.database.stop()
    await system.worker.submit_known_face()
    assert system.door.unlock_count == 0
```

- [ ] **Step 2: Run system tests before deployment wiring**

Run: `cd backend; python -m pytest tests/system -v`

Expected: FAIL because Compose services and fault controls are not wired.

- [ ] **Step 3: Implement production Compose and offline operations**

Define `db`, `api`, `worker`, `web`, and daily `retention` services with named volumes, internal networks, health checks, restart policies, read-only root filesystems where possible, dropped Linux capabilities, explicit camera/model/media mounts, and no cloud dependencies. API migration runs once before serving. Worker starts only after database/API readiness but independently reconnects the camera.

`docs/operations.md` gives exact commands for offline image import, key generation, first administrator creation, migrations, backup/restore with matching key, model import/verification, camera selection, threshold calibration, log collection, retention execution, and rollback. `docs/hardware-adapters.md` defines how a real adapter maps health/unlock/confirmation/idempotency and states that fire/egress wiring is outside software scope.

- [ ] **Step 4: Execute the full verification matrix**

Run:

```bash
docker compose config
docker compose build --pull=false
docker compose up -d
docker compose ps
cd backend && python -m pytest -v && python -m ruff check . && python -m mypy app
cd ../frontend && npm run test:unit && npx playwright test && npm run build
```

Expected: Compose config/build succeed without network model downloads; all services become healthy or explicitly degraded only for absent development camera; all tests and builds PASS.

Manually execute and record three gates in `docs/operations.md`: (1) recognition-only with no unlock adapter enabled, (2) mock controller including reject/timeout/offline modes, and (3) real controller after its separate adapter is implemented. For the deployment camera, record p95 decision latency (target <=1.5 s), registered-person pass rate (target >=95%), zero unlocks for the agreed unregistered validation set, and liveness results against live, print, phone image, and replay samples.

- [ ] **Step 5: Commit the deployable MVP**

```bash
git add docker-compose.yml deploy docs README.md backend/tests/system
git commit -m "feat: package offline single-door access control MVP"
```

## Final Verification

- [ ] Run `git status --short` and confirm only intentional files remain.
- [ ] Run `rg -n "TBD|TODO|implement later|fill in|download.*http" . -g '!docs/superpowers/plans/*'` and resolve every production-code hit.
- [ ] Run the complete backend, frontend, privacy-scan, migration, Compose, and browser commands from Task 12 again from a clean checkout.
- [ ] Confirm the image and model directories contain no committed employee photos, captures, embeddings, keys, or model weights.
- [ ] Confirm every access event distinguishes recognition result, authorization result, unlock request, and controller confirmation.
- [ ] Confirm production startup fails when liveness is disabled, the encryption key is absent, a model hash is wrong, or the database schema is behind.
- [ ] Record the exact camera, CPU/GPU, model revisions, thresholds, dataset counts, latency percentiles, pass rate, unknown-person results, and spoof-test results in the site acceptance report before enabling a real lock.
