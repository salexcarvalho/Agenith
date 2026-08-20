"""Prompt assembly and strict output validation for board analysis (feature 029).

research.md Decision 2: one gateway call for the whole board, model output as strict
JSON, validated all-or-nothing — a malformed or incomplete response fails the run
(InvalidModelOutput); there is never a partial proposal. Domain-pure: no SQLAlchemy,
no HTTP (Constitution VII).
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from agenith.brainstorm.domain.errors import InvalidModelOutput

# research.md Decision 3: single-call context budget across all four providers.
BOARD_ANALYSIS_CARD_CAP = 120

DEFAULT_GROUPS: tuple[str, str, str] = ("Viable", "Needs analysis", "Not viable")


@dataclass(frozen=True)
class AnalysisCardInput:
    """What the analyst sees for one card: card content plus its Idea's substance."""

    card_id: uuid.UUID
    title: str
    description: str
    comments_digest: str


@dataclass(frozen=True)
class ProposedClassification:
    card_id: uuid.UUID
    group: str
    justification: str


def build_analysis_prompt(cards: list[AnalysisCardInput]) -> str:
    """One prompt covering every card, demanding strict JSON back."""
    lines = [
        "You are triaging a product team's brainstorm board.",
        "Classify EVERY card below into exactly one of these groups: "
        + ", ".join(f'"{g}"' for g in DEFAULT_GROUPS) + ".",
        "For each card give a short, concrete justification (1-3 sentences) grounded in the",
        "card's own content. Do not invent facts. Do not skip or merge cards.",
        "",
        'Respond with ONLY a JSON array, no prose: [{"card_id": "<uuid>", "group": "<group>",',
        '"justification": "<text>"}]',
        "",
        "Cards:",
    ]
    for card in cards:
        lines.append(f"- card_id: {card.card_id}")
        lines.append(f"  title: {card.title}")
        if card.description:
            lines.append(f"  description: {card.description}")
        if card.comments_digest:
            lines.append(f"  comments: {card.comments_digest}")
    return "\n".join(lines)


def parse_analysis_output(raw: str, expected_card_ids: set[uuid.UUID]) -> list[ProposedClassification]:
    """Validate the model's response against the exact card set (FR-004).

    All-or-nothing: any missing card, unknown card, unknown group, duplicate, or empty
    justification raises InvalidModelOutput — the run fails rather than offering a
    partial or fabricated proposal.
    """
    text = raw.strip()
    # Models frequently fence JSON; tolerate exactly that and nothing else.
    if text.startswith("```"):
        text = text.strip("`")
        text = text.removeprefix("json")
        text = text.strip()

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        raise InvalidModelOutput("model response is not valid JSON") from None
    if not isinstance(payload, list):
        raise InvalidModelOutput("model response is not a JSON array")

    seen: set[uuid.UUID] = set()
    result: list[ProposedClassification] = []
    for item in payload:
        if not isinstance(item, dict):
            raise InvalidModelOutput("array item is not an object")
        try:
            card_id = uuid.UUID(str(item.get("card_id")))
        except (ValueError, AttributeError):
            raise InvalidModelOutput("array item carries an invalid card_id") from None
        group = item.get("group")
        justification = str(item.get("justification") or "").strip()
        if card_id not in expected_card_ids:
            raise InvalidModelOutput(f"unknown card_id {card_id}")
        if card_id in seen:
            raise InvalidModelOutput(f"duplicate card_id {card_id}")
        if group not in DEFAULT_GROUPS:
            raise InvalidModelOutput(f"unknown group {group!r}")
        if not justification:
            raise InvalidModelOutput(f"empty justification for card {card_id}")
        seen.add(card_id)
        result.append(ProposedClassification(card_id=card_id, group=group, justification=justification))

    missing = expected_card_ids - seen
    if missing:
        raise InvalidModelOutput(f"{len(missing)} card(s) missing from the response")
    return result
