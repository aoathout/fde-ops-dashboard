# Decisions

Short records of choices the scoping plan left open, and of one place this repo differs from the plan's monorepo sketch. The plan text stays in [PLAN.md](PLAN.md). Dates are the day the foundation landed (2026-12-06).

## ADR 1: Three repositories

**Context.** The plan recommends one public monorepo, `fde-portfolio`, with project folders and a shared package.

**Decision.** This work lives in `fde-ops-dashboard`. The sister repos are [fde-coverage-memo](https://github.com/aoathout/fde-coverage-memo) and [fde-invoice-agent](https://github.com/aoathout/fde-invoice-agent). Shared-foundation modules for this project live in `src/ops_dashboard/` (config, JSON logs, recorded-fixture LLM client, eval stub, seeded synthetic rows).

**Consequences.** A fix to the eval runner or LLM client has to be repeated in the other repos until someone extracts a package. Each repo can still be cloned and run on its own.

## ADR 2: Python toolchain, with mypy as the type checker

**Context.** The plan names Python 3.12, uv, ruff, pytest, and GitHub Actions. It also names TypeScript and Next.js for UI. It does not name a Python type checker, and CI here has to type-check.

**Decision.** The service is a src-layout package managed by uv 0.13. Ruff lints and formats. mypy in strict mode is the type checker, with the Pydantic plugin so `Settings` type-checks. pytest is the test runner. Starlette's test client expects the `httpx2` package, so that dependency is dev-only. Feed downloads use `httpx`. The runnable skeleton is FastAPI: `GET /health` and a short `GET /`.

**Consequences.** CI installs uv 0.13.13, then runs ruff, mypy, and pytest. The MVP dashboard is server-rendered HTML from FastAPI so one command runs the demo offline. Next.js remains the plan's UI sketch and is not a second app in this repo. See ADR 11.

## ADR 3: GitHub Actions cron for the MVP schedule

**Context.** The plan allows Dagster (asset checks for freshness and row counts) or plain GitHub Actions cron for the MVP.

**Decision.** The MVP scheduler is GitHub Actions cron. No schedule is committed yet, because there is no connector job to run. The fetch script is a manual sample download.

**Consequences.** Freshness checks will be ordinary test or workflow steps rather than Dagster asset checks. Dagster can replace the cron workflow later if the asset graph earns it.

## ADR 4: DuckDB and SQL, with dbt deferred

**Context.** The plan's warehouse is DuckDB on Parquet, with SQL transforms, optionally via dbt.

**Decision.** DuckDB plus Parquet and hand-written SQL is the warehouse path. dbt is deferred until a transform set needs a project structure. As of the MVP, open requests are inserted into an in-memory DuckDB table and copied to `data/mart/open_requests.parquet` (gitignored) on each replay. Committed inputs stay JSON and CSV.

**Consequences.** Hotspot and age-bucket counts are SQL `GROUP BY` queries. Raw public extracts are the small files under `data/snapshots/`, not a full historical pull.

## ADR 5: Fly.io as the deploy target, not provisioned yet

**Context.** The plan says to pick Fly.io or Cloud Run and use it for all three, and to check free-tier limits before committing.

**Decision.** Fly.io is the target. Nothing is deployed in this change, and there is no `fly.toml` yet.

**Consequences.** Checked on 6 Dec 2026 against [Fly.io's free-plan docs](https://docs.fly.io/about/free-plan) and [pricing](https://docs.fly.io/about/pricing): a new account gets a one-time $1 credit with no card (it expires after 7 days) and $5 of usage each month after a card is added. The free plan allows up to 3 shared-cpu machines and one Managed Postgres cluster on the Developer plan. The smallest always-on machine cited there is `shared-cpu-1x` with 256 MB RAM, about $2.19 per 30 days in `iad` or `ewr`, plus transfer. Using more than the $5 moves the organization to pay-as-you-go and bills the whole month. Re-read those pages before the first deploy. A single small machine fits the plan's "one small machine" demo line if the free allowance still covers it.

## ADR 6: Login-free demo, Cloudflare Access for a later operator gate

**Context.** The plan's public demo is read-only on preloaded sample data, with no login. Operator screens sit behind a magic link or Cloudflare Access. Any LLM call gets a per-IP rate limit and a global daily spend cap.

**Decision.** This demo has no login. When an operator screen exists, the gate is Cloudflare Access, which avoids running an email sender for magic links. On 7 Dec 2026 the cap was aligned across the portfolio: the environment variable is `DAILY_SPEND_CAP_USD` and the default is `0`. `LLM_PROVIDER` defaults to `fixture`. A demo deploy that calls a live provider sets the cap explicitly. Recorded fixtures are priced at $0, and `LlmClient` refuses any other provider.

**Consequences.** `.env.example` carries `DAILY_SPEND_CAP_USD=0` and `LLM_PROVIDER=fixture`. No provider SDK and no API key variable are in the repo. The cap is enforced on the fixture client's reported cost. The shift briefing is rejected if that cost would exceed the cap.

## ADR 7: Eval results are files, and the stub baseline gates CI

**Context.** The plan's eval harness uses versioned JSONL golden sets, plain scorers, JSON results, a markdown summary, and a CI failure when a score regresses against a committed baseline. promptfoo or Inspect are optional comparison tools.

**Decision.** `ops-eval` scores the replay matcher against `data/customer/truth.jsonl`, the generator's known links. A link whose work order opens after the replay instant is not yet expected. CI compares the report to `evals/baselines/reconciliation.json`. The write-up is `evals/baselines/summary.md`. promptfoo and Inspect are not installed.

**Consequences.** On the committed snapshot the score is precision 1.0000 and recall 0.8462 (11 true positives, 0 false positives, 2 false negatives, 11 true negatives, 24 requests already created). The two misses are reference numbers whose complaint type was changed to `Other`. CI fails if those rates move.

## ADR 8: Structured JSON logs, Langfuse later

**Context.** The plan calls for structured JSON logs, request ids, and optional Langfuse tracing for LLM calls.

**Decision.** Logs are JSON lines, and `/health` returns an `x-request-id`. Langfuse waits until a live model call exists.

**Consequences.** The shift briefing is grounded sentences with request links. The fixture provider may only echo that text, at $0. Langfuse is still unused, because there is no live model call.

## ADR 9: MIT license

**Context.** The plan's portfolio-hygiene row says to include a license file and does not name one. The repo is private today and is meant to be presentable in public.

**Decision.** The license is MIT, copyright Aaron Oathout, 2026.

**Consequences.** The file is [LICENSE](../LICENSE). Publishing still needs the plan's other hygiene pass: no employer material, secrets scan, and a re-check of source terms.

## ADR 10: Sample fetch limits and an unnamed district

**Context.** The plan's customer covers "a few NYC community boards" and says to pick a fixed replay window, for example a winter month with a storm. It does not name the boards or the month.

**Decision.** Fetch scripts default Socrata pulls to 100 rows and refuse a limit above 5,000. Northgate, for this demo, is Manhattan community boards 01, 02, and 03. The plan does not name the boards; this is a stand-in so the replay is fixed. The replay instant is 2024-01-16 16:00 America/New_York, on requests created from 15 Jan through 17 Jan 2024. The Open-Meteo sample is the archive for latitude 40.71, longitude -74.01.

**Consequences.** The demo and CI read `data/snapshots/` and `data/customer/`. `data/raw/` is still the gitignored landing zone for a live fetch. 311 timestamps are America/New_York with no offset, and the normalizer records that.

## ADR 11: One server-rendered dashboard

**Context.** The plan names FastAPI plus Next.js and a MapLibre map with a free tile source, and says to check that source's usage policy.

**Decision.** The MVP UI is HTML rendered by FastAPI. Hotspots are a table of community-board counts, not a tile map. MapLibre and a tile host are deferred because the demo and CI have to work with no network, and a tile policy was not chosen.

**Consequences.** `uv run ops-dashboard` is the whole demo. A second Node app is not required.

## ADR 12: Where a live feed cannot replay January 2024

**Context.** The active NWS alerts API returns current alerts only. Citi Bike GBFS station status is also current, with no archive for 16 Jan 2024.

**Decision.** `data/snapshots/nws_alerts.json` is one synthetic Winter Weather Advisory, labeled synthetic, shaped like an `api.weather.gov` feature, and active during the replay window. `data/snapshots/citibike.json` is twelve real lower-Manhattan stations observed on 7 Dec 2026, trimmed from GBFS. The dashboard says the bike counts are not from January 2024. 311, collisions, and the Open-Meteo archive are real extracts for the window.

**Consequences.** Breaking Citi Bike in the UI (`break_feed=citibike`) is how the stale-feed alert is demonstrated. The live fetch scripts still call the current APIs and write gitignored files under `data/raw/`.
