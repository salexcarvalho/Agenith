#!/usr/bin/env bash
# Feature 022 scenario 3, the part that does not need a tag push: scan the production images the
# way `security-scan.yml`'s container-scan job would, and run the repo's own gate on the result.
#
#   scripts/validate/drill_scan_images.sh
#
# That job only runs on a release (`if: inputs.image_ref_api != ''`), so until someone cuts one,
# nobody ever sees these findings. Running it on 2026-08-23 for the first time found 3 CRITICAL
# in the API image and 2 in the web image — the gate would have blocked the project's first
# release. This makes the check one command instead of a release-day surprise.
set -euo pipefail

cd "$(dirname "$0")/../.."

TRIVY_IMAGE="aquasec/trivy:latest"
OUT_DIR="${TMPDIR:-/tmp}/agenith-scan"
mkdir -p "${OUT_DIR}" "${HOME}/.cache/trivy"

failures=0

for target in api web; do
  echo "### building ${target} production image"
  docker build -q --pull -t "agenith-scan-${target}:local" -f "apps/${target}/Dockerfile" "apps/${target}" >/dev/null

  echo "### scanning ${target}"
  docker run --rm \
    -v /var/run/docker.sock:/var/run/docker.sock \
    -v "${HOME}/.cache/trivy:/root/.cache/" \
    "${TRIVY_IMAGE}" image --quiet --scanners vuln --severity CRITICAL,HIGH \
    --format json "agenith-scan-${target}:local" > "${OUT_DIR}/trivy-${target}.json"

  python3 - "${OUT_DIR}/trivy-${target}.json" "${target}" <<'PY'
import json, sys
from collections import Counter

path, target = sys.argv[1], sys.argv[2]
data = json.load(open(path))
counts, no_fix, fixable = Counter(), set(), set()
for result in data.get("Results") or []:
    for vuln in result.get("Vulnerabilities") or []:
        counts[vuln["Severity"]] += 1
        entry = (vuln["Severity"], vuln["VulnerabilityID"], vuln.get("PkgName"))
        (fixable if vuln.get("FixedVersion") else no_fix).add(entry)

print(f"  {target}: {dict(counts) or 'clean'}")
if fixable:
    print("  fixable — these should not be left in a shipped image:")
    for severity, cve, pkg in sorted(fixable):
        print(f"    {severity:8} {cve:20} {pkg}")
if no_fix:
    print(f"  no upstream fix available: {len(no_fix)} finding(s)")
PY

  if ! python3 scripts/ci/check_scan_findings.py container "${OUT_DIR}/trivy-${target}.json" \
       --waivers security-waivers.yml; then
    failures=$((failures + 1))
  fi
  echo
done

if [ "${failures}" -eq 0 ]; then
  printf '\033[32mOK\033[0m      image scan: no unwaived critical finding in either image\n'
else
  printf '\033[31mFAIL\033[0m    image scan: %s image(s) would block a release\n' "${failures}"
fi
exit "${failures}"
