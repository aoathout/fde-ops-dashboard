"""Build one replay of the Northgate morning dashboard from committed snapshots."""

from datetime import datetime
from pathlib import Path

from ops_dashboard.alerts import breach_alerts, feed_is_stale, spike_alerts, stale_alerts
from ops_dashboard.briefing import (
    build_sentences,
    confirm_with_fixture,
    forecast_tomorrow,
    prioritized,
)
from ops_dashboard.constants import (
    BROKEN_FEED_AGE_HOURS,
    REPLAY_AS_OF,
)
from ops_dashboard.domain import (
    Collision,
    Dashboard,
    FeedHealth,
    ServiceRequest,
    WeatherAlert,
    WorkOrder,
)
from ops_dashboard.llm import LlmClient
from ops_dashboard.load import (
    SnapshotError,
    load_collisions,
    load_manifest_fetched_at,
    load_nws,
    load_requests,
    load_stations,
    load_targets,
    load_weather,
    load_work_orders,
)
from ops_dashboard.mart import summarize
from ops_dashboard.reconcile import reconcile
from ops_dashboard.textutil import (
    EASTERN,
    NOTE_CLOSED_BEFORE_OPENED,
    NOTE_DUPLICATE_ID,
    NOTE_LABELED_UTC,
    NOTE_RENAMED_COLUMN,
    NOTE_US_FORMAT,
    hours_between,
)

FEED_FILES = {
    "311": "311.json",
    "collisions": "collisions.json",
    "open-meteo": "open_meteo.json",
    "nws-alerts": "nws_alerts.json",
    "citibike": "citibike.json",
}
DEFECT_LABELS = {
    NOTE_US_FORMAT: "Opened times mix US dates, offsets, and naive Eastern clocks.",
    NOTE_LABELED_UTC: "One opened time is labeled UTC but carries an Eastern clock time.",
    NOTE_RENAMED_COLUMN: (
        "The complaint column is renamed to type_of_complaint partway through the file."
    ),
    NOTE_DUPLICATE_ID: "A work-order id is duplicated. The first row is kept.",
    NOTE_CLOSED_BEFORE_OPENED: "A work order is closed before it was opened.",
}


def default_as_of() -> datetime:
    return datetime.fromisoformat(REPLAY_AS_OF)


def build_dashboard(
    *,
    snapshot_dir: Path,
    customer_dir: Path,
    mart_dir: Path,
    as_of: datetime | None = None,
    break_feed: str | None = None,
    llm: LlmClient | None = None,
) -> Dashboard:
    moment = as_of or default_as_of()
    requests = load_requests(snapshot_dir / "311.json")
    work_orders = load_work_orders(customer_dir / "work_orders.csv")
    targets = load_targets(customer_dir / "service_targets.csv")
    visible_requests = [request for request in requests if request.created_at <= moment]
    visible_orders = [
        order for order in work_orders if order.opened_at is not None and order.opened_at <= moment
    ]
    candidates = reconcile(visible_requests, visible_orders)
    backlog, hotspots = summarize(visible_requests, as_of=moment, mart_dir=mart_dir)
    collisions = _collisions_on_day(load_collisions(snapshot_dir / "collisions.json"), moment)
    weather = load_weather(snapshot_dir / "open_meteo.json")
    nws_alerts = _active_alerts(load_nws(snapshot_dir / "nws_alerts.json")[0], moment)
    stations = load_stations(snapshot_dir / "citibike.json")
    feeds = _feeds(
        snapshot_dir,
        moment,
        break_feed,
        counts={
            "311": len(requests),
            "collisions": len(load_collisions(snapshot_dir / "collisions.json")),
            "open-meteo": len(weather),
            "nws-alerts": len(nws_alerts),
            "citibike": len(stations),
        },
    )
    alerts = (
        breach_alerts(visible_requests, targets, as_of=moment)
        + spike_alerts(visible_requests, as_of=moment)
        + stale_alerts(feeds)
    )
    dashboard = Dashboard(
        as_of=moment,
        requests=visible_requests,
        work_orders=visible_orders,
        candidates=candidates,
        alerts=alerts,
        feeds=feeds,
        backlog=backlog,
        hotspots=hotspots,
        collisions_on_day=collisions,
        weather_hours=weather,
        nws_alerts=nws_alerts,
        stations=stations,
        briefing=[],
        fixture_status="not_called",
        fixture_cost_usd=0.0,
        defects=_defects(work_orders),
        tomorrow_precip_mm=0.0,
        tomorrow_snow_cm=0.0,
        tomorrow_low_c=None,
        prioritized=prioritized(
            [request for request in visible_requests if _is_open(request, moment)],
            targets,
            as_of=moment,
        ),
    )
    precip, snow, low = forecast_tomorrow(weather, moment)
    dashboard.tomorrow_precip_mm = precip
    dashboard.tomorrow_snow_cm = snow
    dashboard.tomorrow_low_c = low
    dashboard.briefing = build_sentences(dashboard)
    status, cost = confirm_with_fixture(dashboard.briefing, llm)
    dashboard.fixture_status = status
    dashboard.fixture_cost_usd = cost
    return dashboard


