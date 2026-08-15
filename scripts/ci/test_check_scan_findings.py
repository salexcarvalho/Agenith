"""Tests for check_scan_findings.py (feature 022, FR-012, FR-013, FR-013a, SC-004, SC-005)."""
import datetime

from check_scan_findings import Waiver, check

TODAY = datetime.date(2026, 8, 15)


class TestPipAudit:
    def test_any_finding_blocks_no_native_severity(self):
        raw = {
            "dependencies": [
                {"name": "requests", "version": "2.25.0", "vulns": [{"id": "GHSA-xxxx-yyyy-zzzz"}]}
            ]
        }
        blocking, waived, _ = check("dependency-python", raw, [], TODAY)
        assert len(blocking) == 1
        assert blocking[0].finding_id == "GHSA-xxxx-yyyy-zzzz"
        assert waived == []

    def test_no_findings_passes_clean(self):
        raw = {"dependencies": [{"name": "requests", "version": "2.31.0", "vulns": []}]}
        blocking, waived, _ = check("dependency-python", raw, [], TODAY)
        assert blocking == waived == []


class TestNpmAudit:
    def test_critical_severity_blocks(self):
        raw = {
            "vulnerabilities": {
                "lodash": {"severity": "critical", "via": [{"source": "CVE-2021-00000"}]}
            }
        }
        blocking, _, _ = check("dependency-node", raw, [], TODAY)
        assert len(blocking) == 1

    def test_moderate_severity_does_not_block(self):
        raw = {"vulnerabilities": {"lodash": {"severity": "moderate", "via": [{"source": "x"}]}}}
        blocking, _, _ = check("dependency-node", raw, [], TODAY)
        assert blocking == []


class TestSecretScan:
    def test_any_true_positive_blocks(self):
        raw = {"findings": [{"RuleID": "aws-access-key", "File": "apps/api/leaked.py"}]}
        blocking, _, _ = check("secret", raw, [], TODAY)
        assert len(blocking) == 1
        assert blocking[0].finding_id == "aws-access-key"


class TestContainerScan:
    def test_critical_cve_blocks(self):
        raw = {
            "Results": [
                {"Vulnerabilities": [{"VulnerabilityID": "CVE-2024-11111", "PkgName": "openssl", "Severity": "CRITICAL"}]}
            ]
        }
        blocking, _, _ = check("container", raw, [], TODAY)
        assert len(blocking) == 1

    def test_high_severity_does_not_block(self):
        raw = {
            "Results": [
                {"Vulnerabilities": [{"VulnerabilityID": "CVE-2024-22222", "PkgName": "openssl", "Severity": "HIGH"}]}
            ]
        }
        blocking, _, _ = check("container", raw, [], TODAY)
        assert blocking == []


class TestWaivers:
    def test_active_waiver_suppresses_blocking(self):
        raw = {"findings": [{"RuleID": "test-secret-rule", "File": "x.py"}]}
        waivers = [Waiver("test-secret-rule", "accepted risk", "jane", "2027-01-01")]
        blocking, waived, _ = check("secret", raw, waivers, TODAY)
        assert blocking == []
        assert len(waived) == 1

    def test_expired_waiver_no_longer_suppresses(self):
        raw = {"findings": [{"RuleID": "test-secret-rule", "File": "x.py"}]}
        waivers = [Waiver("test-secret-rule", "accepted risk", "jane", "2020-01-01")]
        blocking, waived, _ = check("secret", raw, waivers, TODAY)
        assert len(blocking) == 1
        assert waived == []

    def test_waiver_with_no_expiry_still_suppresses_but_is_flagged(self):
        raw = {"findings": [{"RuleID": "test-secret-rule", "File": "x.py"}]}
        waivers = [Waiver("test-secret-rule", "accepted risk", "jane", None)]
        blocking, waived, indefinite = check("secret", raw, waivers, TODAY)
        assert blocking == []
        assert len(waived) == 1
        assert len(indefinite) == 1
        assert indefinite[0].approved_by == "jane"

    def test_waiver_for_a_different_finding_id_does_not_suppress(self):
        raw = {"findings": [{"RuleID": "test-secret-rule", "File": "x.py"}]}
        waivers = [Waiver("some-other-rule", "unrelated", "jane", None)]
        blocking, waived, _ = check("secret", raw, waivers, TODAY)
        assert len(blocking) == 1
        assert waived == []
