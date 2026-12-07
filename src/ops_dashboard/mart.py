"""Age buckets and hotspot counts in DuckDB, with a Parquet copy of the rows."""

from datetime import datetime
from pathlib import Path

import duckdb

from ops_dashboard.constants import AGE_BUCKETS
from ops_dashboard.domain import AgeBucket, Hotspot, ServiceRequest
from ops_dashboard.textutil import hours_between


def age_bucket_label(age_hours: float) -> str:
    for start, end, label in AGE_BUCKETS:
        if age_hours >= start and (end is None or age_hours < end):
            return label
    return "0-12h"


def summarize(
    requests: list[ServiceRequest],
    *,
    as_of: datetime,
    mart_dir: Path,
) -> tuple[list[AgeBucket], list[Hotspot]]:
    open_rows = [
        request
        for request in requests
        if request.created_at <= as_of and (request.closed_at is None or request.closed_at > as_of)
    ]
    connection = duckdb.connect()
    try:
        connection.execute(
            """
            CREATE TABLE open_requests (
                request_id VARCHAR,
                community_board VARCHAR,
                age_bucket VARCHAR
            )
            """
        )
        connection.executemany(
            "INSERT INTO open_requests VALUES (?, ?, ?)",
            [
                (
                    request.request_id,
                    request.community_board,
                    age_bucket_label(max(hours_between(request.created_at, as_of), 0.0)),
                )
                for request in open_rows
            ],
        )
        mart_dir.mkdir(parents=True, exist_ok=True)
        parquet_path = (mart_dir / "open_requests.parquet").resolve()
        connection.execute(f"COPY open_requests TO '{parquet_path}' (FORMAT PARQUET)")
        bucket_rows = connection.execute(
            """
            SELECT age_bucket, COUNT(*) AS n, LIST(request_id ORDER BY request_id)
            FROM open_requests
            GROUP BY age_bucket
            ORDER BY age_bucket
            """
        ).fetchall()
        hotspot_rows = connection.execute(
            """
            SELECT community_board, COUNT(*) AS n, LIST(request_id ORDER BY request_id)
            FROM open_requests
            GROUP BY community_board
            ORDER BY n DESC, community_board
            """
        ).fetchall()
    finally:
        connection.close()
    return _buckets(bucket_rows), _hotspots(hotspot_rows)


def _buckets(rows: list[tuple[object, ...]]) -> list[AgeBucket]:
    found = {str(row[0]): row for row in rows}
    buckets: list[AgeBucket] = []
    for _, _, label in AGE_BUCKETS:
        row = found.get(label)
        if row is None:
            buckets.append(AgeBucket(label=label, count=0, request_ids=()))
            continue
        buckets.append(AgeBucket(label=label, count=int(str(row[1])), request_ids=_ids(row[2])))
    return buckets


def _hotspots(rows: list[tuple[object, ...]]) -> list[Hotspot]:
    hotspots: list[Hotspot] = []
    for row in rows:
        hotspots.append(
            Hotspot(
                community_board=str(row[0]),
                count=int(str(row[1])),
                request_ids=_ids(row[2]),
            )
        )
    return hotspots


def _ids(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(item) for item in value)
    return ()
