import json
import os
import urllib.request
from typing import Any

API_BASE = os.getenv("SPEC_DRIVEN_API_BASE", "http://localhost:8000/api/v1")
PROJECT_NAME = "Governed Checkout Demo"


def request(path: str, method: str = "GET", payload: dict[str, Any] | None = None) -> Any:
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    value = urllib.request.Request(  # noqa: S310
        f"{API_BASE}{path}", data=body, headers=headers, method=method
    )
    with urllib.request.urlopen(value, timeout=15) as response:  # noqa: S310
        return json.loads(response.read())


def main() -> None:
    projects = request("/projects")["items"]
    existing = next((item for item in projects if item["name"] == PROJECT_NAME), None)
    if existing is not None:
        print(json.dumps({"project_id": existing["id"], "created": False}))
        return
    project = request(
        "/projects",
        "POST",
        {
            "name": PROJECT_NAME,
            "description": "Deterministic context for local acceptance testing",
            "owner": "Development Team",
            "business_context": "Reduce guest-checkout abandonment safely.",
            "technology_stack": "Next.js, FastAPI, PostgreSQL, OpenAI",
        },
    )
    feature = request(
        f"/projects/{project['id']}/features",
        "POST",
        {
            "name": "Guest checkout",
            "description": "Complete checkout without account registration.",
            "jira_reference": "DEMO-101",
            "owner": "Checkout Team",
            "target_release": "MVP",
        },
    )
    request(
        f"/features/{feature['id']}/sources",
        "POST",
        {
            "source_type": "JIRA_TEXT",
            "title": "DEMO-101 story and acceptance criteria",
            "content": (
                "A guest can purchase without registering. A payment retry must not create "
                "a duplicate order. Successful checkout displays an order confirmation."
            ),
        },
    )
    print(json.dumps({"project_id": project["id"], "feature_id": feature["id"], "created": True}))


if __name__ == "__main__":
    main()
