import json
from pathlib import Path

import pytest

from ops_dashboard.eval_harness import (
    NonSyntheticFixtureError,
    compare_baseline,
    load_baseline,
    run_reconciliation_stub,
    write_report,
)


def test_stub_matches_committed_baseline(repo_root: Path, tmp_path: Path) -> None:
    fixture = repo_root / "evals" / "fixtures" / "synthetic_reconciliation.jsonl"
    baseline_path = repo_root / "evals" / "baselines" / "reconciliation_stub.json"
    report = run_reconciliation_stub(fixture)
    assert report.synthetic is True
    assert report.true_positive == 1
    assert report.false_positive == 1
    assert report.false_negative == 1
    assert report.true_negative == 1
    compare_baseline(report, load_baseline(baseline_path))

    output = tmp_path / "report.json"
    write_report(report, output)
    written = json.loads(output.read_text(encoding="utf-8"))
    assert written["harness"] == "stub"
    assert written["note"].startswith("Stub scorer")


def test_harness_refuses_unmarked_rows(tmp_path: Path) -> None:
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
