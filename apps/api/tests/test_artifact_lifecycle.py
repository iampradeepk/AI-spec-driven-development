from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from uuid import UUID

import asyncpg
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.session import SessionFactory, engine
from app.domains.artifact_content import calculate_content_hash, render_markdown
from app.main import app


async def clear_database() -> None:
    async with SessionFactory() as session:
        await session.execute(text("TRUNCATE TABLE projects, idempotency_records CASCADE"))
        await session.commit()
    await engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def clean_database() -> AsyncIterator[None]:
    await clear_database()
    yield
    await clear_database()


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: Settings(storage_root=str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def create_feature(client: TestClient, suffix: str = "") -> dict[str, object]:
    project = client.post("/api/v1/projects", json={"name": f"Project {suffix}"}).json()
    response = client.post(
        f"/api/v1/projects/{project['id']}/features", json={"name": f"Feature {suffix}"}
    )
    assert response.status_code == 201
    return response.json()


def create_artifact(
    client: TestClient,
    feature_id: str,
    artifact_type: str = "FEATURE_BRIEF",
    dependencies: list[str] | None = None,
) -> dict[str, object]:
    response = client.post(
        f"/api/v1/features/{feature_id}/artifacts",
        json={
            "artifact_type": artifact_type,
            "title": artifact_type.replace("_", " ").title(),
            "structured_content": {"summary": "Initial summary", "scope": ["Checkout"]},
            "dependency_version_ids": dependencies or [],
        },
    )
    assert response.status_code == 201
    return response.json()


def test_canonical_hash_ignores_mapping_order() -> None:
    markdown = "# Example\n"
    first = calculate_content_hash({"b": 2, "a": 1}, markdown)
    second = calculate_content_hash({"a": 1, "b": 2}, markdown)
    assert first == second
    assert first.startswith("sha256:")


def test_renderer_creates_stable_markdown_sections() -> None:
    markdown = render_markdown("Feature Brief", {"summary": "Value", "scope": ["One", "Two"]})
    assert markdown.startswith("# Feature Brief\n")
    assert "## Summary\n\nValue" in markdown
    assert "- One\n- Two" in markdown


def test_create_revision_preserves_history_and_rejects_stale_base(client: TestClient) -> None:
    feature = create_feature(client)
    artifact = create_artifact(client, str(feature["id"]))
    version_one = artifact["active_version"]
    assert isinstance(version_one, dict)
    original_hash = version_one["content_hash"]

    revision = client.post(
        f"/api/v1/artifact-versions/{version_one['id']}/revisions",
        headers={"Idempotency-Key": "revision-one"},
        json={"structured_content": {"summary": "Revised summary", "scope": ["Checkout"]}},
    )
    assert revision.status_code == 201
    assert revision.json()["version_number"] == 2
    assert revision.json()["content_hash"] != original_hash

    history = client.get(f"/api/v1/artifacts/{artifact['id']}/versions").json()
    assert [item["version_number"] for item in history["items"]] == [2, 1]
    assert history["items"][1]["structured_content_json"]["summary"] == "Initial summary"
    assert history["items"][1]["status"] == "SUPERSEDED"

    stale = client.post(
        f"/api/v1/artifact-versions/{version_one['id']}/revisions",
        headers={"Idempotency-Key": "stale-revision"},
        json={"structured_content": {"summary": "Branching edit"}},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "STALE_ARTIFACT_VERSION"


def test_dependencies_record_exact_versions_and_reject_cross_feature_links(
    client: TestClient,
) -> None:
    feature = create_feature(client, "A")
    brief = create_artifact(client, str(feature["id"]))
    brief_version = brief["active_version"]
    assert isinstance(brief_version, dict)
    specification = create_artifact(
        client,
        str(feature["id"]),
        "SPECIFICATION",
        [str(brief_version["id"])],
    )
    specification_version = specification["active_version"]
    assert isinstance(specification_version, dict)
    dependencies = client.get(
        f"/api/v1/artifact-versions/{specification_version['id']}/dependencies"
    ).json()
    assert dependencies["total"] == 1
    assert dependencies["items"][0]["depends_on_artifact_version_id"] == brief_version["id"]

    other_feature = create_feature(client, "B")
    rejected = client.post(
        f"/api/v1/features/{other_feature['id']}/artifacts",
        json={
            "artifact_type": "SPECIFICATION",
            "title": "Invalid specification",
            "structured_content": {"summary": "Invalid"},
            "dependency_version_ids": [brief_version["id"]],
        },
    )
    assert rejected.status_code == 422
    assert rejected.json()["error"]["code"] == "INVALID_DEPENDENCY_SCOPE"


@pytest.mark.asyncio
async def test_database_rejects_direct_payload_mutation(client: TestClient) -> None:
    feature = create_feature(client)
    artifact = create_artifact(client, str(feature["id"]))
    version = artifact["active_version"]
    assert isinstance(version, dict)

    settings = get_settings()
    connection = await asyncpg.connect(settings.database_url.replace("+asyncpg", ""))
    try:
        with pytest.raises(asyncpg.PostgresError, match="payload is immutable"):
            await connection.execute(
                "UPDATE artifact_versions SET markdown_content = $1 WHERE id = $2",
                "tampered",
                UUID(str(version["id"])),
            )
    finally:
        await connection.close()
