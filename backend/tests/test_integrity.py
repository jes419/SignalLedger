
from decimal import Decimal

import pytest

from backend.app.agents.integrity import analyze_token_price_integrity
from backend.app.validators.token_price import TokenPriceResponse


TOKEN_ADDRESS = "So11111111111111111111111111111111111111112"


def make_token_price_response(
    include_price_change: bool = True,
    token_address: str = TOKEN_ADDRESS,
) -> TokenPriceResponse:
    price_changes = {}

    if include_price_change:
        price_changes[token_address] = "-17.745267698130473"

    return TokenPriceResponse.model_validate(
        {
            "data": {
                "id": "586ec01d-33ec-4672-9173-8b570991860e",
                "type": "simple_token_price",
                "attributes": {
                    "token_prices": {
                        token_address: "55.337730583040335096827280208"
                    },
                    "h24_price_change_percentage": price_changes,
                },
            }
        }
    )


def test_integrity_analysis_returns_complete_report():
    response = make_token_price_response()

    report = analyze_token_price_integrity(
        TOKEN_ADDRESS,
        response,
    )

    assert report.token_address == TOKEN_ADDRESS
    assert report.source == "CoinGecko On-chain API"
    assert report.completeness == "complete"
    assert report.price == Decimal(
        "55.337730583040335096827280208"
    )
    assert report.price_change_24h == Decimal(
        "-17.745267698130473"
    )
    assert all(check.status == "passed" for check in report.checks)
    assert report.analyzed_at.tzinfo is not None


def test_integrity_analysis_detects_missing_price_change():
    response = make_token_price_response(
        include_price_change=False
    )

    report = analyze_token_price_integrity(
        TOKEN_ADDRESS,
        response,
    )

    assert report.completeness == "partial"
    assert report.price_change_24h is None
    assert report.checks[-1].check == "price_change_24h_available"
    assert report.checks[-1].status == "warning"


def test_integrity_analysis_rejects_empty_token_address():
    response = make_token_price_response()

    with pytest.raises(
        ValueError,
        match="Token address cannot be empty.",
    ):
        analyze_token_price_integrity("", response)


def test_integrity_analysis_rejects_missing_token_price():
    response = make_token_price_response(
        token_address="AnotherTokenAddress"
    )

    with pytest.raises(
        ValueError,
        match="Response does not contain the requested token price.",
    ):
        analyze_token_price_integrity(
            TOKEN_ADDRESS,
            response,
        )


def test_integrity_analysis_checks_token_address_match():
    response = make_token_price_response()

    report = analyze_token_price_integrity(
        TOKEN_ADDRESS,
        response,
    )

    address_check = report.checks[0]

    assert address_check.check == "token_address_match"
    assert address_check.status == "passed"
