
from decimal import Decimal

import pytest
from pydantic import ValidationError

from backend.app.validators.token_price import TokenPriceResponse


TOKEN_ADDRESS = "So11111111111111111111111111111111111111112"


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


def test_valid_token_price_response():
    validated = TokenPriceResponse.model_validate(make_valid_payload())

    assert validated.data.attributes.token_prices[TOKEN_ADDRESS] == Decimal(
        "55.337730583040335096827280208"
    )


def test_rejects_empty_token_prices():
    payload = make_valid_payload()
    payload["data"]["attributes"]["token_prices"] = {}

    with pytest.raises(ValidationError):
        TokenPriceResponse.model_validate(payload)


@pytest.mark.parametrize("price", ["0", "-1", "NaN", "Infinity"])
def test_rejects_invalid_token_prices(price):
    payload = make_valid_payload()
    payload["data"]["attributes"]["token_prices"][TOKEN_ADDRESS] = price

    with pytest.raises(ValidationError):
        TokenPriceResponse.model_validate(payload)


def test_rejects_non_finite_price_change():
    payload = make_valid_payload()
    payload["data"]["attributes"]["h24_price_change_percentage"][
        TOKEN_ADDRESS
    ] = "NaN"

    with pytest.raises(ValidationError):
        TokenPriceResponse.model_validate(payload)


def test_rejects_invalid_response_type():
    payload = make_valid_payload()
    payload["data"]["type"] = "invalid_type"

    with pytest.raises(ValidationError):
        TokenPriceResponse.model_validate(payload)
