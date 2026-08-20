"""Prompt assembly and strict output validation for specification drafts (feature 030).

Mirrors 029's discipline (research D2): one gateway call, strict JSON back, validated
all-or-nothing — a missing, unknown or empty section fails the run; there is never a
partial draft. Domain-pure (Constitution VII).
"""
from __future__ import annotations

import json

from agenith.ideas.domain.entities import SPECIFICATION_SECTION_KEYS
from agenith.ideas.domain.errors import InvalidSpecificationOutput

_SECTION_GUIDANCE: dict[str, str] = {
    "objective": "What outcome this feature exists to produce, in the product's own terms.",
    "scope": "What is included and explicitly excluded.",
    "functional_requirements": "Numbered, testable FR-style statements.",
    "non_functional_requirements": "Performance, security, i18n, accessibility, operability.",
    "acceptance_criteria": "Given/When/Then scenarios a reviewer can execute.",
    "architecture_notes": "How this fits the existing system; touched modules; data changes.",
    "dependencies": "Features, services or decisions this work depends on.",
    "risks": "What could go wrong, with likelihood/impact and mitigations.",
    "implementation_outline": "Ordered high-level implementation steps.",
}


def build_specification_prompt(
    idea_title: str, idea_description: str, comments_digest: str
) -> str:
    lines = [
        "You are drafting a technical/product specification from a validated product idea.",
        "Write in the language the idea itself is written in.",
        "",
        f"Idea title: {idea_title}",
    ]
    if idea_description:
        lines.append(f"Idea description: {idea_description}")
    if comments_digest:
        lines.append(f"Discussion highlights: {comments_digest}")
    lines += [
        "",
        "Respond with ONLY a JSON object, no prose, containing EXACTLY these keys,",
        "each mapping to non-empty markdown:",
    ]
    for key in SPECIFICATION_SECTION_KEYS:
        lines.append(f'- "{key}": {_SECTION_GUIDANCE[key]}')
    return "\n".join(lines)


def parse_specification_output(raw: str) -> dict[str, str]:
    """All-or-nothing validation of the model's draft (FR-004)."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json")
        text = text.strip()

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        raise InvalidSpecificationOutput("model response is not valid JSON") from None
    if not isinstance(payload, dict):
        raise InvalidSpecificationOutput("model response is not a JSON object")

    expected = set(SPECIFICATION_SECTION_KEYS)
    got = set(payload.keys())
    if got != expected:
        missing = expected - got
        extra = got - expected
        raise InvalidSpecificationOutput(
            f"section keys mismatch (missing={sorted(missing)}, extra={sorted(extra)})"
        )

    sections: dict[str, str] = {}
    for key in SPECIFICATION_SECTION_KEYS:
        value = payload[key]
        if not isinstance(value, str) or not value.strip():
            raise InvalidSpecificationOutput(f"section '{key}' is empty or not a string")
        sections[key] = value.strip()
    return sections
