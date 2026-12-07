"""HTTP routes for the replay dashboard."""

from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from ops_dashboard.config import Settings
from ops_dashboard.constants import FIXTURE_PROVIDER, REPLAY_AS_OF
from ops_dashboard.domain import Alert, Dashboard, ServiceRequest
from ops_dashboard.llm import LlmClient
from ops_dashboard.pipeline import FEED_FILES, build_dashboard, default_as_of, safe_build

templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))


def register_routes(app: FastAPI) -> None:
    @app.get("/", response_class=HTMLResponse)
    def overview(
        request: Request,
        as_of: str | None = None,
        break_feed: str | None = None,
    ) -> HTMLResponse:
        dashboard = _dashboard(request, as_of, break_feed)
        return _render(request, "overview", dashboard, _queue_rows(dashboard))

    @app.get("/unmatched", response_class=HTMLResponse)
    def unmatched(
        request: Request,
        as_of: str | None = None,
        break_feed: str | None = None,
    ) -> HTMLResponse:
        dashboard = _dashboard(request, as_of, break_feed)
        rows = [(request_row, reason) for request_row, reason in dashboard.unmatched()]
        return _render(request, "unmatched", dashboard, rows)

    @app.get("/drill", response_class=HTMLResponse)
    def drill(
        request: Request,
        kind: str = "open",
        bucket: str | None = None,
        board: str | None = None,
        alert_id: str | None = None,
        request_id: str | None = None,
        as_of: str | None = None,
        break_feed: str | None = None,
    ) -> HTMLResponse:
        dashboard = _dashboard(request, as_of, break_feed)
        rows = _drill_rows(
            dashboard,
            kind=kind,
            bucket=bucket,
            board=board,
            alert_id=alert_id,
            request_id=request_id,
        )
        return _render(
            request,
            "drill",
            dashboard,
            rows,
            drill_title=_drill_title(kind, bucket, board, alert_id, request_id),
        )

    @app.get("/api/dashboard")
    def api_dashboard(
        request: Request,
        as_of: str | None = None,
        break_feed: str | None = None,
    ) -> dict[str, object]:
        dashboard = _dashboard(request, as_of, break_feed, strict=True)
        return _public_dict(dashboard)


def _dashboard(
    request: Request,
    as_of: str | None,
    break_feed: str | None,
    *,
    strict: bool = False,
) -> Dashboard:
    settings: Settings = request.app.state.settings
    moment = _parse_as_of(as_of)
    if break_feed is not None and break_feed not in FEED_FILES:
        raise HTTPException(status_code=400, detail="Unknown feed.")
    builder = build_dashboard if strict else safe_build
    return builder(
        snapshot_dir=settings.snapshot_dir,
        customer_dir=settings.customer_dir,
        mart_dir=settings.mart_dir,
        as_of=moment,
        break_feed=break_feed,
        llm=_client(settings),
    )


def _client(settings: Settings) -> LlmClient:
    return LlmClient(
        recorded_fixtures=settings.llm_recorded_fixtures
        or settings.llm_provider == FIXTURE_PROVIDER,
        provider=settings.llm_provider,
        fixture_dir=settings.llm_fixture_dir,
        model=settings.llm_model,
        spend_cap_usd=settings.daily_spend_cap_usd,
    )


def _parse_as_of(value: str | None) -> datetime:
    if value is None or not value.strip():
        return default_as_of()
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="as_of must be an ISO timestamp.") from exc


def _render(
    request: Request,
    page: str,
    dashboard: Dashboard,
    rows: list[tuple[ServiceRequest, str]],
    drill_title: str = "",
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "page": page,
            "dashboard": dashboard,
            "rows": rows,
            "drill_title": drill_title,
            "replay_as_of": REPLAY_AS_OF,
            "query": _query(dashboard, request),
        },
    )


def _query(dashboard: Dashboard, request: Request) -> str:
    break_feed = request.query_params.get("break_feed")
    parts = [f"as_of={quote(dashboard.as_of.isoformat())}"]
    if break_feed:
        parts.append(f"break_feed={quote(break_feed)}")
    return "&".join(parts)


def _queue_rows(dashboard: Dashboard) -> list[tuple[ServiceRequest, str]]:
    rows: list[tuple[ServiceRequest, str]] = []
    for request in dashboard.prioritized[:8]:
        match = dashboard.accepted_match(request.request_id)
        label = match.reason if match is not None else "unmatched"
        rows.append((request, label))
    return rows


def _drill_rows(
    dashboard: Dashboard,
    *,
    kind: str,
    bucket: str | None,
    board: str | None,
    alert_id: str | None,
    request_id: str | None = None,
) -> list[tuple[ServiceRequest, str]]:
    selected = {request.request_id: request for request in dashboard.requests}
    ids: tuple[str, ...] = ()
    if kind == "ids" and request_id:
        ids = (request_id,)
    elif kind == "backlog" and bucket:
        for age_bucket in dashboard.backlog:
            if age_bucket.label == bucket:
                ids = age_bucket.request_ids
    elif kind == "hotspot" and board:
        for hotspot in dashboard.hotspots:
            if hotspot.community_board == board:
                ids = hotspot.request_ids
    elif kind == "alert" and alert_id:
        ids = _alert_ids(dashboard.alerts, alert_id)
    elif kind == "open":
        ids = tuple(request.request_id for request in dashboard.open_requests())
    rows: list[tuple[ServiceRequest, str]] = []
    for request_id in ids:
        request = selected.get(request_id)
        if request is None:
            continue
        match = dashboard.accepted_match(request_id)
        rows.append((request, match.work_order_id if match is not None else ""))
    return rows


def _alert_ids(alerts: list[Alert], alert_id: str) -> tuple[str, ...]:
    for alert in alerts:
        if alert.alert_id == alert_id:
            return alert.request_ids
    return ()


def _drill_title(
    kind: str,
    bucket: str | None,
    board: str | None,
    alert_id: str | None,
    request_id: str | None = None,
) -> str:
    if kind == "ids" and request_id:
        return f"Request {request_id}"
    if kind == "backlog" and bucket:
        return f"Open backlog, age {bucket}"
    if kind == "hotspot" and board:
        return f"Open requests in {board}"
    if kind == "alert" and alert_id:
        return f"Rows for {alert_id}"
    return "Open requests"


def _public_dict(dashboard: Dashboard) -> dict[str, object]:
    return {
        "as_of": dashboard.as_of.isoformat(),
        "open_count": len(dashboard.open_requests()),
        "request_count": len(dashboard.requests_in_replay()),
        "accepted_count": dashboard.accepted_count,
        "match_rate": dashboard.match_rate,
        "alert_count": len(dashboard.alerts),
        "unmatched_count": len(dashboard.unmatched()),
        "fixture_status": dashboard.fixture_status,
        "fixture_cost_usd": dashboard.fixture_cost_usd,
        "tomorrow_precip_mm": dashboard.tomorrow_precip_mm,
        "feeds": [
            {
                "feed": feed.feed,
                "row_count": feed.row_count,
                "stale": feed.stale,
                "error": feed.error,
            }
            for feed in dashboard.feeds
        ],
    }
