"""Load committed snapshots and the synthetic customer export."""

import csv
import json
from datetime import UTC, datetime
from pathlib import Path

from ops_dashboard.constants import DEFAULT_TARGET_HOURS
from ops_dashboard.domain import (
    Collision,
    ServiceRequest,
    Station,
    WeatherAlert,
    WeatherHour,
    WorkOrder,
)
from ops_dashboard.textutil import (
    NOTE_CLOSED_BEFORE_OPENED,
    NOTE_DUPLICATE_ID,
    NOTE_RENAMED_COLUMN,
    canonicalize_address,
    parse_311_timestamp,
    parse_flexible_time,
)


class SnapshotError(ValueError):
    """A committed snapshot is missing a field the loader requires."""


def load_requests(path: Path) -> list[ServiceRequest]:
    rows = _read_object_list(path)
    requests: list[ServiceRequest] = []
    for row in rows:
        created = parse_311_timestamp(_require_str(row, "created_date"))
        if created is None:
            raise SnapshotError("311 created_date is empty")
        address = _optional_str(row, "incident_address")
        requests.append(
            ServiceRequest(
                request_id=_require_str(row, "unique_key"),
                created_at=created,
                closed_at=parse_311_timestamp(_optional_str(row, "closed_date")),
                complaint_type=_require_str(row, "complaint_type"),
                descriptor=_optional_str(row, "descriptor"),
                address_raw=address,
                address_canonical=canonicalize_address(address),
                borough=_optional_str(row, "borough"),
                community_board=_require_str(row, "community_board"),
                latitude=_optional_float(row, "latitude"),
                longitude=_optional_float(row, "longitude"),
                status=_optional_str(row, "status"),
                source_created=_require_str(row, "created_date"),
            )
        )
    return requests


def load_work_orders(path: Path) -> list[WorkOrder]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        raw_rows = list(reader)
    seen: set[str] = set()
    orders: list[WorkOrder] = []
    for row in raw_rows:
        work_order_id = (row.get("work_order_id") or "").strip()
        notes: list[str] = []
        complaint = (row.get("complaint_type") or "").strip()
        renamed = (row.get("type_of_complaint") or "").strip()
        if not complaint and renamed:
            complaint = renamed
            notes.append(NOTE_RENAMED_COLUMN)
        opened, opened_note = parse_flexible_time(row.get("opened") or "")
        notes.append(opened_note)
        closed: datetime | None = None
        closed_text = (row.get("closed") or "").strip()
        if closed_text:
            closed, closed_note = parse_flexible_time(closed_text)
            notes.append(f"closed_{closed_note}")
        invalid = ""
        if work_order_id in seen:
            invalid = NOTE_DUPLICATE_ID
            notes.append(NOTE_DUPLICATE_ID)
        elif closed is not None and closed < opened:
            invalid = NOTE_CLOSED_BEFORE_OPENED
            notes.append(NOTE_CLOSED_BEFORE_OPENED)
        seen.add(work_order_id)
        address = row.get("address") or ""
        orders.append(
            WorkOrder(
                work_order_id=work_order_id,
                request_ref=(row.get("sr_number") or "").strip(),
                opened_at=opened,
                closed_at=closed,
                complaint_type=complaint,
                address_raw=address,
                address_canonical=canonicalize_address(address),
                crew=(row.get("crew") or "").strip(),
                status=(row.get("status") or "").strip(),
                invalid_reason=invalid,
                notes=tuple(notes),
            )
        )
    return orders


def load_targets(path: Path) -> dict[str, int]:
    targets: dict[str, int] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            targets[row["complaint_type"]] = int(row["target_hours"])
    return targets


def target_hours_for(targets: dict[str, int], complaint_type: str) -> int:
    return targets.get(complaint_type, DEFAULT_TARGET_HOURS)


def load_collisions(path: Path) -> list[Collision]:
    collisions: list[Collision] = []
    for row in _read_object_list(path):
        day = _require_str(row, "crash_date")[:10]
        clock = _require_str(row, "crash_time")
        crash_at = parse_311_timestamp(f"{day}T{clock}:00")
        if crash_at is None:
            continue
        injured_text = _optional_str(row, "number_of_persons_injured")
        injured = int(injured_text) if injured_text else 0
        collisions.append(
            Collision(
                collision_id=_require_str(row, "collision_id"),
                crash_at=crash_at,
                borough=_optional_str(row, "borough"),
                street=_optional_str(row, "on_street_name"),
                injured=injured,
            )
        )
    return collisions


