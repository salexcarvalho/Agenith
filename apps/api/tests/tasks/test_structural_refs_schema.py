"""Schema test: TaskAttachmentRef/TaskGithubRef/TaskSpecRef are inert structural
extensibility points (feature 007, US5→Polish: T057, SC-006, mirrors 006's
`test_validation_artifact_schema.py`)."""
import os

import pytest
from sqlalchemy import inspect

pytestmark = pytest.mark.skipif(
    "AGENITH_TEST_DATABASE_URL" not in os.environ,
    reason="Requires a disposable PostgreSQL database via AGENITH_TEST_DATABASE_URL",
)


class TestStructuralRefsSchema:
    def test_tables_exist_with_only_minimal_columns(self, db_engine):
        """`task_attachment_refs` remains inert per feature 007's own scope. `task_github_refs`
        (016) and `task_spec_refs` (031) are the two extensibility points deliberately extended
        additively — each minimal-column invariant is retired in favor of the extending
        feature's own schema/behavior tests."""
        inspector = inspect(db_engine)
        columns = {col["name"] for col in inspector.get_columns("task_attachment_refs")}
        assert columns == {"id", "task_id", "created_at"}

        spec_ref_columns = {col["name"] for col in inspector.get_columns("task_spec_refs")}
        assert {"id", "task_id", "created_at", "specification_id"}.issubset(spec_ref_columns)

        github_columns = {col["name"] for col in inspector.get_columns("task_github_refs")}
        # 016 then 033 extend this table additively; the 007 invariant is that the original
        # extensibility columns survive, not that no feature ever adds to them.
        assert {
            "id",
            "task_id",
            "created_at",
            "external_id",
            "external_url",
            "status",
            "approval_request_id",
            "repository_link_id",
        }.issubset(github_columns)

    def test_zero_rows_written_by_this_features_own_code_paths(self, client, sent_emails):
        """Feature 007 itself still never writes to any of these tables — task_github_refs rows
        are written exclusively by feature 016's create_issue.py, never by 007's own task routes."""
        from tests.tasks.conftest import setup_project_with_board

        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]
        client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "T"})

        from agenith.identity.api import dependencies as deps_module
        from agenith.tasks.infrastructure.models import (
            TaskAttachmentRefModel,
            TaskGithubRefModel,
            TaskSpecRefModel,
        )

        db = deps_module._session_factory()
        try:
            assert db.query(TaskAttachmentRefModel).count() == 0
            assert db.query(TaskGithubRefModel).count() == 0
            assert db.query(TaskSpecRefModel).count() == 0
        finally:
            db.close()
