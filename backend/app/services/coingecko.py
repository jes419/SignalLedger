
from typing import Any
from urllib.parse import quote

import httpx

from backend.app.config import settings
from backend.app.validators.token_price import TokenPriceResponse


def _get_headers() -> dict[str, str]:
    return {
        "x-cg-pro-api-key": (
            settings.coingecko_api_key.get_secret_value()
        )
    }


def _get(
    endpoint: str,
    params: dict[str, str] | None = None,
) -> dict[str, Any]:
    base_url = settings.coingecko_base_url.rstrip("/")
    url = f"{base_url}/{endpoint.lstrip('/')}"

    response = httpx.get(
        url,
        headers=_get_headers(),
        params=params,
        timeout=20.0,
    )

    response.raise_for_status()

    return response.json()


def ping_coingecko() -> dict[str, Any]:
    return _get("ping")


def get_solana_token_price(
    token_address: str,
) -> TokenPriceResponse:
    token_address = token_address.strip()

    if not token_address:
        raise ValueError("Token address cannot be empty.")

    encoded_address = quote(token_address, safe="")

    raw_response = _get(
        f"onchain/simple/networks/solana/token_price/{encoded_address}",
        params={
            "include_24hr_price_change": "true"
        },
    )

    validated_response = TokenPriceResponse.model_validate(
        raw_response
    )

    if token_address not in validated_response.data.attributes.token_prices:
        raise ValueError(
            "CoinGecko response does not contain the requested token address."
        )

    return validated_response
