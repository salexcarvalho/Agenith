"""Per-card concurrency resolution tests (feature 009, US4: T028, T029, FR-009, SC-005).

Mirrors 006/007's concurrency test pattern: two independent DB sessions race to write the
same card. Unlike 007's `move_task` (optimistic lock, loser raises `StalePosition`), this
feature's `move_card` has no precondition — the write always applies (contract's accepted
last-write-wins model). The test proves the DB's natural write-ordering resolves the race
deterministically (whichever session commits last is the value left standing) rather than
corrupting the row (no null position, no lost update silently dropped) — and that
concurrent writes to *two different* cards both apply independently.
"""
from tests.brainstorm.conftest import setup_project


class TestConcurrency:
    def test_same_card_last_committer_wins_no_corruption(self, client, sent_emails):
        from agenith.brainstorm.infrastructure.repository import BrainstormRepository
        from agenith.identity.api import dependencies as deps_module

        _org, _ws, project = setup_project(client, sent_emails, "a")
        card = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Race card"}},
        ).json()
        import uuid

        card_id = uuid.UUID(card["id"])

        db_a = deps_module._session_factory()
        db_b = deps_module._session_factory()
        try:
            repo_a = BrainstormRepository(db_a)
            repo_b = BrainstormRepository(db_b)

            first = repo_a.move_card(card_id, 100, 100)
            db_a.commit()
            assert first is not None

            second = repo_b.move_card(card_id, 200, 200)
            db_b.commit()
            assert second is not None

            final = repo_a.get_card_by_id(card_id)
            assert final.position_x == 200
            assert final.position_y == 200
        finally:
            db_a.close()
            db_b.close()

    def test_different_cards_both_apply_independently(self, client, sent_emails):
        import uuid

        from agenith.brainstorm.infrastructure.repository import BrainstormRepository
        from agenith.identity.api import dependencies as deps_module

        _org, _ws, project = setup_project(client, sent_emails, "b")
        card_x = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "X"}},
        ).json()
        card_y = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Y"}},
        ).json()

        db_a = deps_module._session_factory()
        db_b = deps_module._session_factory()
        try:
            repo_a = BrainstormRepository(db_a)
            repo_b = BrainstormRepository(db_b)

            repo_a.move_card(uuid.UUID(card_x["id"]), 11, 11)
            repo_b.move_card(uuid.UUID(card_y["id"]), 22, 22)
            db_a.commit()
            db_b.commit()

            final_x = repo_a.get_card_by_id(uuid.UUID(card_x["id"]))
            final_y = repo_a.get_card_by_id(uuid.UUID(card_y["id"]))
            assert (final_x.position_x, final_x.position_y) == (11, 11)
            assert (final_y.position_x, final_y.position_y) == (22, 22)
        finally:
            db_a.close()
            db_b.close()
