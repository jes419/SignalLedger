
from typing import Any

import httpx

from backend.app.config import settings


def _rpc_request(
    method: str,
    params: list[Any] | None = None,
) -> Any:
    rpc_url = settings.solana_rpc_url

    if not rpc_url or not rpc_url.strip():
        raise RuntimeError("Solana RPC URL is not configured.")

    response = httpx.post(
        rpc_url,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": method,
            "params": params or [],
        },
        headers={
            "Content-Type": "application/json"
        },
        timeout=20.0,
    )

    response.raise_for_status()

    payload = response.json()

    if not isinstance(payload, dict):
        raise RuntimeError("Invalid Solana RPC response.")

    if payload.get("error") is not None:
        raise RuntimeError(
            f"Solana RPC error: {payload['error']}"
        )

    if "result" not in payload:
        raise RuntimeError("Solana RPC response has no result.")

    return payload["result"]


def get_solana_health() -> str:
    result = _rpc_request("getHealth")

    if not isinstance(result, str):
        raise RuntimeError("Invalid Solana RPC health response.")

    return result


def get_solana_slot() -> int:
    result = _rpc_request("getSlot")

    if isinstance(result, bool) or not isinstance(result, int):
        raise RuntimeError("Invalid Solana RPC slot response.")

    return result


def get_solana_account_info(
    account_address: str,
) -> dict[str, Any]:
    account_address = account_address.strip()

    if not account_address:
        raise ValueError("Account address cannot be empty.")

    result = _rpc_request(
        "getAccountInfo",
        [
            account_address,
            {
                "encoding": "jsonParsed",
                "commitment": "confirmed",
            },
        ],
    )

    if not isinstance(result, dict):
        raise RuntimeError("Invalid account information response.")

    account_info = result.get("value")

    if account_info is None:
        raise ValueError("Solana account was not found.")

    if not isinstance(account_info, dict):
        raise RuntimeError("Invalid Solana account data.")

    return result
