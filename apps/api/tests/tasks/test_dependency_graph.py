"""Unit tests for TaskDependency cycle detection (feature 007, Foundational, T015)."""

import itertools
import uuid

from agenith.tasks.domain.dependency_graph import would_create_cycle


def _uuids(n: int) -> list[uuid.UUID]:
    return [uuid.uuid4() for _ in range(n)]


class TestWouldCreateCycle:
    def test_no_edges_no_cycle(self):
        a, b = _uuids(2)
        assert would_create_cycle([], a, b) is False

    def test_direct_two_node_cycle_rejected(self):
        a, b = _uuids(2)
        edges = [(a, b)]  # a blocks b
        assert would_create_cycle(edges, b, a) is True  # b blocks a would close the loop

    def test_three_node_cycle_rejected(self):
        a, b, c = _uuids(3)
        edges = [(a, b), (b, c)]  # a blocks b, b blocks c
        assert would_create_cycle(edges, c, a) is True  # c blocks a would close a->b->c->a

    def test_longer_n_node_cycle_rejected(self):
        nodes = _uuids(6)
        edges = list(itertools.pairwise(nodes))  # chain: 0->1->2->3->4->5
        assert would_create_cycle(edges, nodes[5], nodes[0]) is True

    def test_self_loop_rejected(self):
        a = uuid.uuid4()
        assert would_create_cycle([], a, a) is True

    def test_non_cyclic_graph_accepted(self):
        a, b, c, d = _uuids(4)
        edges = [(a, b), (a, c)]
        assert would_create_cycle(edges, b, d) is False
        assert would_create_cycle(edges, c, d) is False

    def test_unrelated_branch_not_falsely_flagged(self):
        a, b, c, d = _uuids(4)
        edges = [(a, b), (c, d)]  # two disjoint chains
        assert would_create_cycle(edges, b, c) is False
