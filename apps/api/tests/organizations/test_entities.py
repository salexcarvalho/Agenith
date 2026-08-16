"""Unit tests for Organization domain entities."""

import uuid
from datetime import UTC, datetime

import pytest

from agenith.organizations.domain.entities import Organization


class TestOrganization:
    """Tests for the Organization entity."""

    def test_organization_creation(self):
        """Test creating an Organization entity."""
        org_id = uuid.uuid4()
        creator_id = uuid.uuid4()
        now = datetime.now(UTC)

        org = Organization(
            id=org_id,
            name="Test Org",
            created_by=creator_id,
            created_at=now,
            updated_at=now,
        )

        assert org.id == org_id
        assert org.name == "Test Org"
        assert org.created_by == creator_id
        assert org.created_at == now
        assert org.updated_at == now

    def test_organization_is_frozen(self):
        """Test that Organization is immutable (frozen dataclass)."""
        org = Organization(
            id=uuid.uuid4(),
            name="Test Org",
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        with pytest.raises(AttributeError):
            org.name = "New Name"
