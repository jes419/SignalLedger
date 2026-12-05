
from typing import Any
from urllib.parse import quote

import httpx


DEXSCREENER_BASE_URL = "https://api.dexscreener.com"


def get_solana_token_pairs(
    token_address: str,
) -> list[dict[str, Any]]:
    token_address = token_address.strip()

    if not token_address:
        raise ValueError("Token address cannot be empty.")

    encoded_address = quote(token_address, safe="")

    url = (
        f"{DEXSCREENER_BASE_URL}"
        f"/token-pairs/v1/solana/{encoded_address}"
    )

    response = httpx.get(
        url,
        headers={
            "Accept": "application/json"
        },
        timeout=20.0,
    )

    response.raise_for_status()

    payload = response.json()

    if not isinstance(payload, list):
        raise RuntimeError(
            "DexScreener returned an invalid token-pairs response."
        )

    if any(not isinstance(pair, dict) for pair in payload):
        raise RuntimeError(
            "DexScreener returned an invalid pool record."
        )

    return payload
