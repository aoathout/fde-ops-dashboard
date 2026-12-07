import json
from pathlib import Path

import pytest

from ops_dashboard.eval_harness import (
    compare_baseline,
    load_baseline,
    score_id_links,
    write_report,
)
from ops_dashboard.evaluate import run_replay_eval


def test_score_id_links_counts_each_cell() -> None:
    report = score_id_links(
        {"a": "WO-a", "b": "WO-b", "c": None, "d": "WO-d"},
        {"a": "WO-a", "b": None, "c": "WO-c", "d": None},
    )
    assert report.true_positive == 1
    assert report.false_negative == 2
    assert report.false_positive == 1
    assert report.true_negative == 0


def test_replay_eval_matches_committed_baseline(repo_root: Path, tmp_path: Path) -> None:
    report = run_replay_eval(
        snapshot_dir=repo_root / "data" / "snapshots",
        customer_dir=repo_root / "data" / "customer",
        mart_dir=tmp_path / "mart",
    )
    baseline_path = repo_root / "evals" / "baselines" / "reconciliation.json"
    compare_baseline(report, load_baseline(baseline_path))
    assert report.precision == 1.0
    assert report.false_positive == 0
    assert report.recall == 0.8462

    output = tmp_path / "report.json"
    write_report(report, output)
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["harness"] == "reconciliation"
    assert "Type conflicts" in written["note"]


def test_harness_still_rejects_a_non_synthetic_boolean_fixture(tmp_path: Path) -> None:
    from ops_dashboard.eval_harness import NonSyntheticFixtureError, run_reconciliation_stub

    fixture = tmp_path / "not-synthetic.jsonl"
    fixture.write_text(
        json.dumps(
            {
                "record_type": "case",
                "synthetic": False,
                "case_id": "real-looking",
                "expected_match": True,
                "predicted_match": True,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    with pytest.raises(NonSyntheticFixtureError):
        run_reconciliation_stub(fixture)
