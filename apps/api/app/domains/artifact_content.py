import hashlib
import json
from typing import Any

SCHEMA_VERSION = "1.0"
RENDERER_VERSION = "1.0"


def render_markdown(title: str, content: dict[str, Any]) -> str:
    sections = [f"# {title}"]
    for key, value in content.items():
        heading = key.replace("_", " ").title()
        sections.extend([f"## {heading}", render_value(value)])
    return "\n\n".join(sections).strip() + "\n"


def render_value(value: object) -> str:
    if isinstance(value, list):
        return "\n".join(f"- {render_inline(item)}" for item in value) or "_None_"
    if isinstance(value, dict):
        return "```json\n" + json.dumps(value, indent=2, ensure_ascii=False) + "\n```"
    if value is None:
        return "_Not provided_"
    return str(value)


def render_inline(value: object) -> str:
    if isinstance(value, (dict, list)):
        return json.dumps(value, sort_keys=True, ensure_ascii=False)
    return str(value)


def canonical_payload(
    structured_content: dict[str, Any],
    markdown_content: str,
    schema_version: str = SCHEMA_VERSION,
    renderer_version: str = RENDERER_VERSION,
) -> bytes:
    payload = {
        "markdown_content": markdown_content,
        "renderer_version": renderer_version,
        "schema_version": schema_version,
        "structured_content": structured_content,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode(
        "utf-8"
    )


def calculate_content_hash(
    structured_content: dict[str, Any],
    markdown_content: str,
    schema_version: str = SCHEMA_VERSION,
    renderer_version: str = RENDERER_VERSION,
) -> str:
    digest = hashlib.sha256(
        canonical_payload(structured_content, markdown_content, schema_version, renderer_version)
    ).hexdigest()
    return f"sha256:{digest}"
