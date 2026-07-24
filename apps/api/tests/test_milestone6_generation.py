from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings, get_settings
from app.db.session import SessionFactory, engine
from app.domains.generation_routes import get_llm_provider
from app.domains.llm_providers import FakeLLMProvider
from app.domains.plan_generation import ImplementationPlanOutput, PlanStep, validate_output
from app.domains.task_generation import (
    TaskListOutput,
    TaskOutput,
)
from app.domains.task_generation import (
    validate_output as validate_tasks,
)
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
    settings = Settings(storage_root=str(tmp_path), llm_provider="fake")
    provider = FakeLLMProvider()
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_llm_provider] = lambda: provider
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def setup_workflow(client: TestClient) -> dict[str, str]:
    project = client.post(
        "/api/v1/projects",
        json={
            "name": "Checkout",
            "business_context": "Reduce abandonment",
            "technology_stack": "Next.js and FastAPI",
        },
    ).json()
    feature = client.post(
        f"/api/v1/projects/{project['id']}/features",
        json={"name": "Guest checkout", "description": "Checkout without registration"},
    ).json()
    client.post(
        f"/api/v1/features/{feature['id']}/sources",
        json={
            "source_type": "JIRA_TEXT",
            "title": "Story",
            "content": "A guest can complete checkout without creating an account.",
        },
    )
    workflow = client.post(
        f"/api/v1/features/{feature['id']}/workflows",
        headers={"Idempotency-Key": "start-milestone-6"},
    ).json()
    return {
        "project_id": project["id"],
        "feature_id": feature["id"],
        "workflow_id": workflow["id"],
    }


def generate_submit_approve(client: TestClient, workflow_id: str, stage: str) -> dict[str, object]:
    artifact_response = client.post(
        f"/api/v1/workflows/{workflow_id}/generate-next",
        headers={"Idempotency-Key": f"generate-{stage}"},
    )
    assert artifact_response.status_code == 200, artifact_response.text
    artifact = artifact_response.json()
    version = artifact["active_version"]
    submitted = client.post(
        f"/api/v1/artifact-versions/{version['id']}/submit-review",
        headers={"Idempotency-Key": f"submit-{stage}"},
    )
    assert submitted.status_code == 200, submitted.text
    approved = client.post(
        f"/api/v1/artifact-versions/{version['id']}/approve",
        headers={"Idempotency-Key": f"approve-{stage}"},
        json={"content_hash": version["content_hash"]},
    )
    assert approved.status_code == 200, approved.text
    return artifact


def test_full_generation_chain_records_dependencies_and_reaches_ready(
    client: TestClient,
) -> None:
    fixture = setup_workflow(client)
    workflow_id = fixture["workflow_id"]
    brief = generate_submit_approve(client, workflow_id, "brief")
    specification = generate_submit_approve(client, workflow_id, "specification")
    plan = generate_submit_approve(client, workflow_id, "plan")
    tasks = generate_submit_approve(client, workflow_id, "tasks")

    artifacts = [brief, specification, plan, tasks]
    assert [item["artifact_type"] for item in artifacts] == [
        "FEATURE_BRIEF",
        "SPECIFICATION",
        "IMPLEMENTATION_PLAN",
        "TASK_LIST",
    ]
    for upstream, downstream in zip(artifacts, artifacts[1:], strict=False):
        dependencies = client.get(
            f"/api/v1/artifact-versions/{downstream['active_version']['id']}/dependencies"
        ).json()
        assert dependencies["total"] == 1
        assert (
            dependencies["items"][0]["depends_on_artifact_version_id"]
            == upstream["active_version"]["id"]
        )

    workflow = client.get(f"/api/v1/workflows/{workflow_id}").json()
    assert workflow["status"] == "COMPLETED"
    assert all(step["status"] == "COMPLETED" for step in workflow["steps"])

    traceability = client.get(
        f"/api/v1/artifact-versions/{tasks['active_version']['id']}/traceability"
    )
    assert traceability.status_code == 200
    matrix = traceability.json()
    assert matrix["complete"] is True
    assert matrix["brief_version_id"] == brief["active_version"]["id"]
    assert matrix["rows"][0]["requirement_ids"]
    assert matrix["rows"][0]["plan_step_ids"]
    assert matrix["rows"][0]["task_ids"]


def test_plan_and_task_validation_reject_unknown_references_and_cycles() -> None:
    plan = ImplementationPlanOutput(
        approach="Incremental",
        impacted_components=["API"],
        steps=[
            PlanStep(
                id="STEP-1",
                title="First",
                description="First",
                requirement_ids=["REQ-1"],
                dependencies=["STEP-2"],
                validation=["Test"],
            ),
            PlanStep(
                id="STEP-2",
                title="Second",
                description="Second",
                requirement_ids=["REQ-2"],
                dependencies=["STEP-1"],
                validation=["Test"],
            ),
        ],
        rollout_strategy="Deploy",
        testing_strategy="Automate",
        rollback_strategy="Revert",
        risks=[],
    )
    with pytest.raises(ValueError, match="Circular"):
        validate_output(plan, {"REQ-1", "REQ-2"})

    tasks = TaskListOutput(
        tasks=[
            TaskOutput(
                id="TASK-1",
                title="Implement",
                description="Implement",
                plan_step_ids=["UNKNOWN"],
                requirement_ids=["REQ-1"],
                dependencies=[],
                definition_of_done=["Test passes"],
                estimated_complexity="SMALL",
            )
        ]
    )
    with pytest.raises(ValueError, match="Unknown plan step"):
        validate_tasks(tasks, {"STEP-1"}, {"REQ-1"})


def test_downstream_generation_stays_locked_until_current_draft_is_approved(
    client: TestClient,
) -> None:
    fixture = setup_workflow(client)
    workflow_id = fixture["workflow_id"]
    generated = client.post(
        f"/api/v1/workflows/{workflow_id}/generate-next",
        headers={"Idempotency-Key": "generate-unapproved-brief"},
    )
    assert generated.status_code == 200

    blocked = client.post(
        f"/api/v1/workflows/{workflow_id}/generate-next",
        headers={"Idempotency-Key": "attempt-downstream-before-approval"},
    )
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "INVALID_TRANSITION"
    workflow = client.get(f"/api/v1/workflows/{workflow_id}").json()
    assert workflow["current_stage"] == "FEATURE_BRIEF"
    assert workflow["steps"][1]["status"] == "LOCKED"
