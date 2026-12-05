import asyncio
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_db_session
from app.core.security import hash_password
from app.infrastructure.database.base import Base
from app.infrastructure.storage.local import LocalStorage
from app.main import app
from app.modules.auth.models import User
from app.modules.ingestion.models import IngestionJob
from app.modules.workspaces.models import Workspace, WorkspaceMembership


class FakeSearchClient:
    def __init__(self, response: dict[str, object], raise_on_search: bool = False) -> None:
        self.response = response
        self.raise_on_search = raise_on_search
        self.requests: list[dict[str, object]] = []

    def search(self, *, index: str, body: dict[str, object]) -> dict[str, object]:
        if self.raise_on_search:
            raise ConnectionError("OpenSearch unavailable")
        self.requests.append({"index": index, "body": body})
        return self.response

    def close(self) -> None:
        return None


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory) -> TestClient:
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def initialize_database() -> None:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    asyncio.run(initialize_database())

    async def override_db_session() -> AsyncSession:
        async with session_factory() as session:
            yield session

    app.state.test_session_factory = session_factory
    app.dependency_overrides[get_db_session] = override_db_session
    with TestClient(app) as test_client:
        app.state.storage = LocalStorage(tmp_path_factory.mktemp("document-storage"))
        yield test_client

    app.dependency_overrides.clear()
    del app.state.test_session_factory
    asyncio.run(engine.dispose())


def test_register_hashes_password_and_excludes_it_from_response(client: TestClient) -> None:
    password = "correct-horse-battery-staple"
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "new-user@example.com", "password": password},
    )

    assert response.status_code == 201
    assert "password" not in response.json()
    assert "password_hash" not in response.json()

    async def read_user() -> User | None:
        async with client.app.state.test_session_factory() as session:
            return await session.scalar(
                select(User).where(User.email == "new-user@example.com")
            )

    stored_user = asyncio.run(read_user())
    assert stored_user is not None
    assert stored_user.password_hash != password
    assert stored_user.password_hash.startswith("$argon2")


def test_login_returns_token_and_me_requires_it(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-staple"},
    )

    assert response.status_code == 200
    token = response.json()["access_token"]
    assert response.json()["token_type"] == "bearer"

    authenticated = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert authenticated.status_code == 200
    assert authenticated.json()["email"] == "new-user@example.com"

    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not-a-valid-token"},
    ).status_code == 401


def test_invalid_credentials_are_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "wrong-password"},
    )

    assert response.status_code == 401


def test_inactive_user_cannot_login(client: TestClient) -> None:
    async def create_inactive_user() -> None:
        async with client.app.state.test_session_factory() as session:
            session.add(
                User(
                    email="inactive@example.com",
                    password_hash=hash_password("inactive-password"),
                    is_active=False,
                )
            )
            await session.commit()

    asyncio.run(create_inactive_user())
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": "inactive-password"},
    )

    assert response.status_code == 401


def test_workspace_access_requires_membership(client: TestClient) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-staple"},
    )
    token = login_response.json()["access_token"]

    async def create_workspace() -> tuple[Workspace, Workspace]:
        async with client.app.state.test_session_factory() as session:
            user = await session.scalar(select(User).where(User.email == "new-user@example.com"))
            member_workspace = Workspace(name="Member workspace", slug="member-workspace")
            other_workspace = Workspace(name="Other workspace", slug="other-workspace")
            session.add_all([member_workspace, other_workspace])
            await session.flush()
            session.add(
                WorkspaceMembership(
                    workspace_id=member_workspace.id,
                    user_id=user.id,
                    role="owner",
                )
            )
            await session.commit()
            return member_workspace, other_workspace

    member_workspace, other_workspace = asyncio.run(create_workspace())
    headers = {"Authorization": f"Bearer {token}"}

    allowed = client.get(
        f"/api/v1/workspaces/{member_workspace.id}/access", headers=headers
    )
    denied = client.get(f"/api/v1/workspaces/{other_workspace.id}/access", headers=headers)

    assert allowed.status_code == 200
    assert allowed.json()["role"] == "owner"
    assert denied.status_code == 403


def test_workspace_document_upload_and_crud(client: TestClient) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-staple"},
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    workspace_response = client.post(
        "/api/v1/workspaces",
        json={"name": "Documents workspace", "slug": "documents-workspace"},
        headers=headers,
    )
    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    upload_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents/upload",
        headers=headers,
        files={"file": ("notes.txt", b"hello rag", "text/plain")},
    )
    assert upload_response.status_code == 201
    document = upload_response.json()
    document_id = document["id"]
    assert document["filename"] == "notes.txt"
    assert document["size_bytes"] == 9
    assert "storage_key" not in document
    assert document["ingestion_job_id"]

    async def read_ingestion_job() -> IngestionJob | None:
        async with client.app.state.test_session_factory() as session:
            return await session.scalar(
                select(IngestionJob).where(IngestionJob.document_id == UUID(document_id))
            )

    ingestion_job = asyncio.run(read_ingestion_job())
    assert ingestion_job is not None
    job_response = client.get(
        f"/api/v1/ingestion/jobs/{ingestion_job.id}", headers=headers
    )
    assert job_response.status_code == 200
    assert job_response.json()["status"] == "pending"
    assert job_response.json()["document_id"] == document_id

    listed = client.get(f"/api/v1/workspaces/{workspace_id}/documents", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    updated = client.patch(
        f"/api/v1/workspaces/{workspace_id}/documents/{document_id}",
        headers=headers,
        json={"filename": "renamed.txt"},
    )
    assert updated.status_code == 200
    assert updated.json()["filename"] == "renamed.txt"

    changed_extension = client.patch(
        f"/api/v1/workspaces/{workspace_id}/documents/{document_id}",
        headers=headers,
        json={"filename": "renamed.pdf"},
    )
    assert changed_extension.status_code == 422

    deleted = client.delete(
        f"/api/v1/workspaces/{workspace_id}/documents/{document_id}",
        headers=headers,
    )
    assert deleted.status_code == 204

    unsupported = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents/upload",
        headers=headers,
        files={"file": ("malware.exe", b"not allowed", "application/octet-stream")},
    )
    assert unsupported.status_code == 415


