# SignalLedger

**SignalLedger** is an evidence-grounded AI agent for auditing Solana token market-data integrity. It compares CoinGecko token-price data with an eligible decentralized-exchange pool quote, checks Solana mint account information, records observations locally, analyzes monitoring history, and produces an explainable integrity report.

**Hackathon track:** Long Tail — AI Agents with CoinGecko Data  
**GitHub repository:** [jes419/SignalLedger](https://github.com/jes419/SignalLedger)

SignalLedger focuses on data quality, source transparency, and traceable evidence. It is not a trading bot: it does not execute transactions, sign wallet actions, or provide buy, sell, or hold recommendations.

## What it does

- Retrieves Solana token-price data from the CoinGecko API.
- Retrieves Solana token-pair data from DexScreener and selects an eligible pool for comparison, prioritizing reported USD liquidity.
- Compares the CoinGecko price with the selected DEX pool price and reports whether the difference exceeds the configured tolerance.
- Checks Solana RPC availability and retrieves and validates token mint account information.
- Records successful unified market-data observations in a local SQLite database.
- Analyzes recorded observations for price changes, collection intervals, and monitoring gaps.
- Uses a local Ollama model (`qwen3:8b`) to interpret validated statuses and produce findings linked to a Python-generated evidence catalog.
- Applies deterministic Python guardrails to validate finding categories, evidence references, narrative restrictions, and the overall assessment.
- Displays current market data, historical comparisons, findings, evidence details, and report limitations in a React dashboard.

## Screenshots

### Dashboard overview

The overview displays the token being analyzed, CoinGecko and DEX prices, the cross-source difference, historical observations, and the integrity assessment.

![SignalLedger dashboard overview](docs/screenshots/dashboard-overview.jpg)

### AI findings and evidence

Each finding shows its category, severity, explanation, and evidence references. Evidence details show the associated value and source.

![SignalLedger AI findings and evidence](docs/screenshots/ai-findings-evidence.jpg)

### Analysis metadata and limitations

The completed report identifies the local AI model, generation time, evidence record count, report scope, and interpretation limitations.

![SignalLedger analysis metadata and limitations](docs/screenshots/analysis-metadata.jpg)

The screenshots are example local-demo captures. Prices, observation counts, timestamps, findings, and assessments can change between runs.

## How CoinGecko API is used

CoinGecko is SignalLedger's primary token market-data source. The backend calls the CoinGecko API using the configured API key and retrieves the requested Solana token price. The response is validated before it is used by the integrity workflow.

The returned CoinGecko price is compared with a selected eligible Solana DEX pool price retrieved from DexScreener. SignalLedger calculates the absolute and percentage difference and compares that result with its configured tolerance. DexScreener is a secondary comparison source; it does not replace CoinGecko as the primary market-data input.

Successful unified retrievals are recorded as source observations in the local SQLite database. The historical-analysis component uses those recorded observations to calculate changes and collection intervals and to identify gaps in SignalLedger's own observation history.

CoinGecko attribution: **Market data provided by [CoinGecko](https://www.coingecko.com/en/api).** CoinGecko source labels are also shown in the dashboard and evidence details. Follow the current [CoinGecko attribution guidance](https://www.coingecko.com/en/api) when redistributing or presenting API data.

## How Solana is used

SignalLedger integrates with the Solana network through Solana JSON-RPC. The backend uses the configured RPC endpoint for network checks and mint-account retrieval, including health and slot checks and account information retrieval.

The mint-account validator checks the returned account data before it is included in the unified integrity report. The resulting evidence can include the RPC context slot, mint decimals, initialization status, and account-validation results.

The default dashboard token is Wrapped SOL (WSOL):

```text
So11111111111111111111111111111111111111112
```

This is a default demonstration mint, not a hard-coded restriction to WSOL. The dashboard accepts a token mint address as input so the user can request analysis for another supported Solana token.

SignalLedger currently performs read-only analysis. It does not connect a signing wallet, submit transactions, or move funds.

## How the AI agent works

1. **Collect:** Retrieve CoinGecko market data, DEX pool data, and Solana mint-account information.
2. **Validate:** Validate external responses and construct a unified integrity report.
3. **Compare:** Calculate cross-source price differences and check them against the configured tolerance.
4. **Record:** Store successful source observations in SQLite.
5. **Analyze history:** Review the stored observations for price changes, collection intervals, and monitoring gaps.
6. **Interpret:** Send status-oriented evidence context to the local `qwen3:8b` model through Ollama.
7. **Enforce guardrails:** Python filters unsupported categories, attaches evidence IDs from its own catalog, validates narrative constraints, and derives the overall assessment deterministically.
8. **Present:** Return the report, findings, evidence details, and limitations to the dashboard.

The model does not determine the final overall assessment or invent evidence references. Python owns evidence construction, evidence mapping, validation, and the final assessment.

## Important interpretation rules

- A cross-source price discrepancy means the observed prices differ beyond the configured tolerance. It does not establish which provider is incorrect.
- A monitoring gap means SignalLedger did not record an observation during an expected interval. It does not prove that an upstream provider stopped publishing data.
- `retrieved_at` is the time SignalLedger retrieved a response; it is not necessarily the provider's market-data update time.
- A pool-creation timestamp is not a market-data freshness timestamp.
- When a provider does not expose a usable source-update timestamp, freshness remains `unknown` rather than being inferred from retrieval time.
- Historical analysis uses observations collected by SignalLedger. It does not reconstruct periods before local collection began.
- Reports depend on external provider availability, API limits, network/RPC availability, local observation history, and the local Ollama service.

## Project structure

```text
SignalLedger/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   ├── api/
│   │   ├── services/
│   │   ├── validators/
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   └── requirements.txt
├── data/
├── docs/
│   ├── screenshots/
│   │   ├── dashboard-overview.jpg
│   │   ├── ai-findings-evidence.jpg
│   │   └── analysis-metadata.jpg
│   ├── API_REFERENCE.md
│   ├── ARCHITECTURE.md
│   ├── DEVELOPMENT.md
│   └── SUBMISSION_CHECKLIST.md
├── frontend/
├── .env.example
├── .gitignore
└── README.md
```

## Technology stack

| Layer | Technology |
|---|---|
| Backend API | Python, FastAPI, Uvicorn, Pydantic Settings |
| Primary market data | CoinGecko API |
| Comparison market data | DexScreener API |
| Solana integration | Solana JSON-RPC |
| Local persistence | SQLite |
| AI analysis | Ollama with `qwen3:8b`; Python validation and guardrails |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Charts and icons | Recharts, Lucide React |
| Backend testing | pytest |
| Frontend quality checks | ESLint, TypeScript, Vite production build |

## Requirements

- Python 3.13 or newer
- Node.js and npm
- A CoinGecko API key compatible with the configured CoinGecko API base URL
- Ollama and the `qwen3:8b` model for local AI analysis
- A Solana RPC endpoint for workflows that use Solana RPC

The development environment used Windows 11, Python 3.14.6, and Node.js 24.

## Configuration

Create a local `.env` file in the repository root. Never commit this file.

The required setting is `COINGECKO_API_KEY`. `SOLANA_RPC_URL` is optional in the settings model but should be configured for workflows that use Solana RPC. `COINGECKO_BASE_URL` is optional and defaults to the CoinGecko Pro API base URL.

```env
COINGECKO_API_KEY=your_coingecko_api_key
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
```

A starter template is included. Copy it only if you do not already have a local `.env` file:

```powershell
Copy-Item .env.example .env
```

Then edit `.env` locally and replace the placeholder with your own key. Never paste API keys into source files, screenshots, issue reports, or public repositories.

## Run the backend

Run these commands from the repository root in PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

If `.venv` already exists, activate it rather than creating it again. The API is served at `http://127.0.0.1:8000`.

Useful backend URLs:

- Health check: `http://127.0.0.1:8000/health`
- Root endpoint: `http://127.0.0.1:8000/`
- Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Run the frontend

Keep the backend terminal running. Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL printed in the terminal. The development environment uses `http://localhost:5173/`. The Vite development proxy forwards `/api` and `/health` requests to the local FastAPI server.

## Enable AI analysis

Install Ollama and make sure its local service is running. Pull the model if it is not already installed:

```powershell
ollama pull qwen3:8b
ollama list
```

The backend's configured Ollama API endpoint is `http://127.0.0.1:11434`.

The dashboard's **Run AI Analysis** action calls the backend AI-analysis endpoint. That endpoint obtains a fresh unified integrity report, analyzes the stored observation history, and then requests an evidence-grounded report from the local model. A successful unified fetch can add new source observations to the local database.

## API endpoints

All market-data endpoints use the `/api/v1` prefix.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/solana/tokens/{token_address}/price` | Retrieve the CoinGecko token price |
| GET | `/api/v1/solana/tokens/{token_address}/integrity` | Analyze CoinGecko price integrity |
| GET | `/api/v1/solana/tokens/{token_address}/unified-integrity` | Run unified source and Solana integrity checks |
| GET | `/api/v1/solana/tokens/{token_address}/historical-analysis` | Analyze stored observations; supports `limit` and `expected_interval_seconds` |
| GET | `/api/v1/solana/tokens/{token_address}/observations` | Retrieve stored observations; supports `limit` |
| GET | `/api/v1/solana/tokens/{token_address}/ai-analysis` | Run unified, historical, and AI analysis |

See [API Reference](docs/API_REFERENCE.md) for query parameters, response models, and error behavior.

## Tests and quality checks

Run backend tests from the repository root with the virtual environment activated:

```powershell
python -m pytest backend/tests -v
```

Run frontend checks from the `frontend` directory:

```powershell
npm run lint
npm run build
```

The production build is written to `frontend/dist/`. Build output is generated and should not be committed unless a submission explicitly requires it.

## Hackathon build scope

SignalLedger is being developed as a new project for the Long Tail AI Agents track. The hackathon build focuses on the integrated workflow: CoinGecko-backed token pricing, Solana mint-account validation, DEX price comparison, local historical observation tracking, and an evidence-grounded local AI analysis agent.

## Security and repository hygiene

- Keep `.env` out of version control. The root `.gitignore` excludes local environment files.
- Keep local SQLite database files out of version control.
- Do not commit `.venv/`, `node_modules/`, frontend build output, caches, or credentials.
- Use your own API key and respect provider rate limits and terms.
- Review `git status` and staged files before every commit or push.

## Scope and limitations

SignalLedger is a data-integrity monitoring and analysis prototype. It depends on external provider availability, API plan limits, network access, local observation history, Solana RPC availability, and the local AI service. Its reports are intended to make source differences, evidence, and uncertainty visible; they do not guarantee the correctness of any external provider's data.

The platform is read-only and does not execute trades or submit Solana transactions.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API_REFERENCE.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Submission Checklist](docs/SUBMISSION_CHECKLIST.md)
