"""File-based eval stub for reconciliation backtests.

The runner scores a synthetic JSONL fixture and can fail when that score drifts
from a committed baseline. It does not load 311 data or run a matcher.
"""

import argparse
import json
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import assert_never

from ops_dashboard.constants import BASELINE_KEYS, HARNESS_NAME, HARNESS_NOTE


class FixtureFormatError(ValueError):
    """The fixture or baseline is missing a required field."""


class NonSyntheticFixtureError(ValueError):
    """Every harness record must be explicitly marked synthetic."""


class RegressionError(RuntimeError):
    """The stub score does not match the committed baseline."""


class FixtureRecordType(StrEnum):
    META = "meta"
    CASE = "case"


@dataclass(frozen=True)
class MatchCase:
    case_id: str
    expected_match: bool
    predicted_match: bool


@dataclass(frozen=True)
class EvalReport:
    synthetic: bool
    harness: str
    case_count: int
    true_positive: int
    false_positive: int
    false_negative: int
    true_negative: int
    precision: float | None
    recall: float | None
    note: str

    def to_mapping(self) -> dict[str, object]:
        return {
            "synthetic": self.synthetic,
            "harness": self.harness,
            "case_count": self.case_count,
            "true_positive": self.true_positive,
            "false_positive": self.false_positive,
            "false_negative": self.false_negative,
            "true_negative": self.true_negative,
            "precision": self.precision,
            "recall": self.recall,
            "note": self.note,
        }


def run_reconciliation_stub(fixture_path: Path) -> EvalReport:
    cases = load_cases(fixture_path)
    true_positive = 0
    false_positive = 0
    false_negative = 0
    true_negative = 0
    for case in cases:
        if case.expected_match and case.predicted_match:
            true_positive += 1
        elif case.predicted_match:
            false_positive += 1
        elif case.expected_match:
            false_negative += 1
        else:
            true_negative += 1
    return EvalReport(
        synthetic=True,
        harness=HARNESS_NAME,
        case_count=len(cases),
        true_positive=true_positive,
        false_positive=false_positive,
        false_negative=false_negative,
        true_negative=true_negative,
        precision=_ratio(true_positive, true_positive + false_positive),
        recall=_ratio(true_positive, true_positive + false_negative),
        note=HARNESS_NOTE,
    )


def load_cases(path: Path) -> list[MatchCase]:
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise FixtureFormatError("fixture is empty")
    cases: list[MatchCase] = []
    seen_ids: set[str] = set()
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        record = _load_object(line, f"line {line_number}")
        if record.get("synthetic") is not True:
            raise NonSyntheticFixtureError(f"line {line_number} must set synthetic to true")
        kind = _record_type(record, line_number)
        match kind:
            case FixtureRecordType.META:
                continue
            case FixtureRecordType.CASE:
                case_row = _parse_case(record, line_number)
                if case_row.case_id in seen_ids:
                    raise FixtureFormatError(f"duplicate case_id {case_row.case_id}")
                seen_ids.add(case_row.case_id)
                cases.append(case_row)
            case unreachable:
                assert_never(unreachable)
    if not cases:
        raise FixtureFormatError("fixture has no cases")
    return cases


def write_report(report: EvalReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report.to_mapping(), indent=2) + "\n", encoding="utf-8")


def load_baseline(path: Path) -> dict[str, object]:
    parsed: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise FixtureFormatError("baseline must be a JSON object")
    baseline = _string_key_dict(parsed, path.name)
    if baseline.get("synthetic") is not True:
        raise NonSyntheticFixtureError("baseline must set synthetic to true")
    if baseline.get("harness") != HARNESS_NAME:
        raise FixtureFormatError("baseline harness does not match the stub runner")
    return baseline


def compare_baseline(report: EvalReport, baseline: dict[str, object]) -> None:
    actual = report.to_mapping()
    mismatches: list[str] = []
    for key in BASELINE_KEYS:
        if key not in baseline:
            raise FixtureFormatError(f"baseline missing {key}")
        if actual[key] != baseline[key]:
            mismatches.append(f"{key}: report={actual[key]!r} baseline={baseline[key]!r}")
    if mismatches:
        raise RegressionError("; ".join(mismatches))


