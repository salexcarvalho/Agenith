import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

API_ROOT = Path(__file__).resolve().parents[1]

IDENTITY_TABLES = {
    "users",
    "email_verification_tokens",
    "password_reset_tokens",
    "sessions",
    "auth_audit_events",
    "user_preferences",
}

TENANCY_TABLES = {
    "organizations",
    "workspaces",
    "projects",
    "organization_memberships",
    "project_memberships",
    "workspace_memberships",
    "project_invitations",
    "authorization_audit_events",
}

IDEAS_TABLES = {
    "ideas",
    "idea_transitions",
    "idea_comments",
    "idea_validation_artifacts",
}

BOARDS_TASKS_TABLES = {
    "boards",
    "columns",
    "tasks",
    "task_move_log",
    "task_assignees",
    "task_checklist_items",
    "task_comments",
    "task_dependencies",
    "task_attachment_refs",
    "task_github_refs",
    "task_spec_refs",
}

FILES_TABLES = {
    "file_attachments",
}

BRAINSTORM_TABLES = {
    "brainstorm_canvases",
    "brainstorm_cards",
    "brainstorm_edges",
}

AI_TABLES = {
    "ai_provider_credentials",
    "ai_model_catalog_entries",
    "ai_workspace_model_overrides",
    "ai_workspace_override_permissions",
    "ai_usage_records",
    "ai_pricing_metadata",
}

AGENTS_TABLES = {
    "agent_enablements",
    "agent_runs",
    "agent_run_steps",
    "agent_run_artifacts",
}

APPROVALS_TABLES = {
    "approval_policies",
    "approval_requests",
    "approval_decisions",
}

MEMORY_TABLES = {
    "memory_records",
    "memory_access_grants",
    "memory_access_logs",
    "memory_retention_policies",
}

SPECKIT_TABLES = {
    "speckit_contexts",
    "speckit_draft_suggestions",
    "speckit_exports",
}

GITHUB_TABLES = {
    "github_connections",
    "github_repository_links",
}

NOTIFICATIONS_TABLES = {
    "notifications",
    "notification_deliveries",
    "notification_preferences",
}

MOBILE_PUSH_TABLES = {
    "device_registrations",
}

USER_PROFILES_TABLES = {
    "user_profiles",
}

ALL_TABLES = (
    IDENTITY_TABLES
    | TENANCY_TABLES
    | IDEAS_TABLES
    | BOARDS_TASKS_TABLES
    | FILES_TABLES
    | BRAINSTORM_TABLES
    | AI_TABLES
    | AGENTS_TABLES
    | APPROVALS_TABLES
    | MEMORY_TABLES
    | SPECKIT_TABLES
    | GITHUB_TABLES
    | NOTIFICATIONS_TABLES
    | MOBILE_PUSH_TABLES
    | USER_PROFILES_TABLES
)


