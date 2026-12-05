# SignalLedger Architecture

## Overview

SignalLedger separates the dashboard, API layer, external-data services, analysis agents, validators, and local observation storage. The backend coordinates source retrieval and analysis; the frontend presents the resulting reports and historical observations.

## Component flow

```mermaid
flowchart TD
    U[User] --> FE[React + TypeScript Dashboard]
    FE -->|HTTP through Vite proxy| API[FastAPI Application]
    API --> R[Market Data API Router]
    R --> CG[CoinGecko Service]
    R --> DS[DexScreener Service]
    R --> SOL[Solana RPC Service]
    R --> UA[Unified Integrity Agent]
    UA --> CG
    UA --> DS
    UA --> PV[Price Comparison and DEX Verification]
    UA --> FR[Freshness Analysis]
    UA --> VAL[Response Validators]
    UA --> DB[(SQLite Observation Store)]
    R --> HA[Historical Analysis Agent]
    HA --> DB
    R --> AA[AI Analysis Agent]
    AA --> HA
    AA --> OL[Ollama qwen3:8b]
    AA --> GR[Python Guardrails and Evidence Validation]
    GR --> API
    API --> FE
```

## Frontend

The frontend is a React and TypeScript single-page dashboard served by Vite during development. It communicates with the FastAPI backend through the Vite proxy for `/api` and `/health` paths. The dashboard provides navigation for Overview, Market Data, AI Analysis, and Evidence Ledger; token-address input; source price cards; historical chart and filters; integrity findings; evidence; and backend connection status.

The frontend periodically checks backend health and loads stored observations. Historical refresh is a read operation. Running AI analysis is an explicit user action and invokes the backend analysis workflow.

## Backend API

`backend/app/main.py` creates the FastAPI application, registers the market-data router, and exposes root and health endpoints. `backend/app/api/routes.py` defines the versioned market-data endpoints under `/api/v1`.

The API layer maps validation, upstream HTTP, connection, database, and analysis errors to HTTP responses. Pydantic response models validate returned market-data and analysis structures.

## External data services

### CoinGecko

The CoinGecko service retrieves Solana token price data using the configured API key and API base URL. The key is loaded from the root `.env` file through Pydantic Settings and represented as a secret value.

### DexScreener

The DexScreener service retrieves Solana token-pair data. DEX verification evaluates eligible pools and prioritizes the pool with the largest reported USD liquidity. Price orientation is handled when a pair's base/quote direction requires inversion before comparison.

### Solana RPC

The Solana service uses the configured RPC URL for network/account-related checks used by the backend workflow.

## Analysis agents

- **Price comparison / integrity:** evaluates differences between observed source prices. The configured default comparison tolerance is 1.0% where the relevant integrity check applies.
- **DEX verification:** evaluates available pool data and selects a suitable pool for comparison.
- **Freshness analysis:** distinguishes source-provided update time from SignalLedger retrieval time. When a provider does not provide a defensible update timestamp, source freshness is reported as unknown.
- **Unified integrity:** coordinates external source retrieval, validation, comparison, and observation recording.
- **Historical analysis:** reads saved observations and derives price movement, elapsed intervals, and monitoring gaps.
- **AI analysis:** combines the current unified integrity report with historical analysis, then asks the local Ollama model to produce a structured report. Python-side guardrails and evidence validation constrain the final report.

## Persistence

Observations are stored in SQLite under `data/market_observations.db`. The database is local application data and is excluded from version control. Successful unified data retrieval records observations for the available sources. Historical analysis reads the stored records; it cannot infer observations that were never collected.

## AI-analysis sequence

1. The API receives a request to analyze a token.
2. The backend obtains a fresh unified integrity report from the external data services.
3. Successful source retrievals are recorded in SQLite.
4. The historical agent analyzes the requested number of stored observations.
5. The AI analysis agent sends a constrained analysis payload to the local Ollama model.
6. Python-side guardrails validate evidence identifiers and report requirements, and deterministic logic checks the final assessment.
7. The API returns the validated report to the frontend.

## Key interpretation boundaries

- Retrieval time is not the same as the source's market-data update time.
- A missing SignalLedger record indicates an observation/monitoring gap in this database, not proof of an upstream provider outage.
- A discrepancy between providers does not independently prove which provider is correct.
- The product supports data integrity analysis; it does not execute trades or issue buy/sell instructions.
