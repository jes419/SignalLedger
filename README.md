# SignalLedger

**SignalLedger** is a Solana token market-data integrity and verification platform. It compares market-price observations from external sources, records observations locally, evaluates historical monitoring coverage, and produces evidence-grounded AI analysis.

The project is designed for **data integrity and transparency**. It is not a trading bot and does not execute transactions or provide buy/sell recommendations.

## What it does

- Retrieves Solana token price data from CoinGecko.
- Retrieves Solana token-pair data from DexScreener and selects an eligible pool for comparison, prioritizing USD liquidity.
- Compares available source prices and reports discrepancies. A discrepancy signals that sources differ; it does not, by itself, establish which source is correct.
- Records successful unified market-data observations in a local SQLite database.
- Reviews stored observations for historical changes, intervals, and monitoring gaps.
- Uses a local Ollama model (`qwen3:8b`) to produce an evidence-grounded AI report, with Python-side guardrails and validation.
- Displays market data, historical observations, integrity findings, evidence, and AI analysis in a React dashboard.

## Project structure

```text
SignalLedger/
├── backend/
│   ├── app/
│   │   ├── agents/       # Integrity, freshness, DEX, historical, and AI analysis logic
│   │   ├── api/          # FastAPI routes
│   │   ├── services/     # CoinGecko, DexScreener, Solana RPC, SQLite, and Ollama clients
│   │   ├── validators/   # Validated market-data and observation models
│   │   ├── config.py     # Environment-backed settings
│   │   └── main.py       # FastAPI application
│   ├── tests/            # Backend tests
│   └── requirements.txt
├── data/                 # Local SQLite data (not committed)
├── docs/                 # Project documentation
├── frontend/             # React + TypeScript + Vite dashboard
├── .env.example
└── .gitignore
```

See [Architecture](docs/ARCHITECTURE.md) for the component flow and [API Reference](docs/API_REFERENCE.md) for endpoint details.

## Technology stack

| Layer | Technology |
|---|---|
| Backend API | Python, FastAPI, Uvicorn, Pydantic Settings |
| External market data | CoinGecko API, DexScreener API |
| Solana network checks | Solana JSON-RPC |
| Local persistence | SQLite |
| AI analysis | Ollama with `qwen3:8b`; Python validation and guardrails |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Charts and icons | Recharts, Lucide React |
| Testing | pytest, ESLint, TypeScript/Vite production build |

## Requirements

- Windows 11 or another supported operating system
- Python 3.13 or newer (the development environment used Python 3.14.6)
- Node.js and npm (the development environment used Node.js 24)
- A CoinGecko API key compatible with the configured CoinGecko API base URL
- Ollama and the `qwen3:8b` model for the local AI analysis feature
- A Solana RPC URL when using functionality that requires the configured RPC connection

## Configuration

Create a local `.env` file in the project root. Do not commit this file.

```env
COINGECKO_API_KEY=your_coingecko_api_key
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
```

`COINGECKO_API_KEY` is required. The application protects it as a Pydantic `SecretStr` setting. `COINGECKO_BASE_URL` is optional and defaults to `https://pro-api.coingecko.com/api/v3`. `SOLANA_RPC_URL` is optional in the settings model; configure a suitable RPC endpoint for workflows that use Solana RPC.

A starter file is provided at `.env.example`. Copy it only when you do not already have a local `.env`:

```powershell
Copy-Item .env.example .env
```

Then open `.env` locally and replace the placeholder with your own API key. Never paste API keys into source files, screenshots, issue reports, or public repositories.

## Run the backend

Run these commands from the project root in PowerShell:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
python -m uvicorn backend.app.main:app --reload
```

If the virtual environment already exists, activate it rather than creating it again. The API is served at `http://127.0.0.1:8000`.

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

Open the Vite URL printed in the terminal (the development environment uses `http://localhost:5173/`). The Vite development proxy forwards `/api` and `/health` requests to the local FastAPI server.

## Enable AI analysis

The AI analysis feature uses a local Ollama service and the `qwen3:8b` model. Ensure Ollama is installed and running, and that the model is available locally:

```powershell
ollama pull qwen3:8b
```

If Ollama is not already running as a background service, start it using the Ollama application or its supported service command. The configured local API endpoint is `http://127.0.0.1:11434`.

The dashboard's **Run AI Analysis** action calls the backend AI-analysis endpoint. That endpoint obtains a fresh unified integrity report, analyzes the stored observation history, and then requests an evidence-grounded AI report. A successful unified fetch can add new source observations to the local database.

## Tests and quality checks

Run backend tests from the project root with the virtual environment activated:

```powershell
python -m pytest -q
```

Run frontend checks from the `frontend` directory:

```powershell
npm run lint
npm run build
```

The production build is written to `frontend/dist/`. Build output is generated and should not be committed unless a submission explicitly requires it.

## Data and interpretation notes

- Historical analysis uses observations recorded by SignalLedger in its local SQLite database. It does not reconstruct data that was never collected.
- The observations endpoint returns stored records in chronological order.
- A monitoring gap means SignalLedger has no recorded observation for that interval. It does not prove that an upstream provider stopped publishing data.
- `retrieved_at` represents when SignalLedger retrieved a response; it is not necessarily the provider's own market-data update timestamp.
- Do not treat a pool creation timestamp as a market-data freshness timestamp.
- If a provider does not expose a usable source-update timestamp, freshness should remain unknown rather than being inferred from retrieval time.
- A cross-source price difference is a data-quality signal, not proof that one source is erroneous.

## Security and repository hygiene

- Keep `.env` out of version control. The repository `.gitignore` excludes `.env` files.
- Keep local SQLite database files out of version control. The `data/` database patterns are ignored.
- Do not commit `.venv/`, `node_modules/`, frontend build output, caches, or secrets.
- Before pushing, inspect `git status`, check staged files, and verify that `.env` and database files are not tracked.

## Scope and limitations

SignalLedger is an integrity-monitoring and analysis prototype. Its outputs depend on external provider availability, API plan limits, network access, local observation history, RPC availability, and the local AI service. A report should be interpreted with its supporting evidence and source limitations. The platform does not guarantee the correctness of any external data source.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API Reference](docs/API_REFERENCE.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Submission Checklist](docs/SUBMISSION_CHECKLIST.md)
