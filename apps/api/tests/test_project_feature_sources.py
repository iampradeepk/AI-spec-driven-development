from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.session import SessionFactory, engine
from app.main import app


@pytest_asyncio.fixture(autouse=True)
async def clean_database() -> AsyncIterator[None]:
    await clear_database()
    yield
    await clear_database()


async def clear_database() -> None:
    async with SessionFactory() as session:
        await session.execute(text("TRUNCATE TABLE projects, idempotency_records CASCADE"))
        await session.commit()
    await engine.dispose()


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    settings = Settings(storage_root=str(tmp_path))
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def create_project(client: TestClient) -> dict[str, object]:
    response = client.post(
        "/api/v1/projects",
        json={
            "name": "Guest Checkout",
            "description": "Reduce checkout friction",
            "owner": "Payments",
            "business_context": "Guests abandon account creation",
            "technology_stack": "Next.js, FastAPI, PostgreSQL",
        },
    )
    assert response.status_code == 201
    return response.json()


def create_feature(client: TestClient, project_id: str) -> dict[str, object]:
    response = client.post(
        f"/api/v1/projects/{project_id}/features",
        json={
            "name": "Post-order registration",
            "description": "Create an account after purchase",
            "jira_reference": "PAY-2184",
            "owner": "Checkout",
            "target_release": "2026-Q4",
        },
    )
    assert response.status_code == 201
    return response.json()


def test_project_crud_and_feature_count(client: TestClient) -> None:
    project = create_project(client)
    project_id = str(project["id"])

    empty_list = client.get("/api/v1/projects").json()
    assert empty_list["items"][0]["feature_count"] == 0

    feature = create_feature(client, project_id)
    assert feature["project_id"] == project_id
    assert feature["status"] == "DRAFT"

    projects = client.get("/api/v1/projects").json()
    assert projects["total"] == 1
    assert projects["items"][0]["feature_count"] == 1

    updated = client.patch(
        f"/api/v1/projects/{project_id}", json={"description": "Updated description"}
    )
    assert updated.status_code == 200
    assert updated.json()["description"] == "Updated description"


def test_missing_parent_returns_stable_error(client: TestClient) -> None:
    response = client.post(
        "/api/v1/projects/00000000-0000-0000-0000-000000000099/features",
        json={"name": "Orphan"},
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_manual_sources_are_ready_and_counted(client: TestClient) -> None:
    project = create_project(client)
    feature = create_feature(client, str(project["id"]))
    feature_id = str(feature["id"])

    response = client.post(
        f"/api/v1/features/{feature_id}/sources",
        json={
            "source_type": "JIRA_TEXT",
            "title": "PAY-2184",
            "content": "AC-1: A guest can register after placing an order.",
            "original_reference": "PAY-2184",
        },
    )
    assert response.status_code == 201
    assert response.json()["processing_status"] == "READY"

    sources = client.get(f"/api/v1/features/{feature_id}/sources").json()
    assert sources["total"] == 1
    assert sources["items"][0]["extracted_content"].startswith("AC-1")

    feature_response = client.get(f"/api/v1/features/{feature_id}")
    assert feature_response.status_code == 200


def test_text_upload_is_extracted_and_unsupported_type_is_rejected(client: TestClient) -> None:
    project = create_project(client)
    feature = create_feature(client, str(project["id"]))
    feature_id = str(feature["id"])

    upload = client.post(
        f"/api/v1/features/{feature_id}/sources/uploads",
        data={"title": "Requirements"},
        files={
            "file": (
                "requirements.md",
                b"# Requirements\nMust preserve the order.",
                "text/markdown",
            )
        },
    )
    assert upload.status_code == 201
    body = upload.json()
    assert body["processing_status"] == "READY"
    assert body["extracted_content"].startswith("# Requirements")
    assert body["metadata_json"]["size"] > 0

    unsupported = client.post(
        f"/api/v1/features/{feature_id}/sources/uploads",
        data={"title": "Archive"},
        files={"file": ("context.zip", b"not-a-zip", "application/zip")},
    )
    assert unsupported.status_code == 415
    assert unsupported.json()["error"]["code"] == "UNSUPPORTED_UPLOAD"


def test_invalid_utf8_upload_remains_visible_as_failed(client: TestClient) -> None:
    project = create_project(client)
    feature = create_feature(client, str(project["id"]))
    feature_id = str(feature["id"])

    upload = client.post(
        f"/api/v1/features/{feature_id}/sources/uploads",
        data={"title": "Broken text"},
        files={"file": ("broken.txt", b"\xff\xfe", "text/plain")},
    )
    assert upload.status_code == 201
    assert upload.json()["processing_status"] == "FAILED"
    assert upload.json()["error_message"]
