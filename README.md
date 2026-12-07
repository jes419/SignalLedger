# SignalLedger

**SignalLedger** is an evidence-grounded AI agent for auditing Solana token market-data integrity. It evaluates market data from CoinGecko and decentralized-exchange pools, validates Solana token mint information, monitors historical observations, and generates explainable integrity reports with traceable evidence.

**Hackathon track:** Long Tail — AI Agents with CoinGecko Data

**GitHub repository:** https://github.com/jes419/SignalLedger

**Production frontend:** https://signalledger-rouge.vercel.app/

**Production backend:** https://signalledger-api.onrender.com

SignalLedger focuses on data quality, source transparency, historical monitoring, and evidence-based AI analysis. It is not a trading bot. It does not execute transactions, sign wallet actions, or provide buy, sell, or hold recommendations.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Key Features](#key-features)
- [Screenshots](#screenshots)
- [System Architecture](#system-architecture)
- [How SignalLedger Works](#how-signalledger-works)
- [AI Agent Architecture](#ai-agent-architecture)
- [Market Data and Solana Integration](#market-data-and-solana-integration)
- [Database and Persistence](#database-and-persistence)
- [Technology Stack](#technology-stack)
- [Production Deployment](#production-deployment)
- [Requirements](#requirements)
- [Local Development Setup](#local-development-setup)
- [Environment Configuration](#environment-configuration)
- [Running the Application](#running-the-application)
- [API Endpoints](#api-endpoints)
- [Testing and Quality Checks](#testing-and-quality-checks)
- [Security and Data Integrity](#security-and-data-integrity)
- [Scope and Limitations](#scope-and-limitations)
- [Project Structure](#project-structure)
- [Future Development](#future-development)
- [Acknowledgments](#acknowledgments)

---

## Project Overview

Solana token market data can come from different providers and liquidity pools. Differences between sources, unavailable data, collection gaps, and incomplete evidence can make it difficult to assess the reliability of an observation.

SignalLedger addresses this problem by combining external market-data collection, deterministic validation, historical monitoring, and AI-assisted interpretation.

The platform collects market data, compares independent sources, validates Solana mint-account information, records observations, and produces reports that explain what was observed and what remains uncertain.

Its core design principle is:

**Python validates the evidence. The AI explains the evidence.**

The AI model does not independently determine the final integrity assessment or create authoritative evidence references. Python constructs the evidence catalog, validates the AI-generated content, applies guardrails, and determines the final assessment.

---

## Key Features

### 1. CoinGecko Market Data

- Uses CoinGecko as the primary market-data source.
- Retrieves token-price information through the configured CoinGecko API.
- Validates responses before using them in the integrity workflow.
- Preserves CoinGecko as the primary reference for cross-source comparison.

### 2. DEX Price Comparison

- Retrieves Solana token-pair information from DexScreener.
- Selects an eligible decentralized-exchange pool for comparison.
- Prioritizes reported USD liquidity when selecting among eligible pools.
- Compares the selected pool price against the CoinGecko price.
- Calculates absolute and percentage price differences.
- Evaluates the difference against the configured tolerance.

A discrepancy indicates that two observed sources differ beyond the configured threshold. It does not automatically establish which source is incorrect.

### 3. Solana Mint Validation

- Connects to Solana through JSON-RPC.
- Checks RPC availability and network context.
- Retrieves token mint-account information.
- Validates the returned account data.
- Includes relevant mint information in the integrity evidence.

### 4. Historical Observation Monitoring

- Records successful unified market-data observations.
- Supports SQLite for local development.
- Supports PostgreSQL for production persistence.
- Analyzes recorded observations for price changes and collection intervals.
- Identifies monitoring gaps in SignalLedger's observation history.

### 5. Evidence-Grounded AI Analysis

- Uses a configurable AI provider.
- Uses Groq with `openai/gpt-oss-20b` in the production environment.
- Supports local Ollama with `qwen3:8b` for development.
- Retains optional Gemini provider support.
- Generates structured findings from validated evidence.
- Applies Python guardrails to prevent unsupported findings and evidence references.
- Includes report limitations and evidence details.

### 6. Interactive Dashboard

- Displays the analyzed token.
- Shows CoinGecko and DEX prices.
- Displays cross-source price differences.
- Presents historical market observations.
- Shows integrity findings and severity.
- Displays evidence details and report limitations.
- Identifies the configured AI model in the analysis report.

---

## Screenshots

### Dashboard Overview

The dashboard displays the token being analyzed, market-data sources, cross-source price comparison, historical observations, and the integrity assessment.

![SignalLedger dashboard overview](docs/screenshots/dashboard-overview.jpg)

### AI Findings and Evidence

Each finding includes its category, severity, explanation, and evidence references. Evidence details provide the associated values and sources.

![SignalLedger AI findings and evidence](docs/screenshots/ai-findings-evidence.jpg)

### Analysis Metadata and Limitations

The completed report includes the AI model, generation time, evidence information, report scope, and interpretation limitations.

![SignalLedger analysis metadata and limitations](docs/screenshots/analysis-metadata.jpg)

The screenshots are example captures. Prices, timestamps, observation counts, findings, and assessments can change between runs.

---

## System Architecture

SignalLedger uses a frontend, backend API, external data providers, an AI provider, and a persistent database.

```text
                       USER
                        |
                        v
              React + TypeScript
                  Vercel
                        |
                        v
                FastAPI Backend
                    Render
                        |
          +-------------+-------------+
          |             |             |
          v             v             v
      CoinGecko     DexScreener   Solana RPC
      Primary       DEX Data      Mint Data
          |             |             |
          +-------------+-------------+
                        |
                        v
               Validation Layer
                        |
                        v
              Unified Integrity Report
                        |
             +----------+----------+
             |                     |
             v                     v
       Historical Analysis    Evidence Catalog
             |                     |
             +----------+----------+
                        |
                        v
                  AI Provider
                        |
              +---------+---------+
              |                   |
              v                   v
             Groq               Ollama
       Production AI         Local AI
              |                   |
              +---------+---------+
                        |
                        v
                Python Guardrails
                        |
                        v
              Validated AI Report
                        |
                        v
                 Database Layer
                        |
                +-------+-------+
                |               |
                v               v
             PostgreSQL       SQLite
              Production      Local
                        |
                        v
                 React Dashboard
```

### Architecture Responsibilities

| Component | Responsibility |
|---|---|
| React frontend | Dashboard, user interaction, charts, and report presentation |
| FastAPI backend | API endpoints and application orchestration |
| CoinGecko integration | Primary token market-data retrieval |
| DexScreener integration | DEX pool discovery and price comparison |
| Solana RPC integration | Network and mint-account validation |
| Historical analysis | Observation history, collection intervals, and monitoring gaps |
| Evidence catalog | Structured and traceable evidence construction |
| AI provider | Evidence-based narrative interpretation |
| Python guardrails | Content validation, evidence mapping, and assessment enforcement |
| PostgreSQL | Production observation persistence |
| SQLite | Local development persistence |

---

## How SignalLedger Works

The application follows an integrated workflow.

### Step 1 — Collect

The backend retrieves:

- CoinGecko token market data.
- DexScreener token-pair and pool information.
- Solana network and mint-account information.

Each external response is processed and validated before being used.

### Step 2 — Validate

The backend validates external response structures and constructs a unified integrity report.

Validation considers source availability, response completeness, price information, selected pool eligibility, and mint-account information.

### Step 3 — Compare

SignalLedger compares the CoinGecko price against the selected DEX pool price.

It calculates the absolute and percentage difference and evaluates the result against the configured tolerance.

### Step 4 — Record

Successful unified market-data retrievals are recorded in the configured database.

Production uses PostgreSQL. Local development can use SQLite.

### Step 5 — Analyze Historical Observations

The historical-analysis component reviews previously recorded observations.

It evaluates:

- Recorded price changes.
- Collection intervals.
- Expected observation intervals.
- Monitoring gaps.
- Available historical evidence.

Historical findings are limited to the observations SignalLedger has actually collected.

### Step 6 — Construct Evidence

Python builds a structured evidence catalog from validated market-data and historical-analysis results.

Evidence references are generated and managed by the application rather than being trusted from the AI model.

### Step 7 — Interpret with AI

The configured AI provider receives evidence-oriented context and generates structured narrative content.

Production configuration:

```text
AI_PROVIDER=groq
GROQ_MODEL=openai/gpt-oss-20b
```

Local development configuration:

```text
AI_PROVIDER=ollama
OLLAMA_MODEL=qwen3:8b
```

### Step 8 — Enforce Guardrails

Python validates the generated report.

The application checks:

- Finding categories.
- Finding severity.
- Evidence references.
- Narrative restrictions.
- Unsupported conclusions.
- Report structure.
- Limitations.

Unsupported findings and invalid evidence references are filtered or rejected by the validation workflow.

### Step 9 — Present

The validated report is returned to the frontend.

The dashboard displays the summary, findings, severity, evidence details, configured model name, and limitations.

---

## AI Agent Architecture

SignalLedger separates AI narrative generation from deterministic application logic.

This separation is important because an AI-generated statement should not automatically be treated as verified market-data evidence.

### Production AI Provider

The production environment uses Groq with the following model identifier:

```text
openai/gpt-oss-20b
```

The backend sends requests through the OpenAI-compatible Groq API.

The provider is selected through backend configuration:

```env
AI_PROVIDER=groq
GROQ_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=your_groq_api_key
```

### Local Development AI Provider

Local development can use Ollama:

```env
AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:8b
```

To install the local model:

```powershell
ollama pull qwen3:8b
ollama list
```

### Optional Gemini Provider

The backend also retains Gemini provider support.

Example configuration:

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_available_gemini_model
```

The configured provider and model determine the model metadata included in the generated report.

### AI and Python Responsibilities

| AI Model | Python Application |
|---|---|
| Interprets validated evidence context | Collects and validates external responses |
| Generates summaries | Constructs the evidence catalog |
| Generates structured findings | Validates finding categories and severity |
| Explains potential data-quality concerns | Verifies evidence references |
| Identifies stated limitations | Applies narrative guardrails |
| Produces AI-assisted analysis | Determines the final integrity assessment |

The model does not independently determine the final overall assessment or create authoritative evidence references.

---

## Market Data and Solana Integration

### CoinGecko

CoinGecko is SignalLedger's primary token market-data source.

The backend uses the configured CoinGecko API key and API base URL.

Returned market data is validated before being included in the integrity workflow.

Attribution:

**Market data provided by [CoinGecko](https://www.coingecko.com/en/api).**

Follow the current CoinGecko attribution guidance when redistributing or presenting API data.

### DexScreener

DexScreener provides secondary DEX pool and token-pair information.

SignalLedger uses eligible pool information to compare the reported DEX price against the primary CoinGecko price.

The DEX comparison does not replace CoinGecko as the primary market-data source.

### Solana JSON-RPC

SignalLedger integrates with the Solana network through JSON-RPC.

The backend uses a configured RPC endpoint for network checks and mint-account retrieval.

Relevant validation context can include:

- RPC response and network availability.
- Context slot.
- Mint decimals.
- Initialization status.
- Mint-account validation results.

### Default Demonstration Token

The default dashboard token is Wrapped SOL (WSOL):

```text
So11111111111111111111111111111111111111112
```

This is a demonstration default, not a restriction to WSOL. The dashboard accepts another supported Solana token mint address.

SignalLedger performs read-only analysis. It does not connect to a signing wallet or submit Solana transactions.

---

## Database and Persistence

SignalLedger supports two database backends.

### Production — Neon PostgreSQL

The deployed backend uses PostgreSQL hosted through Neon.

PostgreSQL provides persistent storage for market-data observations collected by the production service.

Production database settings:

```env
DATABASE_BACKEND=postgresql
DATABASE_URL=your_neon_postgresql_connection_string
```

The database connection string must remain private and must never be committed to GitHub.

### Local Development — SQLite

SQLite is supported for local development and testing.

Default local configuration:

```env
DATABASE_BACKEND=sqlite
```

SQLite allows developers to run the application without configuring a separate database server.

### Persistence Responsibilities

The database stores market-data observations used by historical analysis.

Historical analysis uses observations recorded by SignalLedger. It does not reconstruct periods before observation collection began.

---

## Technology Stack

| Layer | Technology |
|---|---|
| Backend language | Python |
| Backend API | FastAPI |
| API server | Uvicorn |
| Data validation | Pydantic |
| Settings management | Pydantic Settings |
| Primary market data | CoinGecko API |
| DEX comparison data | DexScreener API |
| Blockchain integration | Solana JSON-RPC |
| Production AI provider | Groq |
| Production AI model | `openai/gpt-oss-20b` |
| Local AI runtime | Ollama |
| Local AI model | `qwen3:8b` |
| Optional AI provider | Gemini |
| Production database | Neon PostgreSQL |
| Local database | SQLite |
| Frontend | React |
| Frontend language | TypeScript |
| Frontend build tool | Vite |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Icons | Lucide React |
| Backend testing | pytest |
| Frontend checks | ESLint, TypeScript, Vite |
| Backend hosting | Render |
| Frontend hosting | Vercel |

---

## Production Deployment

SignalLedger uses separate frontend and backend deployments.

### Frontend — Vercel

The React application is deployed through Vercel.

Production URL:

https://signalledger-rouge.vercel.app/

The frontend communicates with the deployed FastAPI backend using the configured API base URL.

Frontend environment variable:

```env
VITE_API_BASE_URL=https://signalledger-api.onrender.com
```

### Backend — Render

The FastAPI backend is deployed through Render.

Production backend URL:

https://signalledger-api.onrender.com

The backend uses environment variables for API credentials, AI provider configuration, database connection, and Solana RPC access.

### Database — Neon

Neon PostgreSQL provides production database persistence.

The backend connects using the `DATABASE_URL` environment variable.

### Production Environment Configuration

The following environment variables are configured in the hosting environment:

```env
COINGECKO_API_KEY=your_coingecko_api_key

SOLANA_RPC_URL=https://api.mainnet-beta.solana.com

DATABASE_BACKEND=postgresql
DATABASE_URL=your_neon_postgresql_connection_string

AI_PROVIDER=groq
GROQ_MODEL=openai/gpt-oss-20b
GROQ_API_KEY=your_groq_api_key

FRONTEND_ORIGINS=https://signalledger-rouge.vercel.app
```

These values are configuration examples. Actual credentials and connection strings must be entered privately in the hosting provider's environment settings.

Never commit secrets to the repository.

---

## Requirements

For local development:

- Windows, macOS, or Linux.
- Python 3.13 or newer.
- Node.js and npm.
- Git.
- A CoinGecko API key.
- A Solana RPC endpoint for workflows requiring Solana RPC.
- An available AI provider.

For local Ollama development:

- Ollama.
- The `qwen3:8b` model.
- Sufficient local memory and compute resources.

For Groq development or production:

- A Groq API key.
- An available Groq model configured through `GROQ_MODEL`.

For Gemini:

- A Gemini API key.
- A model available to the configured API account.

A local PostgreSQL installation is not required when using SQLite for local development.

---

## Local Development Setup

### 1. Clone the Repository

```powershell
git clone https://github.com/jes419/SignalLedger.git
cd SignalLedger
```

### 2. Create a Python Virtual Environment

```powershell
py -3 -m venv .venv
```

Activate the environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

### 3. Install Backend Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

### 4. Configure Environment Variables

Create a local `.env` file:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and configure the required API credentials and local development settings.

Do not overwrite an existing `.env` file containing your private configuration.

### 5. Install Frontend Dependencies

```powershell
cd frontend
npm install
```

### 6. Start the Backend

Return to the repository root:

```powershell
cd ..
```

Start FastAPI:

```powershell
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

The backend is available at:

```text
http://127.0.0.1:8000
```

### 7. Start the Frontend

Open another PowerShell terminal:

```powershell
cd frontend
npm run dev
```

Open the Vite development URL printed in the terminal.

The local development frontend uses the Vite proxy to forward backend API requests.

---

## Environment Configuration

SignalLedger uses environment variables to separate credentials, provider settings, and deployment configuration from application source code.

### Local Development Example

A local `.env` configuration can use SQLite and Ollama:

```env
COINGECKO_API_KEY=your_coingecko_api_key
COINGECKO_BASE_URL=https://pro-api.coingecko.com/api/v3

SOLANA_RPC_URL=https://api.mainnet-beta.solana.com

DATABASE_BACKEND=sqlite

AI_PROVIDER=ollama
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen3:8b
```

### Production Example

The production environment uses PostgreSQL and Groq:

```env
COINGECKO_API_KEY=your_coingecko_api_key
COINGECKO_BASE_URL=https://pro-api.coingecko.com/api/v3

SOLANA_RPC_URL=https://api.mainnet-beta.solana.com

DATABASE_BACKEND=postgresql
DATABASE_URL=your_neon_postgresql_connection_string

AI_PROVIDER=groq
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-20b

FRONTEND_ORIGINS=https://signalledger-rouge.vercel.app
```

### Optional Gemini Configuration

```env
AI_PROVIDER=gemini
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_available_gemini_model
```

Do not expose API keys, database credentials, or private environment values in screenshots, source files, logs, or public repositories.

---

## Running the Application

### Backend

Start FastAPI from the repository root:

```powershell
python -m uvicorn backend.app.main:app --reload --host 127.0.0.1 --port 8000
```

Useful backend URLs:

| Endpoint | Description |
|---|---|
| `http://127.0.0.1:8000/` | API root |
| `http://127.0.0.1:8000/health` | Health check |
| `http://127.0.0.1:8000/docs` | Interactive API documentation |
| `http://127.0.0.1:8000/redoc` | ReDoc documentation |

### Frontend

From the `frontend` directory:

```powershell
npm run dev
```

Production build:

```powershell
npm run build
```

---

## API Endpoints

Market-data endpoints use the `/api/v1` prefix.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/solana/tokens/{token_address}/price` | Retrieve CoinGecko token price |
| GET | `/api/v1/solana/tokens/{token_address}/integrity` | Evaluate CoinGecko price integrity |
| GET | `/api/v1/solana/tokens/{token_address}/unified-integrity` | Run unified market-data and Solana integrity checks |
| GET | `/api/v1/solana/tokens/{token_address}/historical-analysis` | Analyze recorded observations |
| GET | `/api/v1/solana/tokens/{token_address}/observations` | Retrieve recorded observations |
| GET | `/api/v1/solana/tokens/{token_address}/ai-analysis` | Run unified, historical, and AI analysis |

Historical analysis supports query parameters such as `limit` and `expected_interval_seconds`.

Observation retrieval supports `limit`.

Refer to the API documentation and generated OpenAPI schema for the current request and response structures.

---

## Testing and Quality Checks

### Backend Tests

Run the complete backend test suite from the repository root:

```powershell
python -m pytest backend/tests -q
```

Verbose output:

```powershell
python -m pytest backend/tests -v
```

### Frontend Lint

From the `frontend` directory:

```powershell
npm run lint
```

### Frontend Production Build

```powershell
npm run build
```

The production build is written to:

```text
frontend/dist/
```

Generated build files should not be committed unless explicitly required by the deployment or submission process.

---

## Security and Data Integrity

SignalLedger follows a read-only architecture.

- It does not submit blockchain transactions.
- It does not sign wallet actions.
- It does not transfer tokens or funds.
- It does not make buy, sell, or hold recommendations.
- It does not treat AI-generated text as authoritative external evidence.
- It validates external responses before incorporating them into reports.
- It constructs evidence references through application logic.
- It applies deterministic guardrails to AI-generated content.
- It keeps API keys and database credentials outside tracked source files.

### Evidence Interpretation Rules

- A cross-source price discrepancy means the observed prices differ beyond the configured tolerance. It does not establish which provider is incorrect.
- A monitoring gap means SignalLedger did not record an observation during an expected interval. It does not prove that an upstream provider stopped publishing data.
- `retrieved_at` is the time SignalLedger retrieved a response. It is not necessarily the provider's market-data update time.
- A pool-creation timestamp is not a market-data freshness timestamp.
- When a provider does not expose a usable source-update timestamp, freshness remains `unknown` rather than being inferred from retrieval time.
- Historical analysis uses observations collected by SignalLedger. It does not reconstruct periods before collection began.
- AI-generated findings are subject to Python validation and evidence guardrails.

---

## Scope and Limitations

SignalLedger is a data-integrity monitoring and analysis prototype.

Its outputs depend on:

- CoinGecko API availability and rate limits.
- DexScreener data availability.
- Eligible DEX pool availability.
- Solana RPC availability and response quality.
- Database connectivity and recorded observation history.
- AI provider availability and request limits.
- Correct environment configuration.
- The quality and completeness of the available evidence.

A successful API response does not guarantee that all upstream market information is complete or current.

A missing DEX comparison does not automatically mean that the token or market is invalid. It means that a usable comparison was not available under the application's eligibility rules.

AI analysis is intended to explain validated evidence and uncertainty. It is not a substitute for independent verification of external market data.

The platform is read-only and does not execute trades or submit Solana transactions.

---

## Project Structure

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

---

## Future Development

Potential improvements include:

- Expanded historical market-data analysis.
- Additional market-data source integrations.
- More robust source freshness validation when provider timestamps are available.
- Expanded Solana mint and account validation.
- Improved automated data-quality monitoring.
- Additional AI evaluation and guardrail tests.
- More comprehensive API and deployment monitoring.

These are future development areas and are not claims of currently implemented functionality.

---

## Acknowledgments

SignalLedger is built around the following services and technologies:

- [CoinGecko API](https://www.coingecko.com/en/api) — primary market-data source.
- [DexScreener](https://dexscreener.com/) — decentralized-exchange comparison data.
- [Solana](https://solana.com/) — blockchain network and JSON-RPC integration.
- [Groq](https://groq.com/) — production AI inference provider.
- [Ollama](https://ollama.com/) — local AI model runtime.
- [Google Gemini](https://ai.google.dev/) — optional AI provider.
- [Neon](https://neon.tech/) — PostgreSQL database hosting.
- [Render](https://render.com/) — backend hosting.
- [Vercel](https://vercel.com/) — frontend hosting.

---

## License

This project is licensed under the MIT License.

See the `LICENSE` file for details.

---

**SignalLedger — Evidence First. AI-Assisted. Integrity Focused.**
