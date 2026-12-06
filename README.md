# Northgate ops dashboard

Northgate District Public Works is a fictional city-district office. Complaints arrive through NYC 311, crews log work in a legacy export, and the morning meeting runs off three spreadsheets and a weather app. This project will give the supervisor one screen: which requests are about to breach their service target, where complaints are clustering, and what the weather will do to tomorrow's workload.

The pipeline lands public feeds and synthetic customer files as raw files, normalizes them, reconciles 311 requests to work orders with a match score and a reason, and raises a few alerts tuned by replaying a fixed window of history. Every metric is meant to drill through to the underlying rows, and a stale feed is meant to show up as its own alert.

**Status: planning and foundations.** The engagement plan is in [docs/PLAN.md](docs/PLAN.md). The service starts and answers a health check. Connectors, reconciliation, metrics, alerts, and the dashboard are not built yet. Milestones M0 through M5 in the plan are the roadmap.

This is one of three projects in a forward-deployed engineer portfolio. The other two are linked from [docs/PORTFOLIO.md](docs/PORTFOLIO.md).

## How to run

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repo root:

```bash
uv sync
uv run ops-dashboard
```

Then open `http://127.0.0.1:8000/health`. A JSON body of `{"status":"ok","service":"ops-dashboard"}` means the skeleton is up. `http://127.0.0.1:8000/` reports the stage (`foundations`), and `http://127.0.0.1:8000/docs` is the generated API page.

Configuration is environment variables. Defaults match [.env.example](.env.example), so a `.env` file is optional:

```bash
cp .env.example .env
```

There are no API keys in the example file. Live LLM calls are disabled.

### Checks

These are the same commands CI runs:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

### Fetch a small raw sample

Datasets are not committed. The fetch script writes a capped sample under `data/raw/`, which is gitignored. Socrata samples are not filtered to a district, and the script does not page or retry (that is milestone M1).

```bash
uv run python scripts/fetch_feeds.py 311 --limit 100
uv run python scripts/fetch_feeds.py collisions --limit 100
uv run python scripts/fetch_feeds.py nws-alerts
uv run python scripts/fetch_feeds.py open-meteo
uv run python scripts/fetch_feeds.py citibike
```

`uv run ops-fetch` is the same entry point.

### Eval stub

The harness scores a synthetic fixture. It does not reconcile real rows.

```bash
uv run ops-eval \
  --fixture evals/fixtures/synthetic_reconciliation.jsonl \
  --baseline evals/baselines/reconciliation_stub.json \
  --output evals/results/reconciliation_stub.json
```

### Docker

The image serves the same process on port 8000. This environment did not have a Docker daemon, so the image has not been built here.

```bash
docker build -t fde-ops-dashboard .
docker run --rm -p 8000:8000 fde-ops-dashboard
```

## Layout

| Path | What it is |
| --- | --- |
| `src/ops_dashboard/` | FastAPI app, config, fetch helpers, synthetic-data stub, recorded-fixture LLM client |
| `scripts/fetch_feeds.py` | Download a small raw sample of a public feed |
| `evals/` | Synthetic fixtures, stub baseline, and generated reports |
| `docs/PLAN.md` | Engagement plan, milestones, and the shared portfolio sections |
| `docs/DECISIONS.md` | Choices the plan left open |
| `docs/PORTFOLIO.md` | The three portfolio projects |

## Roadmap

The full plan, including success criteria, sources, architecture, hard parts, the MVP cut, stretch goals, and the demo script, is [docs/PLAN.md](docs/PLAN.md). In short:

| Milestone | Deliverable |
| --- | --- |
| M0 | Source notes and a generator for messy synthetic customer files |
| M1 | Resumable loaders, raw landing, schema snapshots, freshness checks |
| M2 | Canonical model, match rules with scores, unmatched report |
| M3 | Metrics, alert rules, historical replay and tuning |
| M4 | Dashboard: overview, map, drill-through, unmatched screen |
| M5 | Case study and a short demo video |

Stack choices for this repo are in [docs/DECISIONS.md](docs/DECISIONS.md). The customer, the work orders, and the eval fixtures in the repo are synthetic. Public feeds stay on the publisher's site until a fetch script is run locally.
