"""Repository for SpecKit Product Integration (feature 015).

No update method exists for `content_snapshot` (SpecKitContext) or `export_content`
(SpecKitExport) — write-once fields (FR-003/FR-013, T010's structural immutability test).
`mark_submitted_for_export` only ever flips the boolean/reference fields governing the
export-request lifecycle, never the snapshot content itself.
"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.speckit.domain.entities import (
    SpecKitContext,
    SpecKitDraftSuggestion,
    SpecKitExport,
    SuggestionStatus,
)
from agenith.speckit.infrastructure.models import (
    SpecKitContextModel,
    SpecKitDraftSuggestionModel,
    SpecKitExportModel,
)


class SpecKitRepository:
    def __init__(self, db: DbSession):
        self.db = db

    # --- Context ---

    def create_context(self, project_id: uuid.UUID, content_snapshot: str, assembled_by: uuid.UUID) -> SpecKitContext:
        model = SpecKitContextModel(
            id=uuid.uuid4(),
            project_id=project_id,
            content_snapshot=content_snapshot,
            assembled_by=assembled_by,
            created_at=datetime.now(UTC),
            submitted_for_export=False,
            approval_request_id=None,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._context_to_entity(model)

    def get_context_by_id(self, context_id: uuid.UUID) -> SpecKitContext | None:
        model = self.db.get(SpecKitContextModel, context_id)
        return self._context_to_entity(model) if model else None

    def mark_submitted_for_export(
        self, context_id: uuid.UUID, approval_request_id: uuid.UUID | None
    ) -> SpecKitContext:
        model = self.db.get(SpecKitContextModel, context_id)
        assert model is not None
        model.submitted_for_export = True
        model.approval_request_id = approval_request_id
        self.db.commit()
        self.db.refresh(model)
        return self._context_to_entity(model)

    def reset_submission(self, context_id: uuid.UUID) -> SpecKitContext:
        """Reopens a context for revision/resubmission after its export request was rejected
        (FR-010) — clears `submitted_for_export`/`approval_request_id`, never touches content."""
        model = self.db.get(SpecKitContextModel, context_id)
        assert model is not None
        model.submitted_for_export = False
        model.approval_request_id = None
        self.db.commit()
        self.db.refresh(model)
        return self._context_to_entity(model)

    def amend_context_content(self, context_id: uuid.UUID, content_snapshot: str) -> SpecKitContext:
        """Pre-export composition amendment only (accepting a draft suggestion, FR-005) — the
        application layer MUST refuse to call this once `submitted_for_export` is true."""
        model = self.db.get(SpecKitContextModel, context_id)
        assert model is not None
        model.content_snapshot = content_snapshot
        self.db.commit()
        self.db.refresh(model)
        return self._context_to_entity(model)

    # --- Draft suggestions ---

    def create_draft_suggestion(
        self, context_id: uuid.UUID, source_run_id: uuid.UUID | None, suggested_content: str
    ) -> SpecKitDraftSuggestion:
        model = SpecKitDraftSuggestionModel(
            id=uuid.uuid4(),
            context_id=context_id,
            source_run_id=source_run_id,
            suggested_content=suggested_content,
            status=SuggestionStatus.PENDING.value,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._suggestion_to_entity(model)

    def get_suggestion_by_id(self, suggestion_id: uuid.UUID) -> SpecKitDraftSuggestion | None:
        model = self.db.get(SpecKitDraftSuggestionModel, suggestion_id)
        return self._suggestion_to_entity(model) if model else None

    def set_suggestion_status(self, suggestion_id: uuid.UUID, status: SuggestionStatus) -> SpecKitDraftSuggestion:
        model = self.db.get(SpecKitDraftSuggestionModel, suggestion_id)
        assert model is not None
        model.status = status.value
        self.db.commit()
        self.db.refresh(model)
        return self._suggestion_to_entity(model)

    # --- Exports ---

    def create_export(
        self,
        project_id: uuid.UUID,
        context_id: uuid.UUID,
        approval_request_id: uuid.UUID | None,
        export_content: str,
        version_label: str,
    ) -> SpecKitExport:
        model = SpecKitExportModel(
            id=uuid.uuid4(),
            project_id=project_id,
            context_id=context_id,
            approval_request_id=approval_request_id,
            export_content=export_content,
            version_label=version_label,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._export_to_entity(model)

    def get_export_by_id(self, export_id: uuid.UUID) -> SpecKitExport | None:
        model = self.db.get(SpecKitExportModel, export_id)
        return self._export_to_entity(model) if model else None

    def get_export_by_context_id(self, context_id: uuid.UUID) -> SpecKitExport | None:
        model = self.db.execute(
            select(SpecKitExportModel).where(SpecKitExportModel.context_id == context_id)
        ).scalar_one_or_none()
        return self._export_to_entity(model) if model else None

    def list_exports_for_project(self, project_id: uuid.UUID) -> list[SpecKitExport]:
        models = self.db.execute(
            select(SpecKitExportModel)
            .where(SpecKitExportModel.project_id == project_id)
            .order_by(SpecKitExportModel.created_at)
        ).scalars().all()
        return [self._export_to_entity(m) for m in models]

    # --- Conversion helpers ---

    def _context_to_entity(self, model: SpecKitContextModel) -> SpecKitContext:
        return SpecKitContext(
            id=model.id,
            project_id=model.project_id,
            content_snapshot=model.content_snapshot,
            assembled_by=model.assembled_by,
            created_at=model.created_at,
            submitted_for_export=model.submitted_for_export,
            approval_request_id=model.approval_request_id,
        )

    def _suggestion_to_entity(self, model: SpecKitDraftSuggestionModel) -> SpecKitDraftSuggestion:
        return SpecKitDraftSuggestion(
            id=model.id,
            context_id=model.context_id,
            source_run_id=model.source_run_id,
            suggested_content=model.suggested_content,
            status=SuggestionStatus(model.status),
            created_at=model.created_at,
        )

    def _export_to_entity(self, model: SpecKitExportModel) -> SpecKitExport:
        return SpecKitExport(
            id=model.id,
            project_id=model.project_id,
            context_id=model.context_id,
            approval_request_id=model.approval_request_id,
            export_content=model.export_content,
            version_label=model.version_label,
            created_at=model.created_at,
        )