def test_document_upload_validation_and_workspace_isolation(client: TestClient) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-staple"},
    )
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    workspace_response = client.post(
        "/api/v1/workspaces",
        json={"name": "Validation workspace", "slug": "validation-workspace"},
        headers=headers,
    )
    workspace_id = workspace_response.json()["id"]

    async def create_unshared_workspace() -> Workspace:
        async with client.app.state.test_session_factory() as session:
            other_workspace = Workspace(name="Private workspace", slug="private-workspace")
            session.add(other_workspace)
            await session.commit()
            return other_workspace

    other_workspace_id = str(asyncio.run(create_unshared_workspace()).id)

    empty = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents/upload",
        headers=headers,
        files={"file": ("empty.txt", b"", "text/plain")},
    )
    assert empty.status_code == 422

    mismatched_type = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents/upload",
        headers=headers,
        files={"file": ("notes.pdf", b"plain text", "application/pdf")},
    )
    assert mismatched_type.status_code == 415

    oversized = client.post(
        f"/api/v1/workspaces/{workspace_id}/documents/upload",
        headers=headers,
        files={"file": ("large.txt", b"x" * (10 * 1024 * 1024 + 1), "text/plain")},
    )
    assert oversized.status_code == 413

    denied = client.get(
        f"/api/v1/workspaces/{other_workspace_id}/documents", headers=headers
    )
    assert denied.status_code == 403


def test_workspace_search_and_chat_use_authorized_opensearch_chunks(client: TestClient) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-staple"},
    )
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}
    workspace_response = client.post(
        "/api/v1/workspaces",
        json={"name": "Search workspace", "slug": "search-workspace"},
        headers=headers,
    )
    workspace_id = workspace_response.json()["id"]
    fake_client = FakeSearchClient(
        {
            "hits": {
                "hits": [
                    {
                        "_id": "chunk-1",
                        "_score": 0.91,
                        "_source": {
                            "chunk_id": "chunk-1",
                            "document_id": "document-1",
                            "workspace_id": workspace_id,
                            "filename": "policy.txt",
                            "content": "The retention period is seven years.",
                            "metadata": {"page_number": 1},
                        },
                    }
                ]
            }
        }
    )
    client.app.state.opensearch_client = fake_client

    search_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/search",
        headers=headers,
        json={"query": "retention period", "top_k": 3},
    )
    assert search_response.status_code == 200
    assert search_response.json()["results"][0]["filename"] == "policy.txt"
    assert search_response.json()["degraded"] is False
    body = fake_client.requests[0]["body"]
    assert str(workspace_id) in str(body)

    chat_response = client.post(
        f"/api/v1/workspaces/{workspace_id}/chat",
        headers=headers,
        json={"question": "What is the retention period?"},
    )
    assert chat_response.status_code == 200
    assert "seven years" in chat_response.json()["answer"]
    assert chat_response.json()["citations"][0]["filename"] == "policy.txt"


def test_retrieval_requires_workspace_membership_and_has_safe_fallback(client: TestClient) -> None:
    login_response = client.post(
        "/api/v1/auth/login",
        json={"email": "new-user@example.com", "password": "correct-horse-battery-staple"},
    )
    headers = {"Authorization": f"Bearer {login_response.json()['access_token']}"}

    async def create_private_workspace() -> Workspace:
        async with client.app.state.test_session_factory() as session:
            workspace = Workspace(name="Search private", slug="search-private")
            session.add(workspace)
            await session.commit()
            return workspace

    private_workspace = asyncio.run(create_private_workspace())
    denied = client.post(
        f"/api/v1/workspaces/{private_workspace.id}/search",
        headers=headers,
        json={"query": "secret"},
    )
    assert denied.status_code == 403

    member_workspace = client.post(
        "/api/v1/workspaces",
        json={"name": "Fallback workspace", "slug": "fallback-workspace"},
        headers=headers,
    ).json()["id"]
    client.app.state.opensearch_client = FakeSearchClient({}, raise_on_search=True)
    fallback = client.post(
        f"/api/v1/workspaces/{member_workspace}/chat",
        headers=headers,
        json={"question": "What is here?"},
    )
    assert fallback.status_code == 200
    assert fallback.json()["degraded"] is True
    assert fallback.json()["citations"] == []
    assert "could not find indexed evidence" in fallback.json()["answer"]
