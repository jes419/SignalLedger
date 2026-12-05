# SignalLedger Submission Checklist

Use this checklist before packaging or submitting the project. Confirm the current hackathon instructions and submission fields on the official platform; this document does not replace those rules.

## Product and demo

- [ ] Explain the problem: market-data sources can report different values and may expose limited freshness metadata.
- [ ] Explain the solution: source comparison, validated observations, historical monitoring analysis, and evidence-grounded AI reporting.
- [ ] Demonstrate the dashboard with a real Solana token mint address.
- [ ] Show CoinGecko and DexScreener values, the comparison result, and the integrity findings.
- [ ] Show the historical chart and explain that it displays SignalLedger-recorded observations.
- [ ] Run AI analysis and show the generated findings alongside supporting evidence.
- [ ] Explain the limits: a discrepancy does not prove which source is wrong; retrieval time is not source update time; a monitoring gap is not proof of provider downtime.
- [ ] State clearly that SignalLedger is not a trading bot and does not execute swaps or issue buy/sell recommendations.

## Technical verification

- [ ] Backend starts successfully.
- [ ] `GET /health` returns an `ok` status.
- [ ] Swagger UI loads at `/docs`.
- [ ] Required market-data endpoints return expected results for the demo token.
- [ ] Local SQLite observations are created and can be retrieved chronologically.
- [ ] Historical analysis runs on saved observations.
- [ ] Ollama and `qwen3:8b` are available for the AI-analysis demo.
- [ ] Backend tests pass.
- [ ] Frontend lint passes.
- [ ] Frontend production build passes.

## Submission assets

- [ ] Final README explains the problem, solution, architecture, setup, and limitations.
- [ ] Architecture and API documentation are included.
- [ ] Demo video or walkthrough is recorded, if required by the event.
- [ ] Screenshots show the working application without exposing API keys or private data.
- [ ] Repository URL is correct and accessible to reviewers.
- [ ] Any required deployment/demo URL is reachable and tested from a separate browser/session.
- [ ] Submission text accurately describes implemented functionality and does not claim unimplemented features.
- [ ] Official track/category, deadline, eligibility, and submission fields are checked against the live event page.

## Final Git security review

- [ ] `.env` is not tracked or staged.
- [ ] No API keys, RPC credentials, access tokens, or private endpoints are committed.
- [ ] Local SQLite database files are not tracked or staged.
- [ ] `.venv/`, `node_modules/`, caches, and generated build output are excluded unless explicitly required.
- [ ] `git status --short` and `git diff --cached --name-only` have been reviewed.
