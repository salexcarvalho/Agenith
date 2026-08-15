"""Code-structure test: no FCM/APNs-specific symbol appears outside apprise_push_adapter.py
(feature 020, FR-004, FR-005, SC-001)."""
import re
from pathlib import Path

NOTIFICATIONS_ROOT = Path(__file__).resolve().parents[2] / "src" / "agenith" / "notifications"
ADAPTER_FILE = NOTIFICATIONS_ROOT / "apprise_push_adapter.py"

_VENDOR_PATTERN = re.compile(r"\bfcm\b|\bapns\b|firebase", re.IGNORECASE)


class TestAdapterIsolation:
    def test_no_vendor_specific_symbol_outside_the_adapter(self):
        offenders = []
        for path in NOTIFICATIONS_ROOT.rglob("*.py"):
            if path == ADAPTER_FILE or "__pycache__" in path.parts:
                continue
            content = path.read_text()
            if _VENDOR_PATTERN.search(content):
                offenders.append(str(path))
        assert offenders == []

    def test_adapter_file_itself_does_reference_fcm(self):
        # Sanity check the pattern isn't vacuous — the adapter genuinely does mention FCM.
        assert _VENDOR_PATTERN.search(ADAPTER_FILE.read_text())
