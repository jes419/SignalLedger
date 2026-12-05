# SignalLedger Development Guide

## Local environment

The development setup used Windows 11, Python 3.14.6, Node.js 24, and npm 11. Use a Python version supported by the installed dependencies and a Node.js release compatible with the frontend toolchain.

## Backend setup

From the project root:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend\requirements.txt
```

Create `.env` in the project root with a valid `COINGECKO_API_KEY`. `SOLANA_RPC_URL` can be configured for the Solana RPC features. Do not place secrets in Python source files.

Start the API:

```powershell
python -m uvicorn backend.app.main:app --reload
```

Run backend tests:

```powershell
python -m pytest -q
```

## Frontend setup

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

The Vite development server uses the proxy settings in `frontend/vite.config.ts` for `/api` and `/health` requests to `http://127.0.0.1:8000`.

Run frontend checks:

```powershell
npm run lint
npm run build
```

The production bundle is generated in `frontend/dist/`.

## Local AI service

SignalLedger's AI report generation uses Ollama with the `qwen3:8b` model at the local API endpoint `http://127.0.0.1:11434`.

Check that Ollama is running and that the model is installed:

```powershell
ollama list
```

Install the model if it is not present:

```powershell
ollama pull qwen3:8b
```

The AI-analysis endpoint requires this local service. Basic price, integrity, and history endpoints should be tested separately from the AI workflow when diagnosing issues.

## Suggested local verification sequence

1. Confirm `.env` exists and contains a valid CoinGecko API key.
2. Start the backend and call `GET /health`.
3. Open `/docs` and inspect the registered routes.
4. Call the WSOL price endpoint.
5. Call unified integrity and confirm successful observations are written.
6. Call the observations endpoint and verify chronological records.
7. Call historical analysis and inspect its interval/gap interpretation.
8. Start the frontend and verify the dashboard loads backend health and history.
9. Start/verify Ollama and run AI analysis.
10. Run backend tests, frontend lint, and frontend production build.

## Debugging notes

- `COINGECKO_API_KEY` is required by the settings model. Check the project-root `.env` file if application startup reports a missing setting.
- A CoinGecko HTTP error can indicate an invalid key, unsupported plan/endpoint access, quota limits, or an upstream issue.
- A source connection error may indicate network access, provider availability, or an incorrect service URL.
- An empty history is possible before successful unified observations have been recorded.
- A successful history refresh does not fetch new prices; it reads records already stored in SQLite.
- AI-analysis failures should be checked against Ollama service availability, model availability, and the backend logs.
- Do not interpret the SQLite observation count as the total number of market events that occurred; it is only the count of records collected by this project.

## Repository hygiene

Before committing changes:

```powershell
git status --short
git check-ignore .env
git check-ignore data\market_observations.db
```

Check the staged file list before committing:

```powershell
git diff --cached --name-only
```

Never stage `.env`, local SQLite files, `.venv/`, `node_modules/`, caches, or generated build folders.
