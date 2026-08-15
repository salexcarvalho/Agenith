"""Grafana provisioning config references all required dashboard files present on disk (feature
021, FR-007)."""
import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
DASHBOARDS_DIR = REPO_ROOT / "infra" / "observability" / "grafana" / "dashboards"
PROVISIONING_DASHBOARDS_CONFIG = (
    REPO_ROOT / "infra" / "observability" / "grafana" / "provisioning" / "dashboards" / "dashboards.yml"
)
PROVISIONING_DATASOURCES_CONFIG = (
    REPO_ROOT / "infra" / "observability" / "grafana" / "provisioning" / "datasources" / "datasources.yml"
)

REQUIRED_DASHBOARDS = {"api", "worker", "infra"}


class TestDashboardProvisioning:
    def test_all_required_dashboard_files_exist_on_disk(self):
        for name in REQUIRED_DASHBOARDS:
            path = DASHBOARDS_DIR / f"{name}.json"
            assert path.is_file(), f"missing dashboard file: {path}"
            body = json.loads(path.read_text())
            assert body["panels"], f"{name}.json has no panels"

    def test_provisioning_config_points_at_the_dashboards_directory(self):
        config = yaml.safe_load(PROVISIONING_DASHBOARDS_CONFIG.read_text())
        provider = config["providers"][0]
        configured_path = Path(provider["options"]["path"])
        # Provisioning path is a container-internal mount target (/var/lib/grafana/dashboards),
        # which the compose file mounts from DASHBOARDS_DIR — verify the mount source exists and
        # is non-empty rather than the container path string itself.
        assert configured_path.name == DASHBOARDS_DIR.name
        assert any(DASHBOARDS_DIR.glob("*.json"))

    def test_datasources_config_defines_prometheus_loki_and_tempo(self):
        config = yaml.safe_load(PROVISIONING_DATASOURCES_CONFIG.read_text())
        names = {ds["type"] for ds in config["datasources"]}
        assert names == {"prometheus", "loki", "tempo"}
