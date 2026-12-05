
import httpx
import pytest

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.app.api import routes
from backend.app.main import app
from backend.app.validators.token_price import TokenPriceResponse


client = TestClient(app)

TOKEN_ADDRESS = "So11111111111111111111111111111111111111112"
ENDPOINT = f"/api/v1/solana/tokens/{TOKEN_ADDRESS}/price"


def make_valid_payload():
    return {
        "data": {
            "id": "586ec01d-33ec-4672-9173-8b570991860e",
            "type": "simple_token_price",
            "attributes": {
                "token_prices": {
                    TOKEN_ADDRESS: "55.337730583040335096827280208"
                },
                "h24_price_change_percentage": {
                    TOKEN_ADDRESS: "-17.745267698130473"
                },
            },
        }
    }


def test_market_data_endpoint_returns_success(monkeypatch):
    validated_response = TokenPriceResponse.model_validate(
        make_valid_payload()
    )

    def mock_get_solana_token_price(token_address):
        return validated_response

    monkeypatch.setattr(
        routes,
        "get_solana_token_price",
        mock_get_solana_token_price,
    )

    response = client.get(ENDPOINT)

    assert response.status_code == 200
    assert response.json()["data"]["type"] == "simple_token_price"
    assert (
        response.json()["data"]["attributes"]["token_prices"][
            TOKEN_ADDRESS
        ]
        == "55.337730583040335096827280208"
    )


def test_market_data_endpoint_handles_value_error(monkeypatch):
    def mock_get_solana_token_price(token_address):
        raise ValueError("Token address cannot be empty.")

    monkeypatch.setattr(
        routes,
        "get_solana_token_price",
        mock_get_solana_token_price,
    )

    response = client.get(ENDPOINT)

    assert response.status_code == 400
    assert response.json()["detail"] == "Token address cannot be empty."


def test_market_data_endpoint_handles_upstream_http_error(monkeypatch):
    def mock_get_solana_token_price(token_address):
        request = httpx.Request(
            "GET",
            "https://pro-api.coingecko.com/api/v3/ping",
        )
        upstream_response = httpx.Response(
            429,
            request=request,
        )
        raise httpx.HTTPStatusError(
            "Too many requests",
            request=request,
            response=upstream_response,
        )

    monkeypatch.setattr(
        routes,
        "get_solana_token_price",
        mock_get_solana_token_price,
    )

    response = client.get(ENDPOINT)

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "CoinGecko API returned HTTP 429."
    )


def test_market_data_endpoint_handles_connection_error(monkeypatch):
    def mock_get_solana_token_price(token_address):
        request = httpx.Request(
            "GET",
            "https://pro-api.coingecko.com/api/v3/ping",
        )
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    monkeypatch.setattr(
        routes,
        "get_solana_token_price",
        mock_get_solana_token_price,
    )

    response = client.get(ENDPOINT)

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Unable to connect to CoinGecko API."
    )


def test_market_data_endpoint_handles_invalid_response(monkeypatch):
    def mock_get_solana_token_price(token_address):
        return TokenPriceResponse.model_validate({})

    monkeypatch.setattr(
        routes,
        "get_solana_token_price",
        mock_get_solana_token_price,
    )

    response = client.get(ENDPOINT)

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "CoinGecko returned an invalid token-price response."
    )
