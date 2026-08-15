"""Task dependency cycle detection (feature 007, research.md Decision 3).

Pure function, no DB access: a bounded DFS over a Project's existing TaskDependency
edges, rejecting any new edge that would close a cycle of any length (FR-012).
"""

from __future__ import annotations

import uuid


def would_create_cycle(
    edges: list[tuple[uuid.UUID, uuid.UUID]],
    new_blocking_task_id: uuid.UUID,
    new_blocked_task_id: uuid.UUID,
) -> bool:
    """Return True if adding `new_blocking_task_id -> new_blocked_task_id` closes a cycle.

    `edges` is the Project's existing (blocking_task_id, blocked_task_id) edge set. A
    cycle is created if `new_blocked_task_id` can already reach `new_blocking_task_id`
    via the existing edges (including the trivial self-loop where both are equal).
    """
    if new_blocking_task_id == new_blocked_task_id:
        return True

    adjacency: dict[uuid.UUID, list[uuid.UUID]] = {}
    for blocking, blocked in edges:
        adjacency.setdefault(blocking, []).append(blocked)

    visited: set[uuid.UUID] = set()
    stack = [new_blocked_task_id]
    while stack:
        node = stack.pop()
        if node == new_blocking_task_id:
            return True
        if node in visited:
            continue
        visited.add(node)
        stack.extend(adjacency.get(node, []))
    return False
