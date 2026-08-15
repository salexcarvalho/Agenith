"""A non-request-originated job generates its own fresh correlation ID (feature 021, FR-010,
CHK005)."""
from agenith.observability.correlation import (
    current_correlation_id,
    execution_context,
    new_correlation_id,
)


class TestCorrelationBackgroundJob:
    def test_generates_a_fresh_id_with_no_inbound_request_context(self):
        assert current_correlation_id() is None  # no request bound at all — a background job's starting point

        correlation_id = new_correlation_id()
        assert correlation_id

        with execution_context(request_id=correlation_id):
            assert current_correlation_id() == correlation_id

        # Exactly one correlation identifier for the whole unit of work — cleared after.
        assert current_correlation_id() is None

    def test_two_background_jobs_get_different_ids(self):
        assert new_correlation_id() != new_correlation_id()
