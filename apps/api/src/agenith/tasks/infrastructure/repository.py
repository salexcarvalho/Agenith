"""Task repository (CRUD, movement, checklist, comments, dependencies, activity)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import (
    DEFAULT_TASK_TYPE,
    Task,
    TaskChecklistItem,
    TaskComment,
    TaskDependency,
    TaskPlan,
    TaskPlanEntry,
)
from agenith.tasks.domain.errors import StalePosition, WipLimitExceeded
from agenith.tasks.infrastructure.models import (
    TaskAssigneeModel,
    TaskChecklistItemModel,
    TaskCommentModel,
    TaskDependencyModel,
    TaskModel,
    TaskMoveLogModel,
    TaskPlanEntryModel,
    TaskPlanModel,
)


class TaskRepository:
    """Repository for Task, TaskAssignee, TaskChecklistItem, TaskComment, TaskDependency."""

    def __init__(self, db: DbSession):
        self.db = db

    # Task

    def get_last_position_in_column(self, column_id: uuid.UUID) -> str | None:
        model = (
            self.db.query(TaskModel)
            .filter(TaskModel.column_id == column_id)
            .order_by(TaskModel.position.desc())
            .first()
        )
        return model.position if model is not None else None

    def create_task(
        self,
        id: uuid.UUID,
        project_id: uuid.UUID,
        board_id: uuid.UUID,
        column_id: uuid.UUID,
        title: str,
        description: str | None,
        priority: str | None,
        due_date,
        labels: list[str] | None,
        idea_id: uuid.UUID | None,
        position: str,
        reporter_id: uuid.UUID,
        assignee_ids: list[uuid.UUID] | None = None,
    ) -> Task:
        now = datetime.now(UTC)
        model = TaskModel(
            id=id,
            project_id=project_id,
            board_id=board_id,
            column_id=column_id,
            title=title,
            description=description,
            priority=priority,
            due_date=due_date,
            labels=labels,
            task_type=DEFAULT_TASK_TYPE,
            idea_id=idea_id,
            position=position,
            reporter_id=reporter_id,
            created_at=now,
            updated_at=now,
        )
        self.db.add(model)
        self.db.flush()

        for user_id in assignee_ids or []:
            self.db.add(TaskAssigneeModel(task_id=id, user_id=user_id, assigned_at=now))
        self.db.flush()

        return self._task_model_to_entity(model)

    def get_task_by_id(self, task_id: uuid.UUID) -> Task | None:
        model = self.db.query(TaskModel).filter_by(id=task_id).first()
        return self._task_model_to_entity(model) if model is not None else None

    def list_tasks_for_board(self, board_id: uuid.UUID) -> list[Task]:
        models = (
            self.db.query(TaskModel)
            .filter(TaskModel.board_id == board_id)
            .order_by(TaskModel.position.asc())
            .all()
        )
        return [self._task_model_to_entity(model) for model in models]

    def update_task_fields(
        self,
        task_id: uuid.UUID,
        title: str | None = None,
        description: str | None = None,
        description_provided: bool = False,
        priority: str | None = None,
        priority_provided: bool = False,
        due_date=None,
        due_date_provided: bool = False,
        labels: list[str] | None = None,
        labels_provided: bool = False,
        assignee_ids: list[uuid.UUID] | None = None,
        assignee_ids_provided: bool = False,
        start_date=None,
        start_date_provided: bool = False,
        estimate_days: float | None = None,
        estimate_days_provided: bool = False,
        milestone: bool | None = None,
        progress: int | None = None,
    ) -> Task | None:
        model = self.db.query(TaskModel).filter_by(id=task_id).first()
        if model is None:
            return None
        if title is not None:
            model.title = title
        if description_provided:
            model.description = description
        if priority_provided:
            model.priority = priority
        if due_date_provided:
            model.due_date = due_date
        if labels_provided:
            model.labels = labels
        if start_date_provided:
            model.start_date = start_date
        if estimate_days_provided:
            model.estimate_days = estimate_days
        if milestone is not None:
            model.milestone = milestone
        if progress is not None:
            model.progress = progress
        model.updated_at = datetime.now(UTC)
        self.db.flush()

        if assignee_ids_provided:
            self.db.query(TaskAssigneeModel).filter_by(task_id=task_id).delete()
            self.db.flush()
            now = datetime.now(UTC)
            for user_id in assignee_ids or []:
                self.db.add(TaskAssigneeModel(task_id=task_id, user_id=user_id, assigned_at=now))
            self.db.flush()

        return self._task_model_to_entity(model)

    def list_assignee_ids(self, task_id: uuid.UUID) -> list[uuid.UUID]:
        rows = self.db.query(TaskAssigneeModel.user_id).filter_by(task_id=task_id).all()
        return [row[0] for row in rows]

    def move_task(
        self,
        task_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        expected_column_id: uuid.UUID,
        expected_position: str,
        new_column_id: uuid.UUID,
        new_position: str,
    ) -> Task:
        """Atomically move a Task, enforcing the target Column's WIP limit (FR-008) and
        rejecting stale moves (FR-009).

        Locks the target Column row first (`SELECT ... FOR UPDATE`) so concurrent moves
        into the same WIP-limited Column serialize on that lock before recounting Tasks
        already in it — this is what makes "two simultaneous moves into a limit-1
        Column: exactly one succeeds" hold under real concurrency, not just logically.

        Raises:
            WipLimitExceeded: If `new_column_id` is at its WIP limit.
            StalePosition: If the Task's column/position changed since the caller last read it.
        """
        from agenith.boards.infrastructure.models import ColumnModel

        wip_limit_row = self.db.execute(
            select(ColumnModel.wip_limit).where(ColumnModel.id == new_column_id).with_for_update()
        ).first()
        if wip_limit_row is not None and wip_limit_row[0] is not None:
            current_count = self.db.execute(
                select(func.count())
                .select_from(TaskModel)
                .where(TaskModel.column_id == new_column_id, TaskModel.id != task_id)
            ).scalar_one()
            if current_count >= wip_limit_row[0]:
                raise WipLimitExceeded(wip_limit_row[0])

        result = self.db.execute(
            update(TaskModel)
            .where(
                TaskModel.id == task_id,
                TaskModel.column_id == expected_column_id,
                TaskModel.position == expected_position,
            )
            .values(column_id=new_column_id, position=new_position, updated_at=datetime.now(UTC))
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            raise StalePosition(f"Task {task_id} position changed concurrently")

        self.db.add(
            TaskMoveLogModel(
                id=uuid.uuid4(),
                task_id=task_id,
                actor_user_id=actor_user_id,
                from_column_id=expected_column_id,
                to_column_id=new_column_id,
                created_at=datetime.now(UTC),
            )
        )
        self.db.flush()

        model = self.db.query(TaskModel).filter_by(id=task_id).first()
        assert model is not None
        return self._task_model_to_entity(model)

    def list_move_log_for_task(self, task_id: uuid.UUID) -> list[TaskMoveLogModel]:
        return (
            self.db.query(TaskMoveLogModel)
            .filter(TaskMoveLogModel.task_id == task_id)
            .order_by(TaskMoveLogModel.created_at.asc())
            .all()
        )

    # Checklist

    def get_last_checklist_position(self, task_id: uuid.UUID) -> str | None:
        model = (
            self.db.query(TaskChecklistItemModel)
            .filter(TaskChecklistItemModel.task_id == task_id)
            .order_by(TaskChecklistItemModel.position.desc())
            .first()
        )
        return model.position if model is not None else None

    def add_checklist_item(
        self, id: uuid.UUID, task_id: uuid.UUID, text: str, position: str
    ) -> TaskChecklistItem:
        model = TaskChecklistItemModel(
            id=id, task_id=task_id, text=text, completed=False, position=position,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.flush()
        return self._checklist_item_model_to_entity(model)

    def get_checklist_item_by_id(self, item_id: uuid.UUID) -> TaskChecklistItem | None:
        model = self.db.query(TaskChecklistItemModel).filter_by(id=item_id).first()
        return self._checklist_item_model_to_entity(model) if model is not None else None

    def update_checklist_item(
        self,
        item_id: uuid.UUID,
        text: str | None = None,
        completed: bool | None = None,
        position: str | None = None,
    ) -> TaskChecklistItem | None:
        model = self.db.query(TaskChecklistItemModel).filter_by(id=item_id).first()
        if model is None:
            return None
        if text is not None:
            model.text = text
        if completed is not None:
            model.completed = completed
        if position is not None:
            model.position = position
        self.db.flush()
        return self._checklist_item_model_to_entity(model)

    def list_checklist_items_for_task(self, task_id: uuid.UUID) -> list[TaskChecklistItem]:
        models = (
            self.db.query(TaskChecklistItemModel)
            .filter(TaskChecklistItemModel.task_id == task_id)
            .order_by(TaskChecklistItemModel.position.asc())
            .all()
        )
        return [self._checklist_item_model_to_entity(model) for model in models]

    # Comments

    def add_comment(
        self, id: uuid.UUID, task_id: uuid.UUID, author_user_id: uuid.UUID, body: str
    ) -> TaskComment:
        model = TaskCommentModel(
            id=id, task_id=task_id, author_user_id=author_user_id, body=body,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.flush()
        return self._comment_model_to_entity(model)

    def get_comment_by_id(self, comment_id: uuid.UUID) -> TaskComment | None:
        model = self.db.query(TaskCommentModel).filter_by(id=comment_id).first()
        return self._comment_model_to_entity(model) if model is not None else None

    def edit_comment(self, comment_id: uuid.UUID, body: str) -> TaskComment | None:
        model = self.db.query(TaskCommentModel).filter_by(id=comment_id).first()
        if model is None:
            return None
        model.body = body
        model.edited_at = datetime.now(UTC)
        self.db.flush()
        return self._comment_model_to_entity(model)

    def delete_comment(self, comment_id: uuid.UUID) -> TaskComment | None:
        model = self.db.query(TaskCommentModel).filter_by(id=comment_id).first()
        if model is None:
            return None
        model.deleted_at = datetime.now(UTC)
        self.db.flush()
        return self._comment_model_to_entity(model)

    def list_comments_for_task(self, task_id: uuid.UUID) -> list[TaskComment]:
        models = (
            self.db.query(TaskCommentModel)
            .filter(TaskCommentModel.task_id == task_id)
            .order_by(TaskCommentModel.created_at.asc())
            .all()
        )
        return [self._comment_model_to_entity(model) for model in models]

    # Dependencies

    def list_dependency_edges_for_project(
        self, project_id: uuid.UUID
    ) -> list[tuple[uuid.UUID, uuid.UUID]]:
        rows = (
            self.db.query(TaskDependencyModel.blocking_task_id, TaskDependencyModel.blocked_task_id)
            .filter(TaskDependencyModel.project_id == project_id)
            .all()
        )
        return [(row[0], row[1]) for row in rows]

    def create_dependency(
        self,
        id: uuid.UUID,
        project_id: uuid.UUID,
        blocking_task_id: uuid.UUID,
        blocked_task_id: uuid.UUID,
        created_by: uuid.UUID,
    ) -> TaskDependency:
        model = TaskDependencyModel(
            id=id,
            project_id=project_id,
            blocking_task_id=blocking_task_id,
            blocked_task_id=blocked_task_id,
            created_by=created_by,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.flush()
        return self._dependency_model_to_entity(model)

    def list_dependencies_for_task(self, task_id: uuid.UUID) -> list[TaskDependency]:
        models = (
            self.db.query(TaskDependencyModel)
            .filter(
                (TaskDependencyModel.blocking_task_id == task_id)
                | (TaskDependencyModel.blocked_task_id == task_id)
            )
            .order_by(TaskDependencyModel.created_at.asc())
            .all()
        )
        return [self._dependency_model_to_entity(model) for model in models]

    # Entity converters

    def _task_model_to_entity(self, model: TaskModel) -> Task:
        return Task(
            id=model.id,
            project_id=model.project_id,
            board_id=model.board_id,
            column_id=model.column_id,
            title=model.title,
            description=model.description,
            priority=model.priority,
            due_date=model.due_date,
            labels=list(model.labels) if model.labels else [],
            task_type=model.task_type,
            idea_id=model.idea_id,
            position=model.position,
            reporter_id=model.reporter_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
            assignee_ids=self.list_assignee_ids(model.id),
            start_date=model.start_date,
            estimate_days=float(model.estimate_days) if model.estimate_days is not None else None,
            milestone=model.milestone,
            progress=model.progress,
        )

    @staticmethod
    def _checklist_item_model_to_entity(model: TaskChecklistItemModel) -> TaskChecklistItem:
        return TaskChecklistItem(
            id=model.id,
            task_id=model.task_id,
            text=model.text,
            completed=model.completed,
            position=model.position,
            created_at=model.created_at,
        )

    @staticmethod
    def _comment_model_to_entity(model: TaskCommentModel) -> TaskComment:
        return TaskComment(
            id=model.id,
            task_id=model.task_id,
            author_user_id=model.author_user_id,
            body=model.body,
            created_at=model.created_at,
            edited_at=model.edited_at,
            deleted_at=model.deleted_at,
        )

    @staticmethod
    def _dependency_model_to_entity(model: TaskDependencyModel) -> TaskDependency:
        return TaskDependency(
            id=model.id,
            project_id=model.project_id,
            blocking_task_id=model.blocking_task_id,
            blocked_task_id=model.blocked_task_id,
            created_by=model.created_by,
            created_at=model.created_at,
        )


# --- Task plans (feature 031) ---


def _plan_to_entity(model: TaskPlanModel) -> TaskPlan:
    return TaskPlan(
        id=model.id, project_id=model.project_id, specification_id=model.specification_id,
        run_id=model.run_id, status=model.status, generated_by=model.generated_by,
        applied_by=model.applied_by, board_id=model.board_id, column_id=model.column_id,
        approval_request_id=model.approval_request_id,
        created_at=model.created_at, updated_at=model.updated_at,
    )


def _plan_entry_to_entity(model: TaskPlanEntryModel) -> TaskPlanEntry:
    return TaskPlanEntry(
        id=model.id, plan_id=model.plan_id, position=model.position, title=model.title,
        description=model.description, priority=model.priority, removed=model.removed,
        created_task_id=model.created_task_id,
    )


class TaskPlanRepository:
    """Persistence for TaskPlans (feature 031)."""

    def __init__(self, db: DbSession):
        self.db = db

    def create_plan(
        self,
        project_id: uuid.UUID,
        specification_id: uuid.UUID,
        run_id: uuid.UUID,
        generated_by: uuid.UUID,
        status: str,
    ) -> TaskPlan:
        model = TaskPlanModel(
            project_id=project_id, specification_id=specification_id, run_id=run_id,
            generated_by=generated_by, status=status,
        )
        self.db.add(model)
        self.db.flush()
        return _plan_to_entity(model)

    def add_entry(
        self, plan_id: uuid.UUID, position: int, title: str, description: str, priority: str | None
    ) -> TaskPlanEntry:
        model = TaskPlanEntryModel(
            plan_id=plan_id, position=position, title=title, description=description, priority=priority
        )
        self.db.add(model)
        self.db.flush()
        return _plan_entry_to_entity(model)

    def get_plan(self, plan_id: uuid.UUID) -> TaskPlan | None:
        model = self.db.get(TaskPlanModel, plan_id)
        return _plan_to_entity(model) if model else None

    def list_plans_for_specifications(self, specification_ids: list[uuid.UUID]) -> list[TaskPlan]:
        if not specification_ids:
            return []
        models = self.db.scalars(
            select(TaskPlanModel)
            .where(TaskPlanModel.specification_id.in_(specification_ids))
            .order_by(TaskPlanModel.created_at.desc())
        ).all()
        return [_plan_to_entity(m) for m in models]

    def get_generating(self, specification_id: uuid.UUID) -> TaskPlan | None:
        model = self.db.scalars(
            select(TaskPlanModel).where(
                TaskPlanModel.specification_id == specification_id,
                TaskPlanModel.status == "generating",
            )
        ).first()
        return _plan_to_entity(model) if model else None

    def list_entries(self, plan_id: uuid.UUID) -> list[TaskPlanEntry]:
        models = self.db.scalars(
            select(TaskPlanEntryModel)
            .where(TaskPlanEntryModel.plan_id == plan_id)
            .order_by(TaskPlanEntryModel.position)
        ).all()
        return [_plan_entry_to_entity(m) for m in models]

    def get_entry(self, entry_id: uuid.UUID) -> TaskPlanEntry | None:
        model = self.db.get(TaskPlanEntryModel, entry_id)
        return _plan_entry_to_entity(model) if model else None

    def update_entry(
        self,
        entry_id: uuid.UUID,
        title: str | None = None,
        description: str | None = None,
        priority: str | None = None,
        removed: bool | None = None,
        created_task_id: uuid.UUID | None = None,
    ) -> TaskPlanEntry | None:
        model = self.db.get(TaskPlanEntryModel, entry_id)
        if model is None:
            return None
        if title is not None:
            model.title = title
        if description is not None:
            model.description = description
        if priority is not None:
            model.priority = priority
        if removed is not None:
            model.removed = removed
        if created_task_id is not None:
            model.created_task_id = created_task_id
        self.db.flush()
        return _plan_entry_to_entity(model)

    def set_plan_status(
        self,
        plan_id: uuid.UUID,
        status: str,
        applied_by: uuid.UUID | None = None,
        board_id: uuid.UUID | None = None,
        column_id: uuid.UUID | None = None,
        approval_request_id: uuid.UUID | None = None,
    ) -> TaskPlan | None:
        model = self.db.get(TaskPlanModel, plan_id)
        if model is None:
            return None
        model.status = status
        if applied_by is not None:
            model.applied_by = applied_by
        if board_id is not None:
            model.board_id = board_id
        if column_id is not None:
            model.column_id = column_id
        if approval_request_id is not None:
            model.approval_request_id = approval_request_id
        self.db.flush()
        return _plan_to_entity(model)

    def supersede_proposed(self, specification_id: uuid.UUID) -> None:
        model = self.db.scalars(
            select(TaskPlanModel).where(
                TaskPlanModel.specification_id == specification_id,
                TaskPlanModel.status == "proposed",
            )
        ).first()
        if model is not None:
            model.status = "superseded"
            self.db.flush()

    def add_spec_ref(self, task_id: uuid.UUID, specification_id: uuid.UUID) -> None:
        from agenith.tasks.infrastructure.models import TaskSpecRefModel

        self.db.add(TaskSpecRefModel(task_id=task_id, specification_id=specification_id))
        self.db.flush()
