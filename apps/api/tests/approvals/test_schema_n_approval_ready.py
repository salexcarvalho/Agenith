import uuid

from agenith.approvals.domain.entities import DecisionType
from agenith.approvals.infrastructure.repository import ApprovalRepository
from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _db():
    from agenith.identity.api import dependencies as deps_module

    return deps_module._session_factory()


class TestSchemaNApprovalReady:
    def test_second_decision_row_against_same_request_is_schema_valid(self, client, sent_emails):
        """FR-009: ApprovalDecision has no unique constraint on (request_id, approver_id) — a
        second row against the same request must not violate any schema constraint, proving the
        schema doesn't block a future N-approval quorum feature (US4, structural review only).
        """
        _org, _ws, project = setup_project(client, sent_emails, "n-approval")
        pm_id = str(user_id_of(client))

        check = client.post(
            "/internal/approvals/check",
            json={"risk_class": "EXTERNAL_WRITE", "project_id": project["id"], "actor_id": pm_id, "action_context": {}},
        ).json()
        request_id = uuid.UUID(check["request_id"])

        approver_1 = new_client_for(client, sent_emails, "n-approval-1@example.com")
        approver_2 = new_client_for(client, sent_emails, "n-approval-2@example.com")
        seed_project_membership(user_id_of(approver_1), project["id"], role="MEMBER", approver=True)
        seed_project_membership(user_id_of(approver_2), project["id"], role="MEMBER", approver=True)

        db = _db()
        try:
            repo = ApprovalRepository(db)
            repo.add_decision(
                request_id=request_id, approver_id=user_id_of(approver_1), decision=DecisionType.APPROVE, rationale="first"
            )
            # A second decision row against the SAME request — no unique-constraint violation.
            repo.add_decision(
                request_id=request_id, approver_id=user_id_of(approver_2), decision=DecisionType.APPROVE, rationale="second"
            )
            decisions = repo.list_decisions_for_request(request_id)
        finally:
            db.close()

        assert len(decisions) == 2
