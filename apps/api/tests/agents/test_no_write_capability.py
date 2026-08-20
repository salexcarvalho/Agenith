"""Structural test for FR-014/SC-001 (T010): the `agents` module's application layer has NO
write capability against any other module's domain data — verified by reflecting over the actual
imports and call sites in every source file under `apps/api/src/agenith/agents/application/`, not
merely by a hand-picked spot check.

Cross-module dependencies permitted:
- `agenith.ideas.infrastructure.repository`, used exclusively for its read-only
  `list_ideas_for_project` method (FR-016's per-Project memory read hook).
- `agenith.ai.application.invoke_gateway` and `agenith.ai.domain.errors`, used to genuinely invoke
  011's gateway (FR-006/FR-009) — this is 011's own GENERATE-classified action, not a write, and
  011's own structural boundary (its own module) is what actually gates any write-risk there.
- `agenith.ai.infrastructure.repository`, used exclusively for its read-only
  `get_effective_catalog`/`list_credentials` methods (model-selection lookup, no mutation).

Every call to `IdeaRepository`/`AiCatalogRepository` is checked below against an explicit
read-only allowlist. The shared audit-event helper
(`agenith.memberships.application.record_audit_event`) is cross-cutting infra, not a domain write
to another module's business entities, and is explicitly allowed.
"""
from __future__ import annotations

import ast
import pathlib

APP_DIR = (
    pathlib.Path(__file__).resolve().parents[2]
    / "src"
    / "agenith"
    / "agents"
    / "application"
)

_ALLOWED_CROSS_MODULE_IMPORTS = {
    # Audit-trail infra (cross-cutting, not a domain write — same precedent as 010/011).
    "agenith.memberships.application.record_audit_event",
    "agenith.memberships.domain.entities",
    # FR-016's per-Project memory read hook — read-only, verified separately below.
    "agenith.ideas.infrastructure.repository",
    # FR-006/FR-009's genuine gateway invocation — 011's own GENERATE action, and its own
    # module boundary is what gates any write-risk there, not this feature's.
    "agenith.ai.application.invoke_gateway",
    "agenith.ai.domain.errors",
    # Model-selection lookup — read-only, verified separately below.
    "agenith.ai.infrastructure.repository",
    # Project→Workspace→Organization scope resolution for model selection — read-only
    # `get_by_id` lookups only, same pattern used across every other module's router
    # (e.g. `agenith.ai.api.router._resolve_project_scope`).
    "agenith.projects.infrastructure.repository",
    "agenith.workspaces.infrastructure.repository",
    # Feature 014's dual-scope grant-authority check (FR-006/FR-009) — read-only
    # `get_workspace_membership`/`get_organization_membership` lookups only, verified below.
    "agenith.memberships.infrastructure.repository",
    # Feature 021's correlation-ID binding (FR-008) — cross-cutting telemetry infra, not a domain
    # write, same precedent as the audit-trail helper above.
    "agenith.observability.correlation",
    # Feature 038's model-policy READ (get_model_policy only) for resolution order — the
    # write path (update_model_policy) is exercised solely by 010/038's own router, never here.
    "agenith.ai.application.model_policy",
}

# Modules this feature's application layer must NEVER import from, beyond the explicit
# allowlist above (any domain module capable of a write action).
_WRITE_CAPABLE_MODULE_PREFIXES = (
    "agenith.ideas.application",
    "agenith.boards.application",
    "agenith.tasks.application",
    "agenith.files.application",
    "agenith.brainstorm.application",
    "agenith.ai.application",
    "agenith.ideas.infrastructure.repository",  # only via the allowlisted read method
)

_IDEA_REPOSITORY_READ_ONLY_METHODS = {"list_ideas_for_project"}
_AI_CATALOG_REPOSITORY_READ_ONLY_METHODS = {"get_effective_catalog", "list_credentials"}
_SCOPE_REPOSITORY_READ_ONLY_METHODS = {"get_by_id"}
_MEMBERSHIP_REPOSITORY_READ_ONLY_METHODS = {"get_workspace_membership", "get_organization_membership"}


