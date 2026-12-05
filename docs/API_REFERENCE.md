# SignalLedger API Reference

## Base URLs

Local backend: `http://127.0.0.1:8000`

Versioned market-data prefix: `/api/v1`

All endpoints below use HTTP `GET`. The token address is a Solana token mint address.

## System endpoints

### `GET /`

Returns basic application identity and running message.

Example response:

```json
{
  "name": "SignalLedger",
  "version": "0.1.0",
  "message": "SignalLedger API is running."
}
```

### `GET /health`

Returns the API health status.

Example response:

```json
{
  "status": "ok",
  "service": "signalledger-api"
}
```

## Market-data endpoints

### `GET /api/v1/solana/tokens/{token_address}/price`

Retrieves and validates the token price response from CoinGecko.

### `GET /api/v1/solana/tokens/{token_address}/integrity`

Retrieves CoinGecko token-price data and evaluates its integrity using the single-source integrity analysis.

### `GET /api/v1/solana/tokens/{token_address}/unified-integrity`

Runs unified integrity analysis using the configured external market-data services, including cross-source verification and observation recording when the unified retrieval succeeds.

### `GET /api/v1/solana/tokens/{token_address}/historical-analysis`

Analyzes previously stored observations for the token.

| Query parameter | Default | Constraints | Description |
|---|---:|---|---|
| `limit` | `100` | 1–1,000 | Maximum number of recent records to analyze |
| `expected_interval_seconds` | `120` | 1 or greater | Expected observation interval used to identify monitoring gaps |

This endpoint reads the local observation history; it does not fetch new provider prices.

### `GET /api/v1/solana/tokens/{token_address}/observations`

Returns stored observation records in chronological order.

| Query parameter | Default | Constraints | Description |
|---|---:|---|---|
| `limit` | `100` | 1–1,000 | Maximum number of recent records to return |

This endpoint is read-only and does not create new observations.

### `GET /api/v1/solana/tokens/{token_address}/ai-analysis`

Runs the complete analysis workflow: unified source retrieval, historical analysis, and evidence-grounded AI report generation.

| Query parameter | Default | Constraints | Description |
|---|---:|---|---|
| `limit` | `100` | 1–1,000 | Maximum number of recent records used for historical analysis |
| `expected_interval_seconds` | `120` | 1 or greater | Expected observation interval used for historical gap analysis |

This endpoint can add new observations because it first performs unified market-data retrieval. It also depends on the local Ollama service and configured model being available.

## Example token address

Wrapped SOL (WSOL) mint:

```text
So11111111111111111111111111111111111111112
```

Example PowerShell request:

```powershell
$token = "So11111111111111111111111111111111111111112"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/solana/tokens/$token/unified-integrity"
```

Retrieve observations:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/solana/tokens/$token/observations?limit=100"
```

Run AI analysis:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/solana/tokens/$token/ai-analysis?limit=100&expected_interval_seconds=120"
```

## Common error responses

The exact response body depends on the error, but the router maps common failures as follows:

| HTTP status | Meaning in this API |
|---:|---|
| `400` | Invalid token address or invalid analysis input |
| `500` | Stored observation data failed response validation |
| `502` | Upstream API returned an error/invalid response, or AI report generation could not produce a valid report |
| `503` | External service connection or local observation database is unavailable |

These are endpoint-level mappings in the current router; not every endpoint uses every status.

## Interactive documentation

With the backend running, use:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`
