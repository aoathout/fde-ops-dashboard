"""Download one public feed into an immutable raw file plus a metadata sidecar."""

import argparse
import json
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

from ops_dashboard.config import Settings
from ops_dashboard.constants import (
    ACCEPT_HEADER,
    DEFAULT_FETCH_LIMIT,
    FETCH_ATTEMPTS,
    FETCH_BACKOFF_SECONDS,
    HTTP_ACCEPT,
    HTTP_TIMEOUT_SECONDS,
    RAW_LANDING_NOTE,
    SOCRATA_APP_TOKEN_HEADER,
    USER_AGENT_HEADER,
)
from ops_dashboard.feeds import SODA_FEEDS, Feed, feed_url, validate_fetch_limit


class FeedFetchError(RuntimeError):
    """The upstream feed returned a non-success status."""


@dataclass(frozen=True)
class FetchResult:
    feed: str
    url: str
    body_path: Path
    meta_path: Path
    byte_count: int
    fetched_at: str


def resolve_limit(feed: Feed, requested: int | None) -> int | None:
    if feed in SODA_FEEDS:
        limit = DEFAULT_FETCH_LIMIT if requested is None else requested
        validate_fetch_limit(limit)
        return limit
    if requested is not None:
        validate_fetch_limit(requested)
    return None


def fetch_feed(
    feed: Feed,
    *,
    limit: int | None,
    dest_root: Path,
    user_agent: str,
    fetched_at: datetime,
    app_token: str = "",
    client: httpx.Client | None = None,
) -> FetchResult:
    if fetched_at.tzinfo is None:
        raise ValueError("fetched_at must be timezone-aware")
    url = feed_url(feed, limit=limit)
    headers = {USER_AGENT_HEADER: user_agent, ACCEPT_HEADER: HTTP_ACCEPT}
    if app_token and feed in SODA_FEEDS:
        headers[SOCRATA_APP_TOKEN_HEADER] = app_token

    owns_client = client is None
    http = client or httpx.Client(timeout=HTTP_TIMEOUT_SECONDS, follow_redirects=True)
    try:
        response = _get_with_retries(http, url, headers, feed, sleep=owns_client)
        body = response.content
    finally:
        if owns_client:
            http.close()

    stamp = fetched_at.strftime("%Y%m%dT%H%M%SZ")
    directory = dest_root / feed.value
    directory.mkdir(parents=True, exist_ok=True)
    body_path = directory / f"{stamp}.json"
    meta_path = directory / f"{stamp}.meta.json"
    if body_path.exists() or meta_path.exists():
        raise FileExistsError(f"landing files already exist for {stamp}")

    body_path.write_bytes(body)
    meta = {
        "feed": feed.value,
        "url": url,
        "fetched_at": fetched_at.isoformat(),
        "byte_count": len(body),
        "note": RAW_LANDING_NOTE,
    }
    meta_path.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return FetchResult(
        feed=feed.value,
        url=url,
        body_path=body_path,
        meta_path=meta_path,
        byte_count=len(body),
        fetched_at=fetched_at.isoformat(),
    )


def _get_with_retries(
    http: httpx.Client,
    url: str,
    headers: dict[str, str],
    feed: Feed,
    *,
    sleep: bool,
) -> httpx.Response:
    last_error: FeedFetchError | None = None
    for attempt in range(FETCH_ATTEMPTS):
        response = http.get(url, headers=headers)
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            last_error = FeedFetchError(f"{feed.value} returned HTTP {exc.response.status_code}")
            if attempt + 1 == FETCH_ATTEMPTS:
                raise last_error from exc
            if sleep:
                time.sleep(FETCH_BACKOFF_SECONDS * (2**attempt))
            continue
        return response
    raise last_error or FeedFetchError(f"{feed.value} failed")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Write a small raw sample of one public feed. "
            "This retries a few times, then stops. It does not page through a full dataset. "
            "Socrata samples default to a short row cap and are not filtered "
            "to a district."
        )
    )
    parser.add_argument("feed", choices=[feed.value for feed in Feed])
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dest", type=Path, default=None)
    args = parser.parse_args(argv)

    settings = Settings()
    feed = Feed(args.feed)
    result = fetch_feed(
        feed,
        limit=resolve_limit(feed, args.limit),
        dest_root=args.dest if args.dest is not None else settings.data_raw_dir,
        user_agent=settings.http_user_agent,
        fetched_at=datetime.now(UTC),
        app_token=settings.socrata_app_token,
    )
    print(result.body_path)
    return 0
