"""Correlation ID propagates unchanged from API to worker via job payload (feature 021, FR-010,
SC-005)."""
from agenith.observability.correlation import (
    bind_job_correlation,
    current_correlation_id,
    execution_context,
    with_job_correlation,
)


class TestCorrelationPropagation:
    def test_job_payload_carries_the_originating_requests_correlation_id(self):
        with execution_context(request_id="api-request-abc"):
            payload = with_job_correlation({"task": "do_something"})

        assert payload["correlation_id"] == "api-request-abc"
        assert payload["task"] == "do_something"  # original payload fields preserved

    def test_worker_binds_the_same_id_from_the_payload(self):
        with execution_context(request_id="api-request-xyz"):
            payload = with_job_correlation({"task": "do_something"})

        # Simulates the worker process receiving the payload with no prior bound context.
        assert current_correlation_id() is None
        with bind_job_correlation(payload):
            assert current_correlation_id() == "api-request-xyz"
        assert current_correlation_id() is None

    def test_falls_back_to_a_fresh_id_when_no_request_context_existed_at_enqueue_time(self):
        assert current_correlation_id() is None
        payload = with_job_correlation({"task": "scheduled_thing"})
        assert payload["correlation_id"]  # a fresh ID, not missing/None
