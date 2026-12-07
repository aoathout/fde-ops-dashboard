# Plan: multi-source ops dashboard

Markdown conversion of the Project 2 sections from the FDE portfolio scoping plan (a canvas page whose link checks are dated 5 Dec 2026), plus the comparison, build-order, shared-foundations, presentation, and risk sections that apply to all three projects. Wording follows that plan. First person ("my estimates", "my judgment", "my box") is the plan author's voice.

Choices this repository made where the plan left an opening, and the split into three repos instead of one monorepo, are recorded in [DECISIONS.md](DECISIONS.md). They are not edited into the plan text below.

The MVP in this document now runs from committed snapshots. The README has the quickstart and the demo walkthrough. Eval numbers are in [evals/baselines/summary.md](../evals/baselines/summary.md).

A link check from this repo on 6 Dec 2026 is appended at the end. It does not replace the plan's own caveats.

## The plan in one line

Build the coverage memo tool first because it forces the shared eval harness and document pipeline, then the invoice agent, which reuses both, then the ops dashboard. MVP for all three is about 35 focused days; with every stretch goal about 47. These are the plan author's estimates, not measurements.

## Comparison at a glance

| | 1. Coverage memo | 2. Ops dashboard | 3. Invoice agent |
| --- | --- | --- | --- |
| Fictional customer | Small policyholder-side law firm | City district public works office | Property management company's AP team |
| MVP effort | 9 days | 10 days | 11 days |
| Stretch effort | +4 days | +4 days | +4 days |
| AI depth | High: grounded generation, citation checks | Low to medium: anomaly rules, optional briefing | High: extraction, routing, evals, agent safety |
| Integration depth | Low: PDFs only | High: five public feeds plus messy customer files | Medium: email, PDFs, ERP-style ledger |
| Wow factor (plan author's judgment) | Medium-high: every claim is checkable | Medium: visual, but dashboards are common | High: visible end-to-end loop with a human in it |
| Biggest risk | Hand-labeling the gold set; form copyright | Scope creep into a BI product | Looks like a demo unless the exception cases are nasty |
| Main audience it signals to | AI labs, applied-AI startups | Palantir-style data-integration roles | Any FDE role that ships agents into operations |

Skills coverage: all three prove customer scoping, messy-data handling, deployment and written tradeoffs. Only projects 1 and 3 prove LLM evals; only project 2 proves multi-source data modeling and scheduled pipelines.

| Piece | Effort |
| --- | --- |
| 3. Invoice agent | 11 days |
| 2. Ops dashboard | 10 days |
| 1. Coverage memo | 9 days |
| Shared foundations | 3 days |
| Portfolio wrap-up | 2 days |

## Recommended build order

A day is one focused working day directing AI coding agents. Roughly 35 days is 280 hours: about 14 weeks at 20 hours a week.

1. **Shared foundations (3 days).** Repo, CI, deploy skeleton, LLM client with cache and cost log, eval runner. Everything after this is faster.
2. **Project 1: Coverage memo (9 days).** Smallest surface and a clear accuracy story. It forces the eval harness and the citation-verification pattern into existence.
3. **Project 3: Invoice agent (11 days).** Reuses the LLM client, structured extraction and eval runner. Adds human-in-the-loop, audit trail and state machine work.
4. **Project 2: Ops dashboard (10 days).** Least AI-dependent, so it can run on weaker evenings. Reuses deploy, auth and the UI shell. Swap it to second place if you target data-integration-heavy roles.
5. **Portfolio wrap-up (2 days).** Top-level README, demo videos, case studies cross-linked, one pass for broken links and secrets.

## Shared foundations

| Area | Recommendation | Why |
| --- | --- | --- |
| Repo | One public monorepo, `fde-portfolio`: `/projects/coverage-memo`, `/projects/ops-dashboard`, `/projects/ap-agent`, `/shared`, `/docs/case-studies` | Shared code stays shared; each project still gets its own README and demo link. Pin the three project folders in the profile README. |
| Language and tooling | Python 3.12 with `uv`, `ruff`, `pytest`; TypeScript with Next.js for UI; Docker per service; GitHub Actions | Agents are strong on this stack, and CI is cheap to set up once. |
| Deploy target | Fly.io (Docker plus a small Postgres or volume), or Cloud Run if you prefer. Pick one and use it for all three. | One deploy recipe to document and debug. Check current free-tier limits before committing. |
| Auth | Public demo is read-only on preloaded sample data with no login. Operator screens sit behind a magic-link or Cloudflare Access gate. Per-IP rate limit plus a global daily spend cap on any LLM call. | Keeps the demo open without letting strangers run up your API bill or upload real documents. |
| LLM client | Thin wrapper in `/shared/llm`: provider-agnostic interface, structured-output schemas, on-disk response cache keyed by hash of prompt plus model, token and cost log per call, recorded-fixture mode | CI and demos run offline and cheaply; you can state cost per memo, per invoice. |
| Eval harness | Small custom runner in `/shared/evals`: versioned JSONL golden sets, scorers as plain functions, results written to `evals/results/*.json` plus a markdown summary, CI fails on regression against a committed baseline. Optional: promptfoo or Inspect for comparison runs. | Evals are the main thing separating an FDE demo from a toy. Keep them file-based and reviewable in diffs. |
| Observability | Structured JSON logs, request ids, optional Langfuse tracing for LLM calls | Lets the case study show real traces, not screenshots of chat. |
| Synthetic data | A `/shared/synth` module with seeded generators | Reproducible: anyone can rebuild the same data from the repo. |
| Token and compute cost | Cheaper model for bulk and development, stronger model only for final generation and judged evals; cache parsed documents; keep gold sets at tens of cases, not thousands; log cost per run in every eval report | Sensible spend without hiding the numbers. |

## Project 2: Ops dashboard

A district public works office has complaint, crash, weather and crew data in different places and formats. Ingest, normalize, reconcile, then surface a small set of metrics and alerts someone can act on at the start of a shift.

### Engagement brief and success criteria

> Northgate District Public Works covers a few NYC community boards. Complaints arrive through 311, crews log work in a legacy work-order export, and the morning meeting runs off three spreadsheets and a weather app. The supervisor wants one screen that says which requests are about to breach their service target, where complaints are clustering, and what the weather will do to tomorrow's workload.
>
> — Fictional customer brief

| Customer cares about | How we measure it | Target |
| --- | --- | --- |
| One trusted view of open work | Share of 311 requests matched to a work order, with unmatched list visible | Reported, with reasons for each unmatched class |
| Early warning on target breaches | Alerts raised before the target time, checked on historical replay | Set after first replay |
| Few false alarms | Alerts per day and share a supervisor would act on, judged on a labeled sample | Set after first replay |
| Data they can trust | Freshness and row-count checks per source; stale source shown on screen | Every feed shows last good load |
| Explainable numbers | Every metric drills to the underlying rows | 100% drill-through |

### Data sources

Links and check notes below are the plan's, from 5 Dec 2026. See the appendix for what this repo re-checked on 6 Dec 2026.

- **NYC 311 Service Requests from 2020 to Present (erm2-nwe9).** [Dataset page](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2010-to-Present/erm2-nwe9). data.cityofnewyork.us. The plan says the Socrata API returned JSON with no key, and 368,696 rows created 1 Nov to 5 Dec 2026. The href uses a "2010 to Present" slug; the title in the plan says 2020. Both are preserved here on purpose.
- **NYC Motor Vehicle Collisions (h9gi-nx95), JSON endpoint.** [JSON endpoint](https://data.cityofnewyork.us/resource/h9gi-nx95.json). data.cityofnewyork.us. The plan says it returned JSON, no key.
- **Socrata app tokens.** [App tokens](https://dev.socrata.com/docs/app-tokens.html). dev.socrata.com. Optional token for steadier throttling.
- **National Weather Service alerts API.** [Active alerts for New York](https://api.weather.gov/alerts/active?area=NY). api.weather.gov. The plan says it returned GeoJSON with no key, and that callers should send an identifying User-Agent.
- **NWS API documentation.** [Services web API](https://www.weather.gov/documentation/services-web-api). weather.gov. The plan says the page opens.
- **Open-Meteo forecast and history API.** [Docs](https://open-meteo.com/en/docs). open-meteo.com. The plan says it returned data with no key, and to read the terms for use limits.
- **Citi Bike GBFS feed.** [gbfs.json](https://gbfs.citibikenyc.com/gbfs/gbfs.json). gbfs.citibikenyc.com. The plan says it returned JSON. Optional extra feed for station status.
- **GBFS specification.** [MobilityData/gbfs](https://github.com/MobilityData/gbfs). The plan says the page opens.

Customer files and replay rules from the plan:

- Customer-side files are synthetic and generated from the real 311 rows so they overlap believably: a work-order CSV with mixed date formats, duplicate ids and free-text addresses, a crew roster spreadsheet, and a service-target table per complaint type.
- Deliberate mess to inject and document: timezone mismatches, retyped addresses, a renamed column halfway through the file, rows closed before they were opened, and a source that goes stale.
- Pick a fixed replay window (for example a winter month with a storm) so the demo and the evals are reproducible.

Do not commit large extracts. Fetch scripts live in `scripts/fetch_feeds.py` and write under `data/raw/`, which is gitignored.

### Architecture and stack

```mermaid
flowchart LR
  pub["Public APIs<br/>311, collisions, NWS, Open-Meteo, GBFS"]
  cust["Customer exports<br/>Work orders, roster, targets (synthetic)"]
  raw["Raw landing<br/>Immutable files with load metadata"]
  norm["Normalize<br/>Types, time zones, canonical ids, geocodes"]
  rec["Reconcile<br/>Match 311 to work orders, dedupe"]
  marts["Metrics marts<br/>Backlog, breach risk, hotspots"]
  alerts["Alert rules<br/>Thresholds, anomalies, freshness"]
  ui["Dashboard and API"]
  pub --> raw
  cust --> raw
  raw --> norm
  norm --> rec
  rec --> marts
  marts --> alerts
  marts --> ui
  alerts --> ui
```

| Piece | Plan |
| --- | --- |
| Pipelines | Python connectors with retries and paging, scheduled by Dagster (asset checks fit freshness and row-count tests) or plain GitHub Actions cron for the MVP |
| Warehouse | DuckDB with Parquet raw files; SQL transforms, optionally via dbt |
| Matching | Rules first (reference number, address plus time window plus type), fuzzy address matching second, with a score and a reason stored per match |
| API and UI | FastAPI plus Next.js; charts and a MapLibre map with a free tile source (check its usage policy) |
| Alerts | Rule-based first; simple statistical baselines (rolling mean and deviation by complaint type and hour) before anything fancier |

The foundations in this repo implement the API health check, the raw-sample fetch, and the harness shape. They do not implement normalize, reconcile, marts, alerts, or the dashboard. See [DECISIONS.md](DECISIONS.md) for GitHub Actions cron rather than Dagster, SQL rather than dbt, and Fly.io as the deploy target.

### Hard parts

| Problem | Approach |
| --- | --- |
| Sources disagree on ids, time zones and addresses | Canonical ids and UTC at the normalize step; keep source values beside canonical ones; log every transformation decision. |
| Reconciliation is never 100% | Store match score and reason; show unmatched rows as a first-class screen so the customer can see and fix the gap. |
| APIs paginate, throttle and change | Retries with backoff, resumable paging, schema snapshot per load, and an alert when a column appears or disappears. |
| Alert fatigue | Replay history, count alerts per day, tune thresholds against a labeled sample, and publish alerts-per-day beside recall. |
| Metrics nobody trusts | Every number drills to rows; each feed shows last good load and row count. |
| Data volume and cost | Pull only the filtered window and columns you need; incremental loads by `created_date`; DuckDB on one small machine. |
| Security and PII | Public data only plus synthetic customer files; no secrets in the repo; read-only public demo; per-source credentials via environment. |
| Evals | Reconciliation precision and recall against the generator's known truth; alert replay with precision and lead time; pipeline tests with fixture files for each injected defect. |

### MVP, stretch and milestones

**MVP cut**

- 311, weather alerts and the three synthetic customer files
- Raw landing, normalize, reconcile with match scores
- Four metrics: open backlog by age, breach risk, hotspots, match rate
- Three alert types: breach risk, complaint spike, stale feed
- One dashboard with drill-through and an unmatched-rows screen
- Replay mode on a fixed window

**Stretch goals (+4 days)**

- Grounded shift briefing written by an LLM, each sentence linked to rows (1 day)
- Weather-driven workload forecast for tomorrow (1.5 days)
- Data-quality scorecard and lineage view (1 day)
- Slack or email alert delivery (0.5 day)

| Milestone | Deliverable | Days |
| --- | --- | --- |
| M0 Recon and synthetic files | Source notes, generator for customer files with documented defects | 1.5 |
| M1 Connectors | Resumable loaders, raw landing, schema snapshots, freshness checks | 2 |
| M2 Normalize and reconcile | Canonical model, match rules with scores, unmatched report | 2 |
| M3 Metrics and alerts | Marts, alert rules, historical replay and tuning | 1.5 |
| M4 Dashboard | Overview, map, drill-through, unmatched screen, hosted | 2 |
| M5 Case study | Write-up, 2–3 minute demo video | 1 |

MVP effort for this project is 10 days. Stretch adds 4. The milestone days sum to 10.

### Demo and case study

Demo script:

1. **0:00 The messy inputs.** Show the raw work-order CSV next to a 311 row and name three defects.
2. **0:30 Reconcile.** Match rate and the unmatched screen, with reasons.
3. **1:00 Replay a storm day.** Breach-risk alert fires before the target; click through to the rows.
4. **1:45 Stale feed.** Break one source on purpose and show the freshness alert.
5. **2:15 What it cost to run.** One small machine, load time, and rows processed.

Case-study outline:

1. Problem: three spreadsheets and a weather app at the morning meeting.
2. Approach: land raw, normalize, reconcile with scores, alert with replay-tuned rules.
3. Tradeoffs: rules versus models, strict versus fuzzy matching, batch versus streaming, DuckDB versus a hosted warehouse.
4. Results: match rate, alerts per day, lead time on replay, freshness record.
5. What I would do next: real work-order system connector, user feedback on alerts, on-call routing.

**FDE skills this project is meant to prove:** integration across unlike sources, entity resolution, data-quality discipline, pipeline ops, and translating a supervisor's morning into metrics.

## How to present the portfolio

| Piece | What it contains |
| --- | --- |
| Top-level README | One paragraph on who you are, three project cards with a screenshot, live link, 2–3 minute video and case-study link, then how to run each locally in one command. |
| Project README | The engagement brief first, then the demo, architecture diagram, eval table, known limits, and a section titled what I would do with a real customer. |
| Demo video | 2–3 minutes each, follows the demo scripts above, voiceover in your voice, no slides. Keep a recorded fallback in case the live demo is down. |
| Case study | 1 to 2 pages: problem, approach, tradeoffs, results with real numbers, failure gallery. Host it as markdown in the repo and optionally on GitHub Pages. |
| Evidence | Commit eval reports and cost logs. Show failures honestly; that reads as judgment, not weakness. |
| Hygiene | No employer names, code or data. Synthetic or public data only. License file. Secrets scan before the first public push. |

The project README in this repo is the foundations version: the brief, how to run the skeleton, and a roadmap. The demo, architecture diagram of a running pipeline, eval table with real numbers, and the "what I would do with a real customer" section belong with M5, once there are results to show. The case-study outline above is the target for that write-up.

## Assumptions and open risks

- Effort figures are the plan author's estimates for one experienced engineer directing coding agents; expect plus or minus 40 percent. None of the targets above are measured yet.
- Texas, California, Maine and the FATURA Zenodo links (projects 1 and 3) could not be fetched by script from the plan author's machine; they are listed because search surfaced them. Open them in a browser before building on them. This repo did not re-check those four links.
- ISO form copyright (project 1): link to regulator-hosted copies, do not redistribute, and keep a short note in the repo.
- Public demo cost and abuse: keep uploads off or sample-only, cap spend, and use recorded-fixture mode for CI. This repo's client refuses live model calls. The daily cap defaults to $0 (`DAILY_SPEND_CAP_USD`), the cross-repo default recorded in [DECISIONS.md](DECISIONS.md). The plan requires a cap and does not name an amount. Nothing in CI spends money.
- Check your employment agreement for any outside-work or IP clause before publishing, even though no day-job code or data is involved.
- Public API terms and limits (Open-Meteo, Socrata, NWS) can change; read each before relying on a scheduled load.

## Link check on 6 Dec 2026

Added when this repo was bootstrapped. A successful response is not a promise that a scheduled full extract will stay within terms or quotas.

| Source | What was requested | Result |
| --- | --- | --- |
| NYC 311 SODA `erm2-nwe9` | `https://data.cityofnewyork.us/resource/erm2-nwe9.json?$limit=1` | HTTP 200, one JSON row (`unique_key`, `created_date`, `complaint_type`, `community_board`, and others). The plan's row count of 368,696 for 1 Nov–5 Dec 2026 was not re-counted. |
| 311 dataset page | The plan's href, which uses a "2010 to Present" slug | Redirects to `.../311-Service-Requests-from-2020-to-Present/erm2-nwe9` and then HTTP 200. The resource id is unchanged. |
| Collisions SODA `h9gi-nx95` | `https://data.cityofnewyork.us/resource/h9gi-nx95.json?$limit=1` | First request HTTP 503 `service-unavailable`. An immediate retry returned HTTP 200 and one collision row. Treat the endpoint as flaky. The dataset page `.../Motor-Vehicle-Collisions-Crashes/h9gi-nx95` returned HTTP 200. |
| Socrata app-token docs | `https://dev.socrata.com/docs/app-tokens.html` | HTTP 200. |
| NWS active alerts | `https://api.weather.gov/alerts/active?area=NY` with a descriptive User-Agent | HTTP 200, GeoJSON `FeatureCollection`. Twelve features at the time of the check. The documentation page returned HTTP 200. |
| Open-Meteo | Docs page, forecast API for latitude 40.71 / longitude -74.01, and the licence page | Docs HTTP 200. Forecast API HTTP 200. The licence page (`https://open-meteo.com/en/licence`) says API data are offered under CC BY 4.0 and asks for attribution next to displayed Open-Meteo data, with a link to `https://open-meteo.com/`. Rate limits were not measured. The server source is described there as AGPL; this project would call the API, not vendor that source. |
| Citi Bike GBFS | `https://gbfs.citibikenyc.com/gbfs/gbfs.json` | HTTP 200, version 1.1, with a `station_status` feed listed among others. |
| GBFS specification | `https://github.com/MobilityData/gbfs` | HTTP 200. |
| MapLibre tile source | Not chosen | The plan says to check the tile provider's usage policy before shipping the map. No tile host is selected yet. |
| Fly.io free allowance | Docs only, no account created | Summarized in [DECISIONS.md](DECISIONS.md). Re-check before deploy. |
| Texas, California, Maine policy PDFs and the FATURA Zenodo record | Not requested | They belong to the other two projects. The plan's "unverified from my box" caveat still stands. |
