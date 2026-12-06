from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from ops_dashboard.constants import (
    CITIBIKE_GBFS_URL,
    DEFAULT_FETCH_LIMIT,
    MAX_FETCH_LIMIT,
    MIN_FETCH_LIMIT,
    NWS_ALERTS_URL,
    SAMPLE_LATITUDE,
    SOCRATA_311_RESOURCE_ID,
    SOCRATA_APP_TOKEN_HEADER,
    SOCRATA_COLLISIONS_RESOURCE_ID,
)
from ops_dashboard.feeds import Feed, feed_url
from ops_dashboard.fetch import FeedFetchError, fetch_feed


def test_feed_urls() -> None:
    complaints = feed_url(Feed.NYC_311, limit=DEFAULT_FETCH_LIMIT)
    collisions = feed_url(Feed.COLLISIONS, limit=DEFAULT_FETCH_LIMIT)
    assert SOCRATA_311_RESOURCE_ID in complaints
    assert f"limit={DEFAULT_FETCH_LIMIT}" in complaints
    assert SOCRATA_COLLISIONS_RESOURCE_ID in collisions
    assert feed_url(Feed.NWS_ALERTS) == NWS_ALERTS_URL
    assert feed_url(Feed.CITIBIKE) == CITIBIKE_GBFS_URL
    forecast = feed_url(Feed.OPEN_METEO)
    assert "open-meteo.com" in forecast
    assert str(SAMPLE_LATITUDE) in forecast

    with pytest.raises(ValueError, match="limit"):
        feed_url(Feed.NYC_311, limit=MIN_FETCH_LIMIT - 1)
    with pytest.raises(ValueError, match="limit"):
        feed_url(Feed.COLLISIONS, limit=MAX_FETCH_LIMIT + 1)


def test_fetch_writes_raw_bytes_and_keeps_the_token_out_of_the_file(tmp_path: Path) -> None:
    dest = tmp_path
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["token"] = request.headers.get(SOCRATA_APP_TOKEN_HEADER, "")
        seen["agent"] = request.headers.get("User-Agent", "")
        return httpx.Response(200, content=b"[]")

    token = "secret-token"
    result = fetch_feed(
        Feed.NYC_311,
        limit=1,
        dest_root=dest,
        user_agent="unit-test-agent",
        fetched_at=datetime(2026, 12, 6, 17, 0, tzinfo=UTC),
        app_token=token,
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert result.body_path.read_bytes() == b"[]"
    meta_text = result.meta_path.read_text(encoding="utf-8")
    assert token not in meta_text
    assert "Raw landing file" in meta_text
    assert seen["token"] == token
    assert seen["agent"] == "unit-test-agent"


def test_fetch_does_not_send_a_socrata_token_to_weather(tmp_path: Path) -> None:
    seen: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["token"] = request.headers.get(SOCRATA_APP_TOKEN_HEADER, "")
        return httpx.Response(200, content=b"{}")

    fetch_feed(
        Feed.NWS_ALERTS,
        limit=None,
        dest_root=tmp_path,
        user_agent="unit-test-agent",
        fetched_at=datetime(2026, 12, 6, 17, 5, tzinfo=UTC),
        app_token="secret-token",
        client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert seen["token"] == ""


def test_fetch_raises_on_upstream_error(tmp_path: Path) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, content=b"unavailable")

    with pytest.raises(FeedFetchError, match="503"):
        fetch_feed(
            Feed.COLLISIONS,
            limit=1,
            dest_root=tmp_path,
            user_agent="unit-test-agent",
            fetched_at=datetime(2026, 12, 6, 17, 6, tzinfo=UTC),
            client=httpx.Client(transport=httpx.MockTransport(handler)),
        )
