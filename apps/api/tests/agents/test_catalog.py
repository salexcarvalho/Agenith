from agenith.agents.domain import catalog


def test_all_11_agents_present():
    assert len(catalog.CATALOG) == 11
    expected_ids = {
        "agenith-orchestrator", "idea-analyst", "product-analyst", "project-planner",
        "solution-architect", "specification-reviewer", "task-writing-assistant",
        "github-assistant", "quality-reviewer", "security-reviewer", "documentation-agent",
    }
    assert {a.id for a in catalog.CATALOG} == expected_ids


def test_every_skill_risk_class_is_read_or_generate():
    for agent in catalog.CATALOG:
        assert agent.skills, f"{agent.id} has no skills"
        for skill in agent.skills:
            assert skill.risk_class in ("READ", "GENERATE")


def test_no_mutation_route_exists_for_catalog():
    """CHK002: absence-of-route check — no module anywhere defines a route that could mutate
    the catalog (POST/PUT/PATCH/DELETE on /agents/catalog)."""
    import re

    router_source = (
        __import__("pathlib").Path(__file__).resolve().parents[2]
        / "src" / "agenith" / "agents" / "api" / "router.py"
    ).read_text()
    mutating_catalog_route = re.search(
        r'@router\.(post|put|patch|delete)\("[^"]*catalog[^"]*"', router_source, re.IGNORECASE
    )
    assert mutating_catalog_route is None