def main(argv: list[str] | None = None) -> int:
    # evaluate.py imports score_id_links from this module, so this import stays
    # inside main() to break the cycle.
    from ops_dashboard.constants import CUSTOMER_DIR, MART_DIR, SNAPSHOT_DIR
    from ops_dashboard.evaluate import run_replay_eval

    parser = argparse.ArgumentParser(
        description="Score reconciliation on the committed replay snapshot."
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, default=None)
    parser.add_argument("--snapshot-dir", type=Path, default=Path(SNAPSHOT_DIR))
    parser.add_argument("--customer-dir", type=Path, default=Path(CUSTOMER_DIR))
    parser.add_argument("--mart-dir", type=Path, default=Path(MART_DIR))
    args = parser.parse_args(argv)
    report = run_replay_eval(
        snapshot_dir=args.snapshot_dir,
        customer_dir=args.customer_dir,
        mart_dir=args.mart_dir,
    )
    write_report(report, args.output)
    if args.baseline is not None:
        try:
            compare_baseline(report, load_baseline(args.baseline))
        except RegressionError as exc:
            print(str(exc))
            return 1
    return 0


def score_id_links(expected: dict[str, str | None], predicted: dict[str, str | None]) -> EvalReport:
    """Score accepted work-order ids against the generator's known links."""
    true_positive = 0
    false_positive = 0
    false_negative = 0
    true_negative = 0
    for case_id in sorted(set(expected) | set(predicted)):
        expected_id = expected.get(case_id)
        predicted_id = predicted.get(case_id)
        if expected_id and predicted_id == expected_id:
            true_positive += 1
        elif predicted_id and predicted_id != expected_id:
            false_positive += 1
        elif expected_id and predicted_id != expected_id:
            false_negative += 1
        else:
            true_negative += 1
    return EvalReport(
        synthetic=True,
        harness=HARNESS_NAME,
        case_count=true_positive + false_positive + false_negative + true_negative,
        true_positive=true_positive,
        false_positive=false_positive,
        false_negative=false_negative,
        true_negative=true_negative,
        precision=_ratio(true_positive, true_positive + false_positive),
        recall=_ratio(true_positive, true_positive + false_negative),
        note=HARNESS_NOTE,
    )


def _ratio(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def _record_type(record: dict[str, object], line_number: int) -> FixtureRecordType:
    value = record.get("record_type")
    if not isinstance(value, str):
        raise FixtureFormatError(f"line {line_number} record_type must be a string")
    try:
        return FixtureRecordType(value)
    except ValueError as exc:
        raise FixtureFormatError(f"line {line_number} has unknown record_type {value!r}") from exc


def _parse_case(record: dict[str, object], line_number: int) -> MatchCase:
    label = f"line {line_number}"
    return MatchCase(
        case_id=_require_str(record, "case_id", label),
        expected_match=_require_bool(record, "expected_match", label),
        predicted_match=_require_bool(record, "predicted_match", label),
    )


def _load_object(line: str, label: str) -> dict[str, object]:
    parsed: object = json.loads(line)
    if not isinstance(parsed, dict):
        raise FixtureFormatError(f"{label} must be a JSON object")
    return _string_key_dict(parsed, label)


def _string_key_dict(parsed: dict[object, object], label: str) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in parsed.items():
        if not isinstance(key, str):
            raise FixtureFormatError(f"{label} keys must be strings")
        result[key] = value
    return result


def _require_str(payload: dict[str, object], key: str, label: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise FixtureFormatError(f"{label} field {key} must be a non-empty string")
    return value


def _require_bool(payload: dict[str, object], key: str, label: str) -> bool:
    value = payload.get(key)
    if not isinstance(value, bool):
        raise FixtureFormatError(f"{label} field {key} must be a boolean")
    return value