def safe_build(
    *,
    snapshot_dir: Path,
    customer_dir: Path,
    mart_dir: Path,
    as_of: datetime | None = None,
    break_feed: str | None = None,
    llm: LlmClient | None = None,
) -> Dashboard:
    try:
        return build_dashboard(
            snapshot_dir=snapshot_dir,
            customer_dir=customer_dir,
            mart_dir=mart_dir,
            as_of=as_of,
            break_feed=break_feed,
            llm=llm,
        )
    except (SnapshotError, OSError, ValueError) as exc:
        moment = as_of or default_as_of()
        return Dashboard(
            as_of=moment,
            requests=[],
            work_orders=[],
            candidates={},
            alerts=[],
            feeds=[
                FeedHealth(
                    feed="snapshot",
                    row_count=0,
                    fetched_at=None,
                    age_hours=None,
                    stale=True,
                    note="The replay could not be built.",
                    error=str(exc),
                )
            ],
            backlog=[],
            hotspots=[],
            collisions_on_day=[],
            weather_hours=[],
            nws_alerts=[],
            stations=[],
            briefing=[],
            fixture_status="unavailable",
            fixture_cost_usd=0.0,
            defects=[],
            tomorrow_precip_mm=0.0,
            tomorrow_snow_cm=0.0,
            tomorrow_low_c=None,
        )


def _feeds(
    snapshot_dir: Path,
    as_of: datetime,
    break_feed: str | None,
    counts: dict[str, int],
) -> list[FeedHealth]:
    manifest = snapshot_dir / "manifest.json"
    feeds: list[FeedHealth] = []
    for feed, _filename in FEED_FILES.items():
        fetched_at = load_manifest_fetched_at(manifest, feed)
        if break_feed == feed:
            age: float | None = BROKEN_FEED_AGE_HOURS
            note = "Broken on purpose for the freshness demo."
        elif fetched_at is None:
            age = None
            note = "No fetched_at in the manifest."
        else:
            age = hours_between(fetched_at, as_of)
            note = "Last good load relative to the replay clock."
        feeds.append(
            FeedHealth(
                feed=feed,
                row_count=counts.get(feed, 0),
                fetched_at=fetched_at,
                age_hours=age,
                stale=feed_is_stale(age),
                note=note,
                error="",
            )
        )
    return feeds


def _collisions_on_day(collisions: list[Collision], as_of: datetime) -> list[Collision]:
    day = as_of.astimezone(EASTERN).date()
    return [
        collision
        for collision in collisions
        if collision.crash_at.astimezone(EASTERN).date() == day
    ]


def _active_alerts(alerts: list[WeatherAlert], as_of: datetime) -> list[WeatherAlert]:
    active: list[WeatherAlert] = []
    for alert in alerts:
        if alert.onset is not None and alert.onset > as_of:
            continue
        if alert.ends is not None and alert.ends <= as_of:
            continue
        active.append(alert)
    return active


def _defects(work_orders: list[WorkOrder]) -> list[str]:
    found: list[str] = []
    notes: set[str] = set()
    for order in work_orders:
        notes.update(order.notes)
        if order.invalid_reason:
            notes.add(order.invalid_reason)
    for key, label in DEFECT_LABELS.items():
        if key in notes and label not in found:
            found.append(label)
    return found


def _is_open(request: ServiceRequest, as_of: datetime) -> bool:
    return request.closed_at is None or request.closed_at > as_of