def _run_alembic(args: list[str], database_url: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env.setdefault("REDIS_URL", "redis://localhost")
    env.setdefault("RUSTFS_ENDPOINT", "http://localhost:9000")
    env.setdefault("RUSTFS_BUCKET", "test")
    env.setdefault("RUSTFS_ACCESS_KEY", "test")
    env.setdefault("RUSTFS_SECRET_KEY", "test")
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=API_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.skipif(
    "AGENITH_TEST_DATABASE_URL" not in os.environ,
    reason="Requires a disposable PostgreSQL database via AGENITH_TEST_DATABASE_URL",
)
def test_alembic_upgrade_and_downgrade_clean() -> None:
    database_url = os.environ["AGENITH_TEST_DATABASE_URL"]

    upgrade = _run_alembic(["upgrade", "head"], database_url)
    assert upgrade.returncode == 0, upgrade.stderr

    engine = create_engine(database_url)
    try:
        table_names = set(inspect(engine).get_table_names())
        # After upgrade to head, all tables (identity + tenancy) should exist
        assert ALL_TABLES.issubset(table_names)

        # Verify unique indexes exist on membership tables
        inspector = inspect(engine)
        org_membership_indexes = {idx["name"] for idx in inspector.get_indexes("organization_memberships")}
        assert "ix_org_membership_org_user" in org_membership_indexes

        project_membership_indexes = {idx["name"] for idx in inspector.get_indexes("project_memberships")}
        assert "ix_project_membership_project_user" in project_membership_indexes

        # Verify new 004 indexes exist
        workspace_membership_indexes = {idx["name"] for idx in inspector.get_indexes("workspace_memberships")}
        assert "ix_workspace_membership_workspace_user" in workspace_membership_indexes

        project_invitations_indexes = {idx["name"] for idx in inspector.get_indexes("project_invitations")}
        assert "ix_project_invitations_pending" in project_invitations_indexes

        # Verify new role enum columns exist on project_memberships
        project_columns = {col["name"] for col in inspector.get_columns("project_memberships")}
        assert "role" in project_columns
        assert "approver" in project_columns

        # Verify user_preferences table exists with correct columns (feature 005)
        user_pref_columns = {col["name"] for col in inspector.get_columns("user_preferences")}
        assert "id" in user_pref_columns
        assert "user_id" in user_pref_columns
        assert "locale" in user_pref_columns
        assert "theme" in user_pref_columns
        assert "created_at" in user_pref_columns
        assert "updated_at" in user_pref_columns

        # Verify user_preferences has unique constraint on user_id
        user_pref_constraints = {
            constraint["name"] for constraint in inspector.get_unique_constraints("user_preferences")
        }
        assert "uq_user_preferences_user_id" in user_pref_constraints

        # Verify Idea tables exist with correct columns (feature 006)
        idea_columns = {col["name"] for col in inspector.get_columns("ideas")}
        assert {"id", "project_id", "title", "description", "tags", "state", "created_by", "created_at", "updated_at"}.issubset(idea_columns)

        idea_transition_columns = {col["name"] for col in inspector.get_columns("idea_transitions")}
        assert {"id", "idea_id", "from_state", "to_state", "actor_user_id", "rationale", "created_at"}.issubset(
            idea_transition_columns
        )
        idea_transition_not_null = {
            col["name"] for col in inspector.get_columns("idea_transitions") if not col["nullable"]
        }
        assert "actor_user_id" in idea_transition_not_null

        idea_comment_columns = {col["name"] for col in inspector.get_columns("idea_comments")}
        assert {"id", "idea_id", "author_user_id", "body", "created_at", "edited_at", "deleted_at"}.issubset(
            idea_comment_columns
        )

        idea_validation_artifact_columns = {
            col["name"] for col in inspector.get_columns("idea_validation_artifacts")
        }
        assert {"id", "idea_id", "created_at"}.issubset(idea_validation_artifact_columns)

        ideas_indexes = {idx["name"] for idx in inspector.get_indexes("ideas")}
        assert "ix_ideas_project_id" in ideas_indexes

        # Verify Board/Task tables exist with correct constraints (feature 007)
        board_columns = {col["name"] for col in inspector.get_columns("boards")}
        assert {"id", "project_id", "name", "created_by", "created_at", "updated_at"}.issubset(
            board_columns
        )

        column_columns = {col["name"] for col in inspector.get_columns("columns")}
        assert {"id", "board_id", "name", "position", "wip_limit"}.issubset(column_columns)

        task_columns = {col["name"] for col in inspector.get_columns("tasks")}
        assert {
            "id", "project_id", "board_id", "column_id", "title", "description", "priority",
            "due_date", "labels", "task_type", "idea_id", "position", "reporter_id",
            "created_at", "updated_at",
        }.issubset(task_columns)

        task_move_log_not_null = {
            col["name"] for col in inspector.get_columns("task_move_log") if not col["nullable"]
        }
        assert "actor_user_id" in task_move_log_not_null

        task_assignees_unique = {
            constraint["name"] for constraint in inspector.get_unique_constraints("task_assignees")
        }
        assert "uq_task_assignees_task_user" in task_assignees_unique

        task_dependencies_unique = {
            constraint["name"] for constraint in inspector.get_unique_constraints("task_dependencies")
        }
        assert "uq_task_dependencies_edge" in task_dependencies_unique

        cols = {col["name"] for col in inspector.get_columns("task_attachment_refs")}
        assert cols == {"id", "task_id", "created_at"}

        # task_spec_refs was 007's inert extensibility point; feature 031 activated it
        # additively with the specification it links to (mirrors task_github_refs below).
        spec_ref_columns = {col["name"] for col in inspector.get_columns("task_spec_refs")}
        assert {"id", "task_id", "created_at", "specification_id"}.issubset(spec_ref_columns)

        # task_github_refs is deliberately extended additively (016 issue link, 033 mirror).
        github_ref_columns = {col["name"] for col in inspector.get_columns("task_github_refs")}
        assert {
            "id", "task_id", "created_at", "external_id", "external_url", "status",
            "approval_request_id", "repository_link_id",
        }.issubset(github_ref_columns)

        # Verify FileAttachment table exists with correct constraints (feature 008)
        file_attachment_columns = {col["name"] for col in inspector.get_columns("file_attachments")}
        assert {
            "id", "organization_id", "project_id", "original_filename", "storage_key",
            "content_type", "size_bytes", "uploaded_by", "upload_confirmed_at", "deleted_at",
            "deleted_by", "purged_at", "created_at",
        }.issubset(file_attachment_columns)

        file_attachments_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("file_attachments")
            for col in constraint["column_names"]
        }
        assert "storage_key" in file_attachments_unique_cols

        file_attachments_indexes = {idx["name"] for idx in inspector.get_indexes("file_attachments")}
        assert "ix_file_attachments_project_id" in file_attachments_indexes

        # Verify Brainstorm tables exist with correct constraints (feature 009)
        canvas_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("brainstorm_canvases")
            for col in constraint["column_names"]
        }
        assert "project_id" in canvas_unique_cols

        card_columns = {col["name"] for col in inspector.get_columns("brainstorm_cards")}
        assert {
            "id", "canvas_id", "idea_id", "position_x", "position_y",
            "created_by", "created_at", "updated_at", "ai_validation_ref",
        }.issubset(card_columns)

        edge_fks = {fk["referred_table"] for fk in inspector.get_foreign_keys("brainstorm_edges")}
        assert "brainstorm_cards" in edge_fks

        # Verify AI Provider & Model Catalog tables exist with correct constraints (feature 010)
        credential_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("ai_provider_credentials")
            for col in constraint["column_names"]
        }
        assert {"organization_id", "provider"}.issubset(credential_unique_cols)

        catalog_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("ai_model_catalog_entries")
            for col in constraint["column_names"]
        }
        assert {"organization_id", "provider_credential_id", "model_id"}.issubset(catalog_unique_cols)

        override_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("ai_workspace_model_overrides")
            for col in constraint["column_names"]
        }
        assert {"workspace_id", "catalog_entry_id"}.issubset(override_unique_cols)

        override_permission_columns = {
            col["name"] for col in inspector.get_columns("ai_workspace_override_permissions")
        }
        assert {"workspace_id", "override_permitted", "granted_by", "granted_at"}.issubset(
            override_permission_columns
        )

        # Verify AI Gateway, Usage & Cost tables exist with correct constraints (feature 011)
        usage_record_columns = {col["name"] for col in inspector.get_columns("ai_usage_records")}
        assert {
            "organization_id",
            "workspace_id",
            "project_id",
            "user_id",
            "provider",
            "model_id",
            "input_tokens",
            "output_tokens",
            "latency_ms",
            "status",
            "error_code",
            "estimated_cost",
            "agent_id",
            "skill_id",
            "run_id",
        }.issubset(usage_record_columns)

        pricing_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("ai_pricing_metadata")
            for col in constraint["column_names"]
        }
        assert {"organization_id", "provider", "model_id"}.issubset(pricing_unique_cols)

        # Verify Agents, Skills & Runs tables exist with correct constraints (feature 012)
        enablement_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("agent_enablements")
            for col in constraint["column_names"]
        }
        assert {"project_id", "agent_id"}.issubset(enablement_unique_cols)

        run_columns = {col["name"] for col in inspector.get_columns("agent_runs")}
        assert {
            "project_id",
            "requested_by",
            "agent_id",
            "skill_id",
            "request_content",
            "status",
            "context_summary",
            "final_outcome_summary",
        }.issubset(run_columns)

        step_columns = {col["name"] for col in inspector.get_columns("agent_run_steps")}
        assert {"run_id", "sequence", "kind", "description", "status", "usage_record_id"}.issubset(step_columns)

        artifact_columns = {col["name"] for col in inspector.get_columns("agent_run_artifacts")}
        assert {"step_id", "kind", "content"}.issubset(artifact_columns)

        # Verify Approval Engine tables exist with correct constraints (feature 013)
        policy_unique_cols = {
            col
            for constraint in inspector.get_unique_constraints("approval_policies")
            for col in constraint["column_names"]
        }
        assert {"scope_type", "scope_id", "risk_class"}.issubset(policy_unique_cols)

        request_columns = {col["name"] for col in inspector.get_columns("approval_requests")}
        assert {
            "project_id",
            "risk_class",
            "action_context",
            "initiating_actor_id",
            "status",
            "resolved_at",
        }.issubset(request_columns)

        decision_columns = {col["name"] for col in inspector.get_columns("approval_decisions")}
        assert {"request_id", "approver_id", "decision", "rationale"}.issubset(decision_columns)

        # Verify Project Memory tables exist with correct constraints (feature 014)
        memory_columns = {col["name"] for col in inspector.get_columns("memory_records")}
        assert {"project_id", "content", "source_run_id", "source_agent_id", "deleted_at"}.issubset(memory_columns)

        grant_unique_cols = [
            set(idx["column_names"]) for idx in inspector.get_indexes("memory_access_grants") if idx.get("unique")
        ]
        assert {"source_project_id", "target_project_id"} in grant_unique_cols

        log_columns = {col["name"] for col in inspector.get_columns("memory_access_logs")}
        assert {"grant_id", "accessed_by_run_id", "accessed_at"}.issubset(log_columns)

        retention_columns = {col["name"] for col in inspector.get_columns("memory_retention_policies")}
        assert {"project_id", "window_days", "set_by"}.issubset(retention_columns)
    finally:
        engine.dispose()

    downgrade = _run_alembic(["downgrade", "base"], database_url)
    assert downgrade.returncode == 0, downgrade.stderr

    engine = create_engine(database_url)
    try:
        table_names = set(inspect(engine).get_table_names())
        assert not ALL_TABLES.intersection(table_names)
    finally:
        engine.dispose()

    # Restore schema to head: the test session's other DB-backed tests (registered via the
    # session-scoped `_migrated_schema` fixture in tests/conftest.py, which only runs the
    # upgrade once at session start) rely on the schema staying at head for the remainder of
    # the run — this test must not leave the shared test database torn down for them.
    restore = _run_alembic(["upgrade", "head"], database_url)
    assert restore.returncode == 0, restore.stderr
