"""Structural release-gate regressions for feature 022.

These do not pretend to publish to GHCR; they prove publication cannot precede scanning and the
human checklist, and that the versioned tag is the image tag source.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RELEASE = (ROOT / ".github/workflows/release.yml").read_text()
CHECKLIST = (ROOT / "docs/operations/RELEASE-CHECKLIST.md").read_text()
ROLLBACK = (ROOT / "docs/operations/ROLLBACK-PROCEDURE.md").read_text()


def test_publish_requires_scan_and_human_checklist_gate():
    assert "needs: [build, scan, checklist-gate]" in RELEASE
    assert "environment: production-release-checklist" in RELEASE
    assert "if: needs.scan.outputs.blocked != 'true'" in RELEASE


def test_irreversible_migration_requires_immediate_backup_confirmation():
    assert "Pre-promotion backup taken" in CHECKLIST
    assert "irreversible" in CHECKLIST.lower()
    assert "checklist-gate" in RELEASE


def test_images_derive_their_version_from_the_pushed_semver_tag():
    assert '"v[0-9]+.[0-9]+.[0-9]+"' in RELEASE
    assert "version=${GITHUB_REF_NAME}" in RELEASE
    assert "docker push" in RELEASE


def test_rollback_uses_previous_image_without_a_build():
    assert "previous known-good versioned image without a new build" in ROLLBACK
    assert "docker compose" in ROLLBACK
