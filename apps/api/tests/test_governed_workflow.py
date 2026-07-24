from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from uuid import UUID

import asyncpg
import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.authorization import ApprovalPolicy
from app.core.config import Settings, get_settings
from app.db.session import SessionFactory, engine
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


def fixture_feature(client: TestClient) -> dict[str, object]:
    project = client.post("/api/v1/projects", json={"name": "Governed Project"}).json()
    return client.post(
        f"/api/v1/projects/{project['id']}/features",
        json={"name": "Governed Feature", "description": "A deterministic fixture"},
    ).json()


def start_workflow(client: TestClient, feature_id: object, key: str = "start") -> dict[str, object]:
    response = client.post(
        f"/api/v1/features/{feature_id}/workflows",
        headers={"Idempotency-Key": key},
    )
    assert response.status_code == 201
    return response.json()


def create_brief(client: TestClient, feature_id: object) -> dict[str, object]:
    response = client.post(
        f"/api/v1/features/{feature_id}/artifacts",
        json={
            "artifact_type": "FEATURE_BRIEF",
            "title": "Feature Brief",
            "structured_content": {"summary": "Deterministic fixture"},
        },
    )
    assert response.status_code == 201
    return response.json()


def submit(client: TestClient, version_id: object, key: str = "submit") -> dict[str, object]:
    response = client.post(
        f"/api/v1/artifact-versions/{version_id}/submit-review",
        headers={"Idempotency-Key": key},
    )
    assert response.status_code == 200
    return response.json()


def test_workflow_template_is_ordered_and_start_is_idempotent(client: TestClient) -> None:
    feature = fixture_feature(client)
    first = start_workflow(client, feature["id"])
    replay = start_workflow(client, feature["id"])

    assert replay["id"] == first["id"]
    assert [step["stage"] for step in first["steps"]] == [
        "FEATURE_BRIEF",
        "SPECIFICATION",
        "PLAN",
        "TASKS",
    ]
    assert [step["status"] for step in first["steps"]] == [
        "AVAILABLE",
        "LOCKED",
        "LOCKED",
        "LOCKED",
    ]

    missing_key = client.post(f"/api/v1/features/{feature['id']}/workflows")
    assert missing_key.status_code == 422


def test_development_approval_policy_is_isolated() -> None:
    settings = Settings()
    policy = ApprovalPolicy(settings)
    assert policy.can_approve(settings.dev_user_id)
    assert not policy.can_approve(UUID("00000000-0000-0000-0000-000000000099"))


def test_approval_binds_hash_advances_once_and_audits(client: TestClient) -> None:
    feature = fixture_feature(client)
    workflow = start_workflow(client, feature["id"])
    brief = create_brief(client, feature["id"])
    version = brief["active_version"]
    assert isinstance(version, dict)
    submit(client, version["id"])

    stale = client.post(
        f"/api/v1/artifact-versions/{version['id']}/approve",
        headers={"Idempotency-Key": "bad-hash"},
        json={"content_hash": "sha256:" + "0" * 64},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "HASH_MISMATCH"

    approved = client.post(
        f"/api/v1/artifact-versions/{version['id']}/approve",
        headers={"Idempotency-Key": "approve"},
        json={"content_hash": version["content_hash"]},
    )
    assert approved.status_code == 200
    replay = client.post(
        f"/api/v1/artifact-versions/{version['id']}/approve",
        headers={"Idempotency-Key": "approve"},
        json={"content_hash": version["content_hash"]},
    )
    assert replay.json()["id"] == approved.json()["id"]
    mismatched_replay = client.post(
        f"/api/v1/artifact-versions/{version['id']}/approve",
        headers={"Idempotency-Key": "approve"},
        json={"content_hash": version["content_hash"], "comment": "Different payload"},
    )
    assert mismatched_replay.status_code == 409
    assert mismatched_replay.json()["error"]["code"] == "DUPLICATE_COMMAND"

    current = client.get(f"/api/v1/workflows/{workflow['id']}").json()
    assert current["current_stage"] == "SPECIFICATION"
    assert current["steps"][0]["status"] == "COMPLETED"
    assert current["steps"][1]["status"] == "AVAILABLE"
    assert client.get(f"/api/v1/features/{feature['id']}/audit-events").json()["total"] == 3


def test_changes_requested_requires_new_immutable_revision(client: TestClient) -> None:
    feature = fixture_feature(client)
    start_workflow(client, feature["id"])
    brief = create_brief(client, feature["id"])
    version = brief["active_version"]
    assert isinstance(version, dict)
    submit(client, version["id"])

    decision = client.post(
        f"/api/v1/artifact-versions/{version['id']}/request-changes",
        headers={"Idempotency-Key": "changes"},
        json={"comment": "Clarify the boundary", "section_reference": "Scope"},
    )
    assert decision.status_code == 200
    assert decision.json()["decision"] == "CHANGES_REQUESTED"
    comments = client.get(f"/api/v1/artifact-versions/{version['id']}/review-comments").json()
    assert comments["items"][0]["comment"] == "Clarify the boundary"

    revision = client.post(
        f"/api/v1/artifact-versions/{version['id']}/revisions",
        headers={"Idempotency-Key": "revision-after-changes"},
        json={"structured_content": {"summary": "Clarified deterministic fixture"}},
    )
    assert revision.status_code == 201
    assert revision.json()["version_number"] == 2
    assert client.get(f"/api/v1/artifact-versions/{version['id']}").json()["status"] == "SUPERSEDED"
    submit(client, revision.json()["id"], "submit-v2")


def test_rejection_pauses_until_explicit_restart(client: TestClient) -> None:
    feature = fixture_feature(client)
    workflow = start_workflow(client, feature["id"])
    brief = create_brief(client, feature["id"])
    version = brief["active_version"]
    assert isinstance(version, dict)
    submit(client, version["id"])
    rejected = client.post(
        f"/api/v1/artifact-versions/{version['id']}/reject",
        headers={"Idempotency-Key": "reject"},
        json={"comment": "Wrong approach"},
    )
    assert rejected.status_code == 200
    paused = client.get(f"/api/v1/workflows/{workflow['id']}").json()
    assert paused["status"] == "PAUSED"
    assert paused["steps"][0]["status"] == "REJECTED"
    assert paused["steps"][1]["status"] == "LOCKED"

    restarted = client.post(
        f"/api/v1/workflows/{workflow['id']}/steps/{paused['steps'][0]['id']}/restart",
        headers={"Idempotency-Key": "restart"},
    )
    assert restarted.status_code == 200
    assert restarted.json()["status"] == "AVAILABLE"


@pytest.mark.asyncio
async def test_approval_decisions_are_database_immutable(client: TestClient) -> None:
    feature = fixture_feature(client)
    start_workflow(client, feature["id"])
    brief = create_brief(client, feature["id"])
    version = brief["active_version"]
    assert isinstance(version, dict)
    submit(client, version["id"])
    decision = client.post(
        f"/api/v1/artifact-versions/{version['id']}/approve",
        headers={"Idempotency-Key": "immutable-approval"},
        json={"content_hash": version["content_hash"]},
    ).json()

    settings = get_settings()
    connection = await asyncpg.connect(settings.database_url.replace("+asyncpg", ""))
    try:
        with pytest.raises(asyncpg.PostgresError, match="governance history is immutable"):
            await connection.execute(
                "UPDATE approval_decisions SET comments = $1 WHERE id = $2",
                "tampered",
                UUID(decision["id"]),
            )
    finally:
        await connection.close()
