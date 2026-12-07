"""Fetch a small raw sample of one public feed into data/raw.

Usage:
    uv run python scripts/fetch_feeds.py 311 --limit 100
    uv run python scripts/fetch_feeds.py collisions --limit 100
    uv run python scripts/fetch_feeds.py nws-alerts
    uv run python scripts/fetch_feeds.py open-meteo
    uv run python scripts/fetch_feeds.py citibike

Files land under data/raw, which is gitignored. The script retries a few times.
It does not page through a full extract. The offline demo uses data/snapshots.
"""

from ops_dashboard.fetch import main

if __name__ == "__main__":
    raise SystemExit(main())
