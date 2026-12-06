# Decisions

Short records of choices the scoping plan left open, and of one place this repo differs from the plan's monorepo sketch. The plan text stays in [PLAN.md](PLAN.md). Dates are the day the foundation landed (2026-12-06).

## ADR 1: Three repositories

**Context.** The plan recommends one public monorepo, `fde-portfolio`, with project folders and a shared package.

**Decision.** This work lives in `fde-ops-dashboard`. The sister repos are [fde-coverage-memo](https://github.com/aoathout/fde-coverage-memo) and [fde-invoice-agent](https://github.com/aoathout/fde-invoice-agent). Shared-foundation modules for this project live in `src/ops_dashboard/` (config, JSON logs, recorded-fixture LLM client, eval stub, seeded synthetic rows).

**Consequences.** A fix to the eval runner or LLM client has to be repeated in the other repos until someone extracts a package. Each repo can still be cloned and run on its own.

## ADR 2: Python toolchain, with mypy as the type checker

**Context.** The plan names Python 3.12, uv, ruff, pytest, and GitHub Actions. It also names TypeScript and Next.js for UI. It does not name a Python type checker, and CI here has to type-check.

**Decision.** The service is a src-layout package managed by uv 0.13. Ruff lints and formats. mypy in strict mode is the type checker, with the Pydantic plugin so `Settings` type-checks. pytest is the test runner. Starlette's test client expects the `httpx2` package, so that dependency is dev-only. Feed downloads use `httpx`. The runnable skeleton is FastAPI: `GET /health` and a short `GET /`.

**Consequences.** CI installs uv 0.13.13, then runs ruff, mypy, and pytest. Next.js is the chosen UI and arrives with milestone M4, when there is a screen to build. Standing up an unused frontend toolchain in this change would not exercise a dashboard.

## ADR 3: GitHub Actions cron for the MVP schedule

**Context.** The plan allows Dagster (asset checks for freshness and row counts) or plain GitHub Actions cron for the MVP.

**Decision.** The MVP scheduler is GitHub Actions cron. No schedule is committed yet, because there is no connector job to run. The fetch script is a manual sample download.

**Consequences.** Freshness checks will be ordinary test or workflow steps rather than Dagster asset checks. Dagster can replace the cron workflow later if the asset graph earns it.

## ADR 4: DuckDB and SQL, with dbt deferred

**Context.** The plan's warehouse is DuckDB on Parquet, with SQL transforms, optionally via dbt.

**Decision.** DuckDB plus Parquet and hand-written SQL is the warehouse path. dbt is deferred until a transform set needs a project structure. The DuckDB package is not installed in this change; there is no table to create yet.

**Consequences.** The first loader milestone adds the dependency and the raw-to-Parquet landing. Until then the fetch script writes JSON files under `data/raw/`.

## ADR 5: Fly.io as the deploy target, not provisioned yet

**Context.** The plan says to pick Fly.io or Cloud Run and use it for all three, and to check free-tier limits before committing.

**Decision.** Fly.io is the target. Nothing is deployed in this change, and there is no `fly.toml` yet.

**Consequences.** Checked on 6 Dec 2026 against [Fly.io's free-plan docs](https://docs.fly.io/about/free-plan) and [pricing](https://docs.fly.io/about/pricing): a new account gets a one-time $1 credit with no card (it expires after 7 days) and $5 of usage each month after a card is added. The free plan allows up to 3 shared-cpu machines and one Managed Postgres cluster on the Developer plan. The smallest always-on machine cited there is `shared-cpu-1x` with 256 MB RAM, about $2.19 per 30 days in `iad` or `ewr`, plus transfer. Using more than the $5 moves the organization to pay-as-you-go and bills the whole month. Re-read those pages before the first deploy. A single small machine fits the plan's "one small machine" demo line if the free allowance still covers it.

## ADR 6: Login-free demo, Cloudflare Access for a later operator gate

**Context.** The plan's public demo is read-only on preloaded sample data, with no login. Operator screens sit behind a magic link or Cloudflare Access. Any LLM call gets a per-IP rate limit and a global daily spend cap.

**Decision.** This skeleton has no login and no operator screen. When an operator screen exists, the gate is Cloudflare Access, which avoids running an email sender for magic links. The daily spend cap defaults to $2. The plan requires a cap and does not name an amount. Recorded fixtures are priced at $0, and `LlmClient` refuses any other provider.

**Consequences.** `.env.example` carries `LLM_DAILY_SPEND_CAP_USD` and `LLM_RECORDED_FIXTURES`. No provider SDK and no API key variable are in the repo. The cap is enforced on the fixture client's reported cost, which is zero for the committed fixture.

## ADR 7: Eval results are files, and the stub baseline gates CI

**Context.** The plan's eval harness uses versioned JSONL golden sets, plain scorers, JSON results, a markdown summary, and a CI failure when a score regresses against a committed baseline. promptfoo or Inspect are optional comparison tools.

**Decision.** The harness is a local runner, `ops-eval`, over JSONL fixtures. The only committed fixture is synthetic and says so on every line. CI runs the unit test that compares the stub score to `evals/baselines/reconciliation_stub.json`. promptfoo and Inspect are not installed. A markdown summary waits until a real golden set exists.

**Consequences.** CI fails if the stub fixture's precision or recall drifts from 0.5. That number is the toy confusion matrix in the fixture, not a measured match rate. Reconciliation precision and recall against the generator's known truth arrive with M0 and M2.

## ADR 8: Structured JSON logs, Langfuse later

**Context.** The plan calls for structured JSON logs, request ids, and optional Langfuse tracing for LLM calls.

**Decision.** Logs are JSON lines, and `/health` returns an `x-request-id`. Langfuse waits until a live model call exists.

**Consequences.** There is nothing to trace yet. The case study cannot show Langfuse screenshots until the briefing stretch goal, if that goal is built.

## ADR 9: MIT license

**Context.** The plan's portfolio-hygiene row says to include a license file and does not name one. The repo is private today and is meant to be presentable in public.

**Decision.** The license is MIT, copyright Aaron Oathout, 2026.

**Consequences.** The file is [LICENSE](../LICENSE). Publishing still needs the plan's other hygiene pass: no employer material, secrets scan, and a re-check of source terms.

## ADR 10: Sample fetch limits and an unnamed district

**Context.** The plan's customer covers "a few NYC community boards" and says to pick a fixed replay window, for example a winter month with a storm. It does not name the boards or the month.

**Decision.** Fetch scripts default Socrata pulls to 100 rows and refuse a limit above 5,000, so a local run cannot download the full 311 table. The Open-Meteo sample uses latitude 40.71 and longitude -74.01 as a placeholder point, not a district boundary. The replay window and the community-board list stay unset until M0.

**Consequences.** A file under `data/raw/` is a sample, not the demo dataset. M0 has to name the boards and the window before connectors filter on them.
