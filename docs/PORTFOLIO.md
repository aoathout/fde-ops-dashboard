# FDE portfolio

Three self-contained projects for Aaron Oathout's forward-deployed engineer portfolio. Each one is framed as an engagement for a fictional customer: scope the ask, handle messy inputs, ship something a person can check, and write down the tradeoffs. The scoping plan estimated about 35 focused days for all three MVPs, and about 47 with every stretch goal. Those figures are the plan author's estimates, not measurements.

The plan recommended one public monorepo. The work lives in three repositories instead. Shared foundations (Python tooling, CI, a recorded-fixture LLM client, an eval runner) are copied into each repo until there is a reason to extract a shared package. See [DECISIONS.md](DECISIONS.md).

| Project | Fictional customer | What it shows | Repository |
| --- | --- | --- | --- |
| 1. Coverage memo | Marlow Coverage Law, a four-attorney policyholder-side firm | Cited coverage memos: quoted clauses with page checks, endorsement handling, evals | [fde-coverage-memo](https://github.com/aoathout/fde-coverage-memo) |
| 2. Ops dashboard (this repo) | Northgate District Public Works | Multi-source ingest, reconciliation with match scores, replay-tuned alerts | [fde-ops-dashboard](https://github.com/aoathout/fde-ops-dashboard) |
| 3. Invoice intake agent | Cedar Ridge Property Management's AP team | Extraction, deterministic posting rules, human review, audit trail, evals | [fde-invoice-agent](https://github.com/aoathout/fde-invoice-agent) |

Build order in the plan: shared foundations, then the coverage memo (it forces the eval harness), then the invoice agent (it reuses that harness), then this dashboard (least dependent on a model, heaviest on data integration). Swap the dashboard earlier if the audience is a data-integration role.

This repo's engagement brief, sources, architecture, milestones, demo script, and the plan sections that apply to all three are in [PLAN.md](PLAN.md).

## What this repo builds

Northgate District Public Works is the data-integration project. The morning meeting used to be three spreadsheets and a weather app. The demo is one replay, frozen at 16:00 on 16 Jan 2024 for Manhattan community boards 01, 02, and 03.

A reviewer can run it with no network. Committed snapshots hold a small real extract of NYC 311, Manhattan collisions, and the Open-Meteo archive. The National Weather Service active-alerts API cannot serve that day, so the advisory in the snapshot is synthetic and labeled. Citi Bike GBFS has no history for that day, so twelve real lower-Manhattan stations are a later observation, and the page says so. The work-order export, crew roster, and service targets are synthetic, generated from the 311 rows, with the mess the plan asked for: mixed dates, a renamed column, a duplicate id, a row closed before it opened, and a clock time labeled UTC that is not.

The pipeline lands those files, normalizes timestamps to UTC while keeping the source text, and reconciles 311 requests to work orders. A reference number scores 1.0. The same canonical address, type, and time window scores 0.86. A fuzzy address scores 0.74. A reference number whose type was changed is stored and refused. Unmatched rows are their own screen, with the reason. Open work is sorted by hours left on the service target. Breach alerts, a street-light spike, and a feed you can mark stale are the three alert types. Every count on the overview links to the rows. A shift briefing is assembled from those rows. The fixture LLM provider may only echo it, and the echo costs $0 under `DAILY_SPEND_CAP_USD=0`.

On this snapshot the matcher scores precision 1.0000 and recall 0.8462. The two misses are the type conflicts. That is the FDE story: the customer can see the gap, the number is measured against the generator's known links, and the demo still runs when the network does not.
