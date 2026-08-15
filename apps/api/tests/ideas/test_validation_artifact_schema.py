"""Structural test for the IdeaValidationArtifact extensibility point (feature 006, US4: T039, FR-015)."""
import uuid

from sqlalchemy import inspect

from tests.ideas.conftest import setup_project


def _create_idea(client, project_id, title="AI validation host"):
    return client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()


class TestValidationArtifactSchema:
    def test_table_exists_with_only_idea_id_and_created_at(self, db_engine):
        inspector = inspect(db_engine)
        columns = {col["name"] for col in inspector.get_columns("idea_validation_artifacts")}
        assert columns == {"id", "idea_id", "created_at"}

        fks = inspector.get_foreign_keys("idea_validation_artifacts")
        referred_tables = {fk["referred_table"] for fk in fks}
        assert "ideas" in referred_tables

    def test_no_rows_ever_written_by_this_feature(self, client, sent_emails):
        from agenith.ideas.infrastructure.repository import IdeaRepository
        from agenith.identity.api import dependencies as deps_module

        _org, _ws, project = setup_project(client, sent_emails, "w")
        idea = _create_idea(client, project["id"])
        client.post(f"/ideas/{idea['id']}/comments", json={"body": "hi"})
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})

        db = deps_module._session_factory()
        try:
            artifacts = IdeaRepository(db).list_validation_artifacts_for_idea(
                uuid.UUID(idea["id"])
            )
            assert artifacts == []
        finally:
            db.close()
