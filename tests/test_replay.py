from pathlib import Path

from fastapi.testclient import TestClient

from ops_dashboard.app import create_app
from ops_dashboard.config import Settings
from ops_dashboard.customer_data import write_customer_files
from ops_dashboard.load import load_requests


def test_dashboard_pages_and_stale_feed() -> None:
    app = create_app(Settings(_env_file=None))
    with TestClient(app) as client:
        overview = client.get("/")
        unmatched = client.get("/unmatched")
        drill = client.get("/drill", params={"kind": "open"})
        stale = client.get("/", params={"break_feed": "citibike"})
        api = client.get("/api/dashboard")

    assert overview.status_code == 200
    page = overview.text
    assert "Northgate District Public Works" in page
    assert "Match rate" in page
    assert "Unmatched" in page
    assert "Shift briefing" in page
    assert "confirmed" in page
    assert "type_of_complaint" in page or "renamed" in page
    assert unmatched.status_code == 200
    assert "type_conflict" in unmatched.text
    assert drill.status_code == 200
    assert "600" in drill.text
    assert "stale" in stale.text
    assert api.status_code == 200
    body = api.json()
    assert body["fixture_status"] == "confirmed"
    assert body["fixture_cost_usd"] == 0
    assert body["match_rate"] > 0


def test_customer_export_is_reproducible(repo_root: Path, tmp_path: Path) -> None:
    requests = load_requests(repo_root / "data" / "snapshots" / "311.json")
    write_customer_files(requests, tmp_path)
    committed = (repo_root / "data" / "customer" / "work_orders.csv").read_text(encoding="utf-8")
    assert (tmp_path / "work_orders.csv").read_text(encoding="utf-8") == committed


def test_drill_through_a_hotspot() -> None:
    app = create_app(Settings(_env_file=None))
    with TestClient(app) as client:
        response = client.get("/drill", params={"kind": "hotspot", "board": "02 MANHATTAN"})
    assert response.status_code == 200
    assert "02 MANHATTAN" in response.text
    assert "600" in response.text
