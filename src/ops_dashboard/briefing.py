"""Grounded shift briefing. The fixture provider may only echo these sentences."""

from datetime import datetime, timedelta

from ops_dashboard.constants import DEFAULT_TARGET_HOURS
from ops_dashboard.domain import Dashboard, Hotspot, Sentence, ServiceRequest, WeatherHour
from ops_dashboard.llm import FixtureNotFoundError, LlmClient, LlmLiveCallsDisabled
from ops_dashboard.textutil import EASTERN


def build_sentences(dashboard: Dashboard) -> list[Sentence]:
    open_rows = dashboard.open_requests()
    breach = [alert for alert in dashboard.alerts if alert.kind == "breach"]
    breach_ids = tuple(request_id for alert in breach for request_id in alert.request_ids)
    unmatched = dashboard.unmatched()
    unmatched_ids = tuple(request.request_id for request, _reason in unmatched[:8])
    hotspot = dashboard.hotspots[0] if dashboard.hotspots else None
    sentences = [
        Sentence(
            text=(
                f"{len(open_rows)} requests are still open. "
                f"{len(breach)} are inside the breach window."
            ),
            request_ids=breach_ids,
        ),
        Sentence(
            text=(
                f"Match rate is {_match_rate(dashboard):.0%} "
                f"({_accepted_count(dashboard)} of {len(dashboard.requests_in_replay())}). "
                f"{len(unmatched)} have no accepted work order."
            ),
            request_ids=unmatched_ids,
        ),
        _hotspot_sentence(hotspot),
        Sentence(
            text=_weather_text(dashboard),
            request_ids=(),
        ),
    ]
    spikes = [alert for alert in dashboard.alerts if alert.kind == "spike"]
    for alert in spikes:
        sentences.append(Sentence(text=alert.detail, request_ids=alert.request_ids))
    return sentences


def confirm_with_fixture(sentences: list[Sentence], client: LlmClient | None) -> tuple[str, float]:
    if client is None:
        return "not_called", 0.0
    prompt = "\n".join(sentence.text for sentence in sentences)
    try:
        completion = client.complete(prompt)
    except (FixtureNotFoundError, LlmLiveCallsDisabled):
        return "unavailable", 0.0
    if completion.text != prompt:
        return "rejected", completion.cost_usd
    return "confirmed", completion.cost_usd


def prioritized(
    requests: list[ServiceRequest], targets: dict[str, int], *, as_of: datetime
) -> list[ServiceRequest]:
    def sort_key(request: ServiceRequest) -> float:
        target = float(targets.get(request.complaint_type, DEFAULT_TARGET_HOURS))
        age = (as_of - request.created_at).total_seconds() / 3600
        return target - age

    return sorted(requests, key=sort_key)


def forecast_tomorrow(
    hours: list[WeatherHour], as_of: datetime
) -> tuple[float, float, float | None]:
    tomorrow = as_of.astimezone(EASTERN).date() + timedelta(days=1)
    precip = 0.0
    snow = 0.0
    temps: list[float] = []
    for hour in hours:
        if hour.at.astimezone(EASTERN).date() != tomorrow:
            continue
        precip += hour.precipitation_mm
        snow += hour.snowfall_cm
        if hour.temperature_c is not None:
            temps.append(hour.temperature_c)
    low = min(temps) if temps else None
    return precip, snow, low


def _match_rate(dashboard: Dashboard) -> float:
    total = len(dashboard.requests_in_replay())
    if total == 0:
        return 0.0
    return _accepted_count(dashboard) / total


def _accepted_count(dashboard: Dashboard) -> int:
    return sum(
        1
        for request in dashboard.requests_in_replay()
        if dashboard.accepted_match(request.request_id)
    )


def _hotspot_sentence(hotspot: Hotspot | None) -> Sentence:
    if hotspot is None:
        return Sentence(text="No open requests, so there is no hotspot.", request_ids=())
    return Sentence(
        text=f"The open hotspot is {hotspot.community_board} with {hotspot.count} requests.",
        request_ids=hotspot.request_ids,
    )


def _weather_text(dashboard: Dashboard) -> str:
    precip, snow, low = forecast_tomorrow(dashboard.weather_hours, dashboard.as_of)
    advisory = ""
    if dashboard.nws_alerts:
        advisory = f" {dashboard.nws_alerts[0].headline}"
    if precip >= 1 or snow >= 0.1:
        outlook = "Tomorrow's precipitation is enough to slow street work."
    elif low is not None and low < 0:
        outlook = (
            f"Tomorrow is below freezing, with a low of {low:.0f} C, and little new precipitation."
        )
    else:
        outlook = "Street work should not be weather-limited."
    return (
        f"Tomorrow's forecast at the sample point is {precip:.1f} mm of precipitation "
        f"and {snow:.1f} cm of snow. {outlook}{advisory}"
    )
