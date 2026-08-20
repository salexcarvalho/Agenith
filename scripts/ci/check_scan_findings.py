#!/usr/bin/env python3
"""Normalizes a security-scan tool's JSON output into findings, applies security-waivers.yml,
and exits non-zero if any unwaived known-critical finding remains (feature 022, FR-012, FR-013,
FR-013a, research.md Decision 5).

Each scan type uses its own tool's native severity taxonomy (FR-013a) — the three scan types are
not required to share one unified severity scale, only to each apply their own tool's
critical-equivalent threshold:
  - dependency-python (pip-audit): pip-audit's own JSON output carries no graded severity field at
    all (it is a binary vulnerable/not-vulnerable advisory scanner) — its own critical-equivalent
    threshold is therefore "any reported finding", documented here rather than silently assumed.
  - dependency-node (npm audit): native severity grades (critical/high/moderate/low) — only
    "critical" blocks.
  - secret (gitleaks-class scanner): secret scanners have no graded severity — any true-positive
    detection is treated as critical (FR-013a, explicit).
  - container (trivy-class scanner): native CVSS severity grades (CRITICAL/HIGH/MEDIUM/LOW) — only
    "CRITICAL" blocks.

Usage:
    check_scan_findings.py <scan_type> <findings_json_path> [--waivers <path>] [--today <YYYY-MM-DD>]

Exit code 0: no unwaived critical finding (or none at all).
Exit code 1: at least one unwaived critical finding.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from dataclasses import dataclass

import yaml

SCAN_TYPES = ("dependency-python", "dependency-node", "secret", "container")


@dataclass(frozen=True)
class Finding:
    finding_id: str
    description: str
    is_critical: bool


@dataclass(frozen=True)
class Waiver:
    finding_id: str
    reason: str
    approved_by: str
    expires_at: str | None

    def is_active(self, today: datetime.date) -> bool:
        if self.expires_at is None:
            return True  # indefinite — still active, but flagged for re-review separately (FR-013)
        return datetime.date.fromisoformat(self.expires_at) >= today

    def needs_re_review_flag(self) -> bool:
        return self.expires_at is None


def load_waivers(path: str) -> list[Waiver]:
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    return [
        Waiver(
            finding_id=w["finding_id"],
            reason=w["reason"],
            approved_by=w["approved_by"],
            expires_at=w.get("expires_at"),
        )
        for w in (data.get("waivers") or [])
    ]


def parse_pip_audit(raw: dict) -> list[Finding]:
    findings = []
    for dep in raw.get("dependencies", []):
        for vuln in dep.get("vulns", []):
            findings.append(
                Finding(
                    finding_id=vuln["id"],
                    description=f"{dep.get('name')}=={dep.get('version')}: {vuln['id']}",
                    is_critical=True,  # pip-audit has no native severity — any finding blocks
                )
            )
    return findings


def parse_npm_audit(raw: dict) -> list[Finding]:
    findings = []
    for name, advisory in (raw.get("vulnerabilities") or {}).items():
        severity = str(advisory.get("severity", "")).lower()
        via = advisory.get("via", [])
        finding_ids = [
            v.get("url") or v.get("source") or name for v in via if isinstance(v, dict)
        ] or [name]
        for finding_id in finding_ids:
            findings.append(
                Finding(
                    finding_id=str(finding_id),
                    description=f"{name}: {severity} severity",
                    is_critical=(severity == "critical"),
                )
            )
    return findings


def parse_secret_scan(raw: dict) -> list[Finding]:
    # gitleaks-action emits SARIF (runs[].results[]); a bare gitleaks JSON report is a list.
    # The old shape-guess returned [] for a SARIF dict, which would have waved through a real
    # leak — a checker that cannot see findings is worse than no checker.
    if isinstance(raw, dict) and "runs" in raw:
        items = [
            {
                "RuleID": result.get("ruleId"),
                "File": (result.get("locations") or [{}])[0]
                .get("physicalLocation", {})
                .get("artifactLocation", {})
                .get("uri", ""),
            }
            for run in raw.get("runs", [])
            for result in run.get("results", [])
        ]
    else:
        items = raw.get("findings", raw if isinstance(raw, list) else [])

    findings = []
    for item in items:
        finding_id = item.get("RuleID") or item.get("rule_id") or item.get("id") or "unknown-secret"
        location = item.get("File") or item.get("file") or ""
        findings.append(
            Finding(
                finding_id=str(finding_id),
                description=f"secret pattern '{finding_id}' detected in {location}",
                is_critical=True,  # any true-positive secret detection is critical (FR-013a)
            )
        )
    return findings


def parse_container_scan(raw: dict) -> list[Finding]:
    findings = []
    for result in raw.get("Results", []):
        for vuln in result.get("Vulnerabilities", []) or []:
            severity = str(vuln.get("Severity", "")).upper()
            findings.append(
                Finding(
                    finding_id=vuln.get("VulnerabilityID", "unknown-cve"),
                    description=f"{vuln.get('PkgName')}: {severity}",
                    is_critical=(severity == "CRITICAL"),
                )
            )
    return findings


_PARSERS = {
    "dependency-python": parse_pip_audit,
    "dependency-node": parse_npm_audit,
    "secret": parse_secret_scan,
    "container": parse_container_scan,
}


def check(
    scan_type: str, raw: dict, waivers: list[Waiver], today: datetime.date
) -> tuple[list[Finding], list[Finding], list[Waiver]]:
    """Returns (blocking, waived, stale_indefinite_waivers_used)."""
    findings = _PARSERS[scan_type](raw)
    critical = [f for f in findings if f.is_critical]

    active_waiver_ids = {w.finding_id: w for w in waivers if w.is_active(today)}
    blocking = [f for f in critical if f.finding_id not in active_waiver_ids]
    waived = [f for f in critical if f.finding_id in active_waiver_ids]
    indefinite_used = [
        active_waiver_ids[f.finding_id] for f in waived if active_waiver_ids[f.finding_id].needs_re_review_flag()
    ]
    return blocking, waived, indefinite_used


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scan_type", choices=SCAN_TYPES)
    parser.add_argument("findings_json_path")
    parser.add_argument("--waivers", default="security-waivers.yml")
    parser.add_argument("--today", default=None, help="Override today's date (YYYY-MM-DD), for testing.")
    args = parser.parse_args(argv)

    with open(args.findings_json_path) as f:
        raw = json.load(f)

    waivers = load_waivers(args.waivers)
    today = datetime.date.fromisoformat(args.today) if args.today else datetime.datetime.now(tz=datetime.UTC).date()

    blocking, waived, indefinite_used = check(args.scan_type, raw, waivers, today)

    for finding in waived:
        print(f"WAIVED: {finding.description} (finding_id={finding.finding_id})")
    for waiver in indefinite_used:
        print(f"RE-REVIEW NEEDED: waiver for {waiver.finding_id} has no expiry (approved_by={waiver.approved_by})")
    for finding in blocking:
        print(f"BLOCKING: {finding.description} (finding_id={finding.finding_id})", file=sys.stderr)

    if blocking:
        print(f"{len(blocking)} unwaived critical finding(s) — release blocked.", file=sys.stderr)
        return 1

    print(f"No unwaived critical findings for scan type '{args.scan_type}'.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
