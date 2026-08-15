"""Domain errors for Agents/Skills/Runs (feature 012)."""
from __future__ import annotations


class UnknownAgent(Exception):
    def __init__(self, agent_id: str):
        super().__init__(f"unknown agent: {agent_id}")
        self.agent_id = agent_id


class AgentNotEnabled(Exception):
    def __init__(self, agent_id: str):
        super().__init__(f"agent not enabled: {agent_id}")
        self.agent_id = agent_id


class DelegationTargetNotEnabled(Exception):
    def __init__(self, agent_id: str):
        super().__init__(f"delegation target not enabled: {agent_id}")
        self.agent_id = agent_id


class RunNotFound(Exception):
    pass


class NoActiveGrant(Exception):
    """No active MemoryAccessGrant exists for this (source, target) Project pair (feature 014)."""


class CrossProjectWriteRejected(Exception):
    """A run attempted to write memory to a Project other than the one it is executing in (FR-013)."""


class GrantAuthorityDenied(Exception):
    """The actor lacks governing administrator access to both Projects (FR-006/FR-009)."""


class GrantNotFound(Exception):
    pass


class MemoryRecordNotFound(Exception):
    pass