def _application_files() -> list[pathlib.Path]:
    return sorted(p for p in APP_DIR.glob("*.py") if p.name != "__init__.py")


def test_application_layer_has_no_write_capable_imports():
    violations = []
    for path in _application_files():
        tree = ast.parse(path.read_text(), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                module = node.module
                if module in _ALLOWED_CROSS_MODULE_IMPORTS:
                    continue
                if module.startswith("agenith.agents"):
                    continue
                if not module.startswith("agenith."):
                    continue
                # Anything else starting with agenith.<other-module> is a violation —
                # this feature's application layer has no legitimate reason to import
                # another module's application/domain/infrastructure write surface.
                violations.append(f"{path.name}: imports '{module}' (not in the read-only allowlist)")

    assert not violations, "Write-capable cross-module import(s) found:\n" + "\n".join(violations)


def _assert_only_read_only_calls(repo_class_name: str, read_only_methods: set[str]) -> list[str]:
    violations = []
    for path in _application_files():
        source = path.read_text()
        if repo_class_name not in source:
            continue
        tree = ast.parse(source, filename=str(path))

        # Find local variable names assigned from <repo_class_name>(...).
        repo_var_names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                func = node.value.func
                if isinstance(func, ast.Name) and func.id == repo_class_name:
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            repo_var_names.add(target.id)

        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in repo_var_names
            ):
                method_name = node.func.attr
                if method_name not in read_only_methods:
                    violations.append(
                        f"{path.name}: calls {repo_class_name}.{method_name}(...) — not read-only"
                    )
    return violations


def test_idea_repository_only_called_via_read_only_methods():
    violations = _assert_only_read_only_calls("IdeaRepository", _IDEA_REPOSITORY_READ_ONLY_METHODS)
    assert not violations, "Non-read-only IdeaRepository call(s) found:\n" + "\n".join(violations)


def test_ai_catalog_repository_only_called_via_read_only_methods():
    violations = _assert_only_read_only_calls("AiCatalogRepository", _AI_CATALOG_REPOSITORY_READ_ONLY_METHODS)
    assert not violations, "Non-read-only AiCatalogRepository call(s) found:\n" + "\n".join(violations)


def test_scope_repositories_only_called_via_get_by_id():
    violations = _assert_only_read_only_calls(
        "ProjectRepository", _SCOPE_REPOSITORY_READ_ONLY_METHODS
    ) + _assert_only_read_only_calls("WorkspaceRepository", _SCOPE_REPOSITORY_READ_ONLY_METHODS)
    assert not violations, "Non-read-only scope repository call(s) found:\n" + "\n".join(violations)


def test_membership_repository_only_called_via_read_only_methods():
    violations = _assert_only_read_only_calls("MembershipRepository", _MEMBERSHIP_REPOSITORY_READ_ONLY_METHODS)
    assert not violations, "Non-read-only MembershipRepository call(s) found:\n" + "\n".join(violations)


def test_no_mutating_verb_substrings_against_other_modules_source():
    """Belt-and-suspenders textual scan: no banned mutation-verb call pattern appears at all
    in this module's application-layer source, catching any future writer that bypasses the
    AST-based import check above (e.g. via a dynamically-resolved call)."""
    banned_substrings = (
        "create_idea(", "update_idea(", "transition_idea(", "add_comment(", "edit_comment(", "delete_comment(",
        "create_board(", "manage_columns(", "create_task(", "update_task(", "move_task(", "manage_checklist(",
        "declare_dependency(", "request_upload(", "confirm_upload(", "delete_file(", "create_card(", "move_card(",
        "remove_card(", "create_edge(", "remove_edge(", "configure_provider_credential(", "register_model(",
        "enable_model(", "disable_model(", "set_workspace_override(",
    )
    violations = []
    for path in _application_files():
        source = path.read_text()
        for banned in banned_substrings:
            if banned in source:
                violations.append(f"{path.name}: contains banned call pattern '{banned}'")

    assert not violations, "Banned mutation call pattern(s) found:\n" + "\n".join(violations)
