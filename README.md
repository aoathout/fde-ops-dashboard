# Northgate ops dashboard

Northgate District Public Works is a fictional city-district office. Complaints arrive through NYC 311, crews log work in a legacy export, and the morning meeting runs off three spreadsheets and a weather app. This dashboard is the one screen for that meeting: which requests are about to breach their service target, where complaints are clustering, and what the weather does to the next day.

The replay is frozen at **16:00 America/New_York on 16 Jan 2024**, for Manhattan community boards 01, 02, and 03. 311, collisions, and the Open-Meteo archive in `data/snapshots/` are small real extracts. Work orders, the crew roster, and service targets are synthetic. The NWS advisory is synthetic because the live alerts API cannot replay that day. Citi Bike station counts are a later GBFS observation, and the page says so.

**Status: MVP, offline from committed snapshots.** Live fetches are optional and write gitignored files. The engagement plan is in [docs/PLAN.md](docs/PLAN.md). Decisions are in [docs/DECISIONS.md](docs/DECISIONS.md). The other two portfolio projects are in [docs/PORTFOLIO.md](docs/PORTFOLIO.md).

## Quickstart

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repo root, with no API keys and no network:

```bash
uv sync
uv run ops-dashboard
```

Open `http://127.0.0.1:8000/`. `http://127.0.0.1:8000/health` returns `{"status":"ok","service":"ops-dashboard"}`.

Optional overrides are in [.env.example](.env.example). `LLM_PROVIDER` defaults to `fixture`. `DAILY_SPEND_CAP_USD` defaults to `0`. The briefing fixture costs $0.

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
uv run ops-eval --output evals/results/reconciliation.json --baseline evals/baselines/reconciliation.json
```

## Demo walkthrough

The same path a supervisor would click. Screenshots are from this replay.

1. **The messy export.** The overview lists the defects in `data/customer/work_orders.csv`: mixed date formats, a column renamed to `type_of_complaint`, a duplicate id, a row closed before it was opened, and one timestamp labeled UTC that is actually Eastern.

   ![Overview: backlog, alerts, match rate, and the defect list](docs/images/overview.png)

2. **Reconcile.** Match rate on the replay is 46% of requests already created (11 of 24 accepted). Precision against the generator's known links is 1.0000. Recall is 0.8462. The two misses are reference numbers whose type was changed to `Other`.

   ![Unmatched requests with the matcher's reason](docs/images/unmatched.png)

3. **Replay the afternoon.** Breach alerts are already on the overview. One street-light request has about 7.4 hours of lead time. One signal is already past its target. A Street Light Condition spike is 4 new requests in six hours after none in the previous six. Click any count to see the rows.

   ![Drill-through to the open requests behind a hotspot](docs/images/drill.png)

4. **Stale feed.** Choose **Mark Citi Bike stale**. The freshness alert appears and the Citi Bike row flips to stale. Reload without `break_feed` and the feed is fresh again relative to the replay clock.

5. **What it cost.** The page runs on one process from the committed files. The fixture briefing costs $0. Numbers and the lead time are written up in [evals/baselines/summary.md](evals/baselines/summary.md).

Weather on the page is from the Open-Meteo archive and is [CC BY 4.0](https://open-meteo.com/en/licence). The page attributes Open-Meteo.

## What a real customer would get next

A connector to the actual work-order system, thresholds tuned with the supervisor on a labeled week, and on-call routing. Slack delivery, a MapLibre map, and a hosted Fly.io app are not in this MVP. The scheduled refresh is still a manual fetch: the scripts retry, and they do not page through the full 311 table.

```bash
uv run python scripts/fetch_feeds.py 311 --limit 100
uv run python scripts/fetch_feeds.py collisions --limit 100
uv run python scripts/fetch_feeds.py nws-alerts
uv run python scripts/fetch_feeds.py open-meteo
uv run python scripts/fetch_feeds.py citibike
```

Those files land in `data/raw/`, which is gitignored. The demo does not read them.

## Layout

| Path | What it is |
| --- | --- |
| `src/ops_dashboard/` | Load, normalize, reconcile, DuckDB marts, alerts, briefing, HTML |
| `data/snapshots/` | Small committed public extracts and the synthetic NWS alert |
| `data/customer/` | Synthetic work orders, roster, targets, and the generator's truth file |
| `evals/baselines/` | Reconciliation score that CI must match |
| `docs/PLAN.md` | The engagement plan |

## Docker

The image serves the same process on port 8000. Build it where Docker is available:

```bash
docker build -t fde-ops-dashboard .
docker run --rm -p 8000:8000 fde-ops-dashboard
```
