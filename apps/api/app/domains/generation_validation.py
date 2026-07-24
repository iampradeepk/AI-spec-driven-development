from collections.abc import Iterable


def require_unique_ids(ids: Iterable[str], label: str) -> set[str]:
    values = list(ids)
    if any(not value.strip() for value in values):
        raise ValueError(f"{label} IDs must be non-empty")
    if len(values) != len(set(values)):
        raise ValueError(f"{label} IDs must be unique")
    return set(values)


def require_known_references(references: Iterable[str], known: set[str], label: str) -> None:
    unknown = set(references) - known
    if unknown:
        raise ValueError(f"Unknown {label} references: {', '.join(sorted(unknown))}")


def require_complete_mapping(mapped: Iterable[str], required: set[str], label: str) -> None:
    missing = required - set(mapped)
    if missing:
        raise ValueError(f"Unmapped {label}: {', '.join(sorted(missing))}")


def reject_cycles(graph: dict[str, list[str]], label: str) -> None:
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(node: str) -> None:
        if node in visiting:
            raise ValueError(f"Circular {label} dependency detected at {node}")
        if node in visited:
            return
        visiting.add(node)
        for dependency in graph[node]:
            visit(dependency)
        visiting.remove(node)
        visited.add(node)

    for node in graph:
        visit(node)
