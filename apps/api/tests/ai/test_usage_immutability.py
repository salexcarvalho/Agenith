"""AiUsageRecord is immutable after creation (feature 011, FR-014, T013)."""
from agenith.ai.infrastructure.repository import AiCatalogRepository


class TestUsageRecordImmutability:
    def test_no_update_method_exists_on_repository(self):
        methods = {name for name in dir(AiCatalogRepository) if not name.startswith("_")}
        update_like = {
            m for m in methods if "usage" in m.lower() and ("update" in m.lower() or "set_" in m.lower())
        }
        assert update_like == set(), f"Found update-like methods for usage records: {update_like}"

    def test_create_usage_record_is_the_only_write_path(self):
        methods = {name for name in dir(AiCatalogRepository) if "usage" in name.lower()}
        assert methods == {"create_usage_record", "get_usage_record", "list_usage_records"}
