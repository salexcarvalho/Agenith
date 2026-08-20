"""Prompt assembly and strict output validation for task plans (feature 031).

Same all-or-nothing discipline as 029/030: one gateway call, a strict JSON array back;
zero entries, an empty title/description or an unknown priority fails the run — never a
partial plan. Domain-pure (Constitution VII).
"""
from __future__ import annotations

import json

from agenith.tasks.domain.entities import TASK_PLAN_PRIORITIES
from agenith.tasks.domain.errors import InvalidPlanOutput


def build_task_plan_prompt(sections: dict[str, str]) -> str:
    lines = [
        "You are breaking an approved product specification into implementation tasks.",
        "Write in the language the specification itself is written in.",
        "",
        "Specification:",
    ]
    for key, content in sections.items():
        lines.append(f"### {key}")
        lines.append(content)
    lines += [
        "",
        "Respond with ONLY a JSON array of tasks, no prose:",
        '[{"title": "<imperative, <=140 chars>", "description": "<what done looks like>",',
        ' "priority": "LOW"|"MEDIUM"|"HIGH"}]',
        "Order tasks by implementation sequence. Do not invent scope beyond the specification.",
    ]
    return "\n".join(lines)


def parse_task_plan_output(raw: str) -> list[dict]:
    """Validated entries as [{title, description, priority|None}] (FR-002)."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json")
        text = text.strip()

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        raise InvalidPlanOutput("model response is not valid JSON") from None
    if not isinstance(payload, list) or len(payload) == 0:
        raise InvalidPlanOutput("model response is not a non-empty JSON array")

    entries: list[dict] = []
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise InvalidPlanOutput(f"entry {index} is not an object")
        title = str(item.get("title") or "").strip()
        description = str(item.get("description") or "").strip()
        priority = item.get("priority")
        if not title:
            raise InvalidPlanOutput(f"entry {index} has an empty title")
        if not description:
            raise InvalidPlanOutput(f"entry {index} has an empty description")
        if priority is not None and priority not in TASK_PLAN_PRIORITIES:
            raise InvalidPlanOutput(f"entry {index} has unknown priority {priority!r}")
        entries.append({"title": title[:140], "description": description, "priority": priority})
    return entries
