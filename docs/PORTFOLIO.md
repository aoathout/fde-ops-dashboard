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
