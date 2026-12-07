"""Records that move through normalize, reconcile, and the dashboard."""

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class ServiceRequest:
    request_id: str
    created_at: datetime
    closed_at: datetime | None
    complaint_type: str
    descriptor: str
    address_raw: str
    address_canonical: str
    borough: str
    community_board: str
    latitude: float | None
    longitude: float | None
    status: str
    source_created: str


@dataclass(frozen=True)
class WorkOrder:
    work_order_id: str
    request_ref: str
    opened_at: datetime | None
    closed_at: datetime | None
    complaint_type: str
    address_raw: str
    address_canonical: str
    crew: str
    status: str
    invalid_reason: str
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Candidate:
    request_id: str
    work_order_id: str
    score: float
    reason: str
    accepted: bool


@dataclass(frozen=True)
class FeedHealth:
    feed: str
    row_count: int
    fetched_at: datetime | None
    age_hours: float | None
    stale: bool
    note: str
    error: str


@dataclass(frozen=True)
class AgeBucket:
    label: str
    count: int
    request_ids: tuple[str, ...]


@dataclass(frozen=True)
class Hotspot:
    community_board: str
    count: int
    request_ids: tuple[str, ...]


@dataclass(frozen=True)
class Alert:
    alert_id: str
    kind: str
    title: str
    detail: str
    request_ids: tuple[str, ...]
    lead_hours: float | None


@dataclass(frozen=True)
class Collision:
    collision_id: str
    crash_at: datetime
    borough: str
    street: str
    injured: int


@dataclass(frozen=True)
class WeatherHour:
    at: datetime
    temperature_c: float | None
    precipitation_mm: float
    snowfall_cm: float


@dataclass(frozen=True)
class WeatherAlert:
    synthetic: bool
    event: str
    headline: str
    onset: datetime | None
    ends: datetime | None
    area: str


@dataclass(frozen=True)
class Station:
    station_id: str
    name: str
    bikes: int | None
    docks: int | None


@dataclass(frozen=True)
class Sentence:
    text: str
    request_ids: tuple[str, ...]


@dataclass
class Dashboard:
    as_of: datetime
    requests: list[ServiceRequest]
    work_orders: list[WorkOrder]
    candidates: dict[str, Candidate]
    alerts: list[Alert]
    feeds: list[FeedHealth]
    backlog: list[AgeBucket]
    hotspots: list[Hotspot]
    collisions_on_day: list[Collision]
    weather_hours: list[WeatherHour]
    nws_alerts: list[WeatherAlert]
    stations: list[Station]
    briefing: list[Sentence]
    fixture_status: str
    fixture_cost_usd: float
    defects: list[str]
    tomorrow_precip_mm: float
    tomorrow_snow_cm: float
    tomorrow_low_c: float | None
    prioritized: list[ServiceRequest] = field(default_factory=list)

    def accepted_match(self, request_id: str) -> Candidate | None:
        candidate = self.candidates.get(request_id)
        if candidate is not None and candidate.accepted:
            return candidate
        return None

    def unmatched(self) -> list[tuple[ServiceRequest, str]]:
        rows: list[tuple[ServiceRequest, str]] = []
        for request in self.requests_in_replay():
            candidate = self.candidates.get(request.request_id)
            if candidate is not None and candidate.accepted:
                continue
            reason = candidate.reason if candidate is not None else "no_candidate"
            rows.append((request, reason))
        return rows

    def requests_in_replay(self) -> list[ServiceRequest]:
        return [request for request in self.requests if request.created_at <= self.as_of]

    def open_requests(self) -> list[ServiceRequest]:
        open_rows: list[ServiceRequest] = []
        for request in self.requests_in_replay():
            if request.closed_at is None or request.closed_at > self.as_of:
                open_rows.append(request)
        return open_rows

    @property
    def accepted_count(self) -> int:
        return sum(
            1
            for request in self.requests_in_replay()
            if self.accepted_match(request.request_id) is not None
        )

    @property
    def match_rate(self) -> float:
        total = len(self.requests_in_replay())
        if total == 0:
            return 0.0
        return self.accepted_count / total
