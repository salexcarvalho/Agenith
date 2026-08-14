"""Home Aggregation application service.

Aggregates caller's accessible Projects per FR-015.
Sets has_zero_projects boolean. Assigned-work fields left null/empty
(no work-item feature exists yet).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from agenith.projects.application.project_switcher import ProjectSwitcher
from agenith.projects.infrastructure.repository import ProjectRepository


@dataclass
class HomeAggregation:
    """Home aggregation response."""

    has_zero_projects: bool
    projects: list


class HomeAggregationService:
    """Home aggregation service."""

    def __init__(self, project_repo: ProjectRepository):
        self.project_repo = project_repo

    def execute(self, user_id: uuid.UUID) -> HomeAggregation:
        """Aggregate projects for home view.

        Returns:
            HomeAggregation with has_zero_projects flag and project list.
        """
        switcher = ProjectSwitcher(self.project_repo)
        projects = switcher.execute(user_id)

        return HomeAggregation(
            has_zero_projects=len(projects) == 0,
            projects=projects,
        )
