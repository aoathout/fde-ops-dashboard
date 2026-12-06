"""Fetch a small raw sample of one public feed into data/raw.

Usage:
    uv run python scripts/fetch_feeds.py 311 --limit 100
    uv run python scripts/fetch_feeds.py collisions --limit 100
    uv run python scripts/fetch_feeds.py nws-alerts
    uv run python scripts/fetch_feeds.py open-meteo
    uv run python scripts/fetch_feeds.py citibike

Files land under data/raw, which is gitignored. This script does not page,
retry, or normalize. Those behaviors are milestone M1.
"""

from ops_dashboard.fetch import main

if __name__ == "__main__":
    raise SystemExit(main())
