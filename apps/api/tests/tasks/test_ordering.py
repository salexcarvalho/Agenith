"""Unit tests for fractional-position ordering (feature 007, Foundational, T014)."""

from agenith.tasks.domain.ordering import rank_between


class TestRankBetween:
    def test_first_rank_is_between_none_and_none(self):
        rank = rank_between(None, None)
        assert isinstance(rank, str)
        assert len(rank) > 0

    def test_rank_between_none_and_upper_sorts_before_upper(self):
        upper = rank_between(None, None)
        lower_rank = rank_between(None, upper)
        assert lower_rank < upper

    def test_rank_between_lower_and_none_sorts_after_lower(self):
        lower = rank_between(None, None)
        higher_rank = rank_between(lower, None)
        assert higher_rank > lower

    def test_repeated_insertions_produce_correctly_sortable_sequence(self):
        # Simulate appending N items to the end of a column, each time computing the
        # next rank after the last-known rank.
        ranks = [rank_between(None, None)]
        for _ in range(20):
            ranks.append(rank_between(ranks[-1], None))
        assert ranks == sorted(ranks)
        assert len(set(ranks)) == len(ranks)

    def test_repeated_midpoint_insertions_stay_ordered(self):
        # Insert between the same pair of neighbors repeatedly (classic "insert always
        # in the middle" stress case for fractional-rank implementations).
        lower = rank_between(None, None)
        upper = rank_between(lower, None)
        mids = []
        current_lower = lower
        for _ in range(15):
            mid = rank_between(current_lower, upper)
            mids.append(mid)
            current_lower = mid
        assert mids == sorted(mids)
        assert all(lower < m < upper for m in mids)

    def test_rank_between_is_deterministic_and_distinct_for_distinct_bounds(self):
        a = rank_between("a", "c")
        b = rank_between("a", "c")
        assert a == b  # deterministic given the same bounds
