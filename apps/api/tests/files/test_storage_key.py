"""Unit tests for storage_key.py (feature 008, T014, tenant-isolation intent CHK005/CHK006)."""
import uuid

from agenith.files.domain.storage_key import build_storage_key


class TestBuildStorageKey:
    def test_two_different_projects_never_overlap_prefixes(self):
        org_id = uuid.uuid4()
        project_a = uuid.uuid4()
        project_b = uuid.uuid4()
        file_id = uuid.uuid4()

        key_a = build_storage_key("test", org_id, project_a, file_id, "doc.pdf")
        key_b = build_storage_key("test", org_id, project_b, file_id, "doc.pdf")

        assert key_a != key_b
        assert str(project_a) in key_a
        assert str(project_b) not in key_a

    def test_key_uses_identifiers_not_names(self):
        org_id = uuid.uuid4()
        project_id = uuid.uuid4()
        file_id = uuid.uuid4()

        key = build_storage_key("production", org_id, project_id, file_id, "doc.pdf")

        assert str(org_id) in key
        assert str(project_id) in key
        assert str(file_id) in key
        assert "Acme Corp" not in key  # no display name ever passed in

    def test_key_is_environment_prefixed(self):
        key = build_storage_key("staging", uuid.uuid4(), uuid.uuid4(), uuid.uuid4(), "x.txt")
        assert key.startswith("staging/")
