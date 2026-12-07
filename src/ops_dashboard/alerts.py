"""Breach, complaint-spike, and stale-feed alerts for one replay instant."""

from datetime import datetime, timedelta

from ops_dashboard.constants import (
    BREACH_LEAD_HOURS,
    BREACH_MIN_AGE_FRACTION,
    BROKEN_FEED_AGE_HOURS,
    DEFAULT_TARGET_HOURS,
    SPIKE_MIN_COUNT,
    SPIKE_RATIO,
    SPIKE_WINDOW_HOURS,
    STALE_AFTER_HOURS,
)
from ops_dashboard.domain import Alert, FeedHealth, ServiceRequest
from ops_dashboard.textutil import hours_between


def breach_due(*, age_hours: float, target_hours: float) -> bool:
    remaining = target_hours - age_hours
    return remaining <= BREACH_LEAD_HOURS and age_hours >= target_hours * BREACH_MIN_AGE_FRACTION


def lead_hours(*, age_hours: float, target_hours: float) -> float:
    return max(target_hours - age_hours, 0.0)


def breach_alerts(
    requests: list[ServiceRequest],
    targets: dict[str, int],
    *,
    as_of: datetime,
) -> list[Alert]:
    alerts: list[Alert] = []
    for request in requests:
        if request.created_at > as_of:
            continue
        if request.closed_at is not None and request.closed_at <= as_of:
            continue
        target = float(targets.get(request.complaint_type, DEFAULT_TARGET_HOURS))
        age = hours_between(request.created_at, as_of)
        if not breach_due(age_hours=age, target_hours=target):
            continue
        remaining = lead_hours(age_hours=age, target_hours=target)
        alerts.append(
            Alert(
                alert_id=f"breach-{request.request_id}",
                kind="breach",
                title=f"{request.complaint_type} nearing its target",
                detail=(
                    f"{request.request_id} has {remaining:.1f}h left of a {target:.0f}h target."
                ),
                request_ids=(request.request_id,),
                lead_hours=remaining,
            )
        )
    return alerts


def spike_alerts(requests: list[ServiceRequest], *, as_of: datetime) -> list[Alert]:
    current_start = as_of - timedelta(hours=SPIKE_WINDOW_HOURS)
    previous_start = current_start - timedelta(hours=SPIKE_WINDOW_HOURS)
    current = _counts(requests, current_start, as_of)
    previous = _counts(requests, previous_start, current_start)
    alerts: list[Alert] = []
    for complaint_type, count in sorted(current.items()):
        prior = previous.get(complaint_type, 0)
        if count < SPIKE_MIN_COUNT:
            continue
        if prior != 0 and count < SPIKE_RATIO * prior:
            continue
        request_ids = tuple(
            request.request_id
            for request in requests
            if request.complaint_type == complaint_type
            and current_start <= request.created_at < as_of
        )
        alerts.append(
            Alert(
                alert_id=f"spike-{complaint_type.lower().replace(' ', '-')}",
                kind="spike",
                title=f"{complaint_type} spike",
                detail=(
                    f"{count} new {complaint_type} requests in {SPIKE_WINDOW_HOURS}h, "
                    f"after {prior} in the previous {SPIKE_WINDOW_HOURS}h."
                ),
                request_ids=request_ids,
                lead_hours=None,
            )
        )
    return alerts


def stale_alerts(feeds: list[FeedHealth]) -> list[Alert]:
    alerts: list[Alert] = []
    for feed in feeds:
        if not feed.stale:
            continue
        age = "unknown" if feed.age_hours is None else f"{feed.age_hours:.1f}h"
        alerts.append(
            Alert(
                alert_id=f"stale-{feed.feed}",
                kind="stale",
                title=f"{feed.feed} is stale",
                detail=f"Last good load is {age} old. The threshold is {STALE_AFTER_HOURS:.0f}h.",
                request_ids=(),
                lead_hours=None,
            )
        )
    return alerts


def feed_is_stale(age_hours: float | None) -> bool:
    if age_hours is None:
        return True
    return age_hours > STALE_AFTER_HOURS


def broken_feed_age() -> float:
    return BROKEN_FEED_AGE_HOURS


def _counts(requests: list[ServiceRequest], start: datetime, end: datetime) -> dict[str, int]:
    counts: dict[str, int] = {}
    for request in requests:
        if start <= request.created_at < end:
            counts[request.complaint_type] = counts.get(request.complaint_type, 0) + 1
    return counts
