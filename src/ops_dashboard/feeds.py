"""Public feed URLs.

Fetch scripts write a capped raw sample. Resumable paging, retries, and schema
snapshots are milestone M1, not this module.
"""

from enum import StrEnum
from typing import assert_never
from urllib.parse import urlencode

from ops_dashboard.constants import (
    CITIBIKE_GBFS_URL,
    MAX_FETCH_LIMIT,
    MIN_FETCH_LIMIT,
    NWS_ALERTS_URL,
    NYC_OPEN_DATA_RESOURCE,
    OPEN_METEO_CURRENT,
    OPEN_METEO_FORECAST_URL,
    OPEN_METEO_TIMEZONE,
    SAMPLE_LATITUDE,
    SAMPLE_LONGITUDE,
    SOCRATA_311_RESOURCE_ID,
    SOCRATA_COLLISIONS_RESOURCE_ID,
)


class Feed(StrEnum):
    NYC_311 = "311"
    COLLISIONS = "collisions"
    NWS_ALERTS = "nws-alerts"
    OPEN_METEO = "open-meteo"
    CITIBIKE = "citibike"


SODA_FEEDS = frozenset({Feed.NYC_311, Feed.COLLISIONS})


def validate_fetch_limit(limit: int) -> None:
    if limit < MIN_FETCH_LIMIT or limit > MAX_FETCH_LIMIT:
        raise ValueError(f"limit must be between {MIN_FETCH_LIMIT} and {MAX_FETCH_LIMIT}")


def feed_url(feed: Feed, *, limit: int | None = None) -> str:
    """Return the request URL for one feed.

    ``limit`` applies to the Socrata feeds. The other feeds ignore it because
    their sample endpoints are already a single document.
    """

    match feed:
        case Feed.NYC_311:
            return _soda_url(SOCRATA_311_RESOURCE_ID, limit)
        case Feed.COLLISIONS:
            return _soda_url(SOCRATA_COLLISIONS_RESOURCE_ID, limit)
        case Feed.NWS_ALERTS:
            return NWS_ALERTS_URL
        case Feed.OPEN_METEO:
            query = urlencode(
                {
                    "latitude": SAMPLE_LATITUDE,
                    "longitude": SAMPLE_LONGITUDE,
                    "current": OPEN_METEO_CURRENT,
                    "timezone": OPEN_METEO_TIMEZONE,
                }
            )
            return f"{OPEN_METEO_FORECAST_URL}?{query}"
        case Feed.CITIBIKE:
            return CITIBIKE_GBFS_URL
        case unreachable:
            assert_never(unreachable)


def _soda_url(resource_id: str, limit: int | None) -> str:
    if limit is None:
        raise ValueError("Socrata feeds require a row limit")
    validate_fetch_limit(limit)
    query = urlencode({"$limit": str(limit)})
    return f"{NYC_OPEN_DATA_RESOURCE}/{resource_id}.json?{query}"
