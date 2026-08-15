"""Fixed, code-defined built-in Agent/Skill catalog (feature 012, research.md Decision 1).

Not a database table — there is no INSERT path, satisfying FR-002 structurally (Constitution IX:
no arbitrary end-user agent/skill creation). Changes to this catalog go through source control and
code review only (PRD §13: "contributors propose changes through repository workflow").

Every skill's risk_class is hard-set to READ or GENERATE (FR-014) — this feature has no WRITE risk
class at all; a higher risk class is out of scope until 013 (approval engine) exists to gate it.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

RiskClass = Literal["READ", "GENERATE"]


@dataclass(frozen=True)
class Skill:
    id: str
    name: str
    risk_class: RiskClass


@dataclass(frozen=True)
class Agent:
    id: str
    name: str
    version: str
    skills: tuple[Skill, ...]


CATALOG: tuple[Agent, ...] = (
    Agent(
        id="agenith-orchestrator",
        name="Agenith Orchestrator",
        version="1.0.0",
        skills=(Skill(id="route", name="Route request", risk_class="GENERATE"),),
    ),
    Agent(
        id="idea-analyst",
        name="Idea Analyst",
        version="1.0.0",
        skills=(Skill(id="analyze_idea", name="Analyze Idea", risk_class="GENERATE"),),
    ),
    Agent(
        id="product-analyst",
        name="Product Analyst",
        version="1.0.0",
        skills=(Skill(id="analyze_product", name="Analyze Product", risk_class="GENERATE"),),
    ),
    Agent(
        id="project-planner",
        name="Project Planner",
        version="1.0.0",
        skills=(Skill(id="plan_project", name="Plan Project", risk_class="GENERATE"),),
    ),
    Agent(
        id="solution-architect",
        name="Solution Architect",
        version="1.0.0",
        skills=(Skill(id="propose_architecture", name="Propose Architecture", risk_class="GENERATE"),),
    ),
    Agent(
        id="specification-reviewer",
        name="Specification Reviewer",
        version="1.0.0",
        skills=(Skill(id="review_spec", name="Review Specification", risk_class="GENERATE"),),
    ),
    Agent(
        id="task-writing-assistant",
        name="Task Writing Assistant",
        version="1.0.0",
        skills=(Skill(id="draft_task", name="Draft Task", risk_class="GENERATE"),),
    ),
    Agent(
        id="github-assistant",
        name="GitHub Assistant",
        version="1.0.0",
        skills=(Skill(id="read_repository", name="Read Repository", risk_class="READ"),),
    ),
    Agent(
        id="quality-reviewer",
        name="Quality Reviewer",
        version="1.0.0",
        skills=(Skill(id="review_quality", name="Review Quality", risk_class="GENERATE"),),
    ),
    Agent(
        id="security-reviewer",
        name="Security Reviewer",
        version="1.0.0",
        skills=(Skill(id="review_security", name="Review Security", risk_class="GENERATE"),),
    ),
    Agent(
        id="documentation-agent",
        name="Documentation Agent",
        version="1.0.0",
        skills=(Skill(id="draft_documentation", name="Draft Documentation", risk_class="GENERATE"),),
    ),
)

_BY_ID: dict[str, Agent] = {a.id: a for a in CATALOG}


def get_agent(agent_id: str) -> Agent | None:
    return _BY_ID.get(agent_id)


def agent_exists(agent_id: str) -> bool:
    return agent_id in _BY_ID


def skill_exists(agent_id: str, skill_id: str) -> bool:
    agent = _BY_ID.get(agent_id)
    if agent is None:
        return False
    return any(s.id == skill_id for s in agent.skills)