def load_weather(path: Path) -> list[WeatherHour]:
    payload = _read_object(path)
    hourly = payload.get("hourly")
    if not isinstance(hourly, dict):
        raise SnapshotError("open-meteo snapshot has no hourly object")
    times = _number_list(hourly, "time", strings=True)
    precip = _number_list(hourly, "precipitation", strings=False)
    temps = _number_list(hourly, "temperature_2m", strings=False)
    snow = _number_list(hourly, "snowfall", strings=False)
    hours: list[WeatherHour] = []
    for index, stamp in enumerate(times):
        if not isinstance(stamp, str):
            continue
        hours.append(
            WeatherHour(
                at=datetime.fromisoformat(stamp).replace(tzinfo=UTC),
                temperature_c=_as_float(temps[index]) if index < len(temps) else None,
                precipitation_mm=_float_or_zero(precip, index),
                snowfall_cm=_float_or_zero(snow, index),
            )
        )
    return hours


def load_nws(path: Path) -> tuple[list[WeatherAlert], bool]:
    payload = _read_object(path)
    synthetic = payload.get("synthetic") is True
    features = payload.get("features")
    if not isinstance(features, list):
        raise SnapshotError("nws snapshot has no features")
    alerts: list[WeatherAlert] = []
    for feature in features:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties")
        if not isinstance(props, dict):
            continue
        alerts.append(
            WeatherAlert(
                synthetic=synthetic,
                event=_text(props.get("event")),
                headline=_text(props.get("headline")),
                onset=_parse_optional_iso(_text(props.get("onset"))),
                ends=_parse_optional_iso(_text(props.get("ends"))),
                area=_text(props.get("areaDesc")),
            )
        )
    return alerts, synthetic


def load_stations(path: Path) -> list[Station]:
    payload = _read_object(path)
    raw = payload.get("stations")
    if not isinstance(raw, list):
        raise SnapshotError("citibike snapshot has no stations")
    stations: list[Station] = []
    for row in raw:
        if not isinstance(row, dict):
            continue
        stations.append(
            Station(
                station_id=_text(row.get("station_id")),
                name=_text(row.get("name")),
                bikes=_as_int(row.get("num_bikes_available")),
                docks=_as_int(row.get("num_docks_available")),
            )
        )
    return stations


def load_truth(path: Path) -> dict[str, str | None]:
    truth: dict[str, str | None] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        parsed: object = json.loads(line)
        if not isinstance(parsed, dict):
            continue
        if parsed.get("record_type") != "case":
            continue
        case_id = parsed.get("case_id")
        expected = parsed.get("expected_work_order_id")
        if not isinstance(case_id, str):
            continue
        if expected is not None and not isinstance(expected, str):
            continue
        truth[case_id] = expected
    return truth


def load_manifest_fetched_at(path: Path, feed: str) -> datetime | None:
    payload = _read_object(path)
    feeds = payload.get("feeds")
    if not isinstance(feeds, dict):
        return None
    entry = feeds.get(feed)
    if not isinstance(entry, dict):
        return None
    stamp = entry.get("fetched_at")
    if not isinstance(stamp, str):
        return None
    return datetime.fromisoformat(stamp)


def _read_object_list(path: Path) -> list[dict[str, object]]:
    parsed: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, list):
        raise SnapshotError(f"{path.name} must be a JSON list")
    rows: list[dict[str, object]] = []
    for item in parsed:
        if isinstance(item, dict):
            rows.append({str(key): value for key, value in item.items()})
    return rows


def _read_object(path: Path) -> dict[str, object]:
    parsed: object = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(parsed, dict):
        raise SnapshotError(f"{path.name} must be a JSON object")
    return {str(key): value for key, value in parsed.items()}


def _require_str(row: dict[str, object], key: str) -> str:
    value = row.get(key)
    if value is None or not str(value).strip():
        raise SnapshotError(f"missing {key}")
    return str(value).strip()


def _optional_str(row: dict[str, object], key: str) -> str:
    value = row.get(key)
    if value is None:
        return ""
    return str(value).strip()


def _optional_float(row: dict[str, object], key: str) -> float | None:
    value = row.get(key)
    if value is None or value == "":
        return None
    return float(str(value))


def _text(value: object) -> str:
    if value is None:
        return ""
    return str(value)


def _float_or_zero(values: list[object], index: int) -> float:
    if index >= len(values):
        return 0.0
    parsed = _as_float(values[index])
    if parsed is None:
        return 0.0
    return parsed


def _as_float(value: object) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int | float):
        return float(value)
    return None


def _as_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _number_list(hourly: dict[str, object], key: str, *, strings: bool) -> list[object]:
    value = hourly.get(key)
    if not isinstance(value, list):
        raise SnapshotError(f"open-meteo hourly.{key} is missing")
    if strings:
        return value
    return value


def _parse_optional_iso(value: str) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value)
