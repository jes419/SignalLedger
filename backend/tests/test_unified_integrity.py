
import sqlite3
from decimal import Decimal

import httpx
import pytest

from backend.app.agents import unified_integrity
from backend.app.agents.unified_integrity import analyze_unified_integrity
from backend.app.validators.token_price import TokenPriceResponse


TOKEN_ADDRESS = "So11111111111111111111111111111111111111112"
TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
USDC_ADDRESS = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGkGZwyTDt1v"


def make_market_response(
    include_price_change=True,
    token_address=TOKEN_ADDRESS,
):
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


def make_solana_response(is_initialized=True):
    return {
        "context": {
            "slot": 477689594,
        },
        "value": {
            "owner": TOKEN_PROGRAM,
            "data": {
                "parsed": {
                    "type": "mint",
                    "info": {
                        "decimals": 9,
                        "supply": "0",
                        "isInitialized": is_initialized,
                    },
                }
            },
        },
    }


def make_dex_pair(
    price_usd="57.51",
    liquidity_usd="13789447.76",
):
    return {
        "chainId": "solana",
        "dexId": "orca",
        "pairAddress": "Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE",
        "priceUsd": price_usd,
        "baseToken": {
            "address": TOKEN_ADDRESS,
            "name": "Wrapped SOL",
            "symbol": "SOL",
        },
        "quoteToken": {
            "address": USDC_ADDRESS,
            "name": "USD Coin",
            "symbol": "USDC",
        },
        "liquidity": {
            "usd": liquidity_usd,
        },
    }


def mock_data_sources(
    monkeypatch,
    market_response=None,
    solana_response=None,
    dex_pairs=None,
):
    if market_response is None:
        market_response = make_market_response()

    if solana_response is None:
        solana_response = make_solana_response()

    if dex_pairs is None:
        dex_pairs = [make_dex_pair()]

    recorded_observations = []

    def mock_record_market_observation(**kwargs):
        recorded_observations.append(kwargs)
        return len(recorded_observations)

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_token_price",
        lambda token_address: market_response,
    )

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_account_info",
        lambda account_address: solana_response,
    )

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_token_pairs",
        lambda token_address: dex_pairs,
    )

    monkeypatch.setattr(
        unified_integrity,
        "record_market_observation",
        mock_record_market_observation,
    )

    return recorded_observations


def get_check(report, check_name):
    return next(
        check
        for check in report.checks
        if check.check == check_name
    )


def test_unified_integrity_returns_complete_report(monkeypatch):
    recorded = mock_data_sources(monkeypatch)

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.token_address == TOKEN_ADDRESS
    assert report.completeness == "complete"

    assert report.market_data.price == Decimal(
        "55.337730583040335096827280208"
    )
    assert report.market_data.price_change_24h == Decimal(
        "-17.745267698130473"
    )

    assert report.solana_mint.context_slot == 477689594
    assert report.solana_mint.decimals == 9
    assert report.solana_mint.supply == "0"
    assert report.solana_mint.is_initialized is True

    assert report.market_data_freshness.status == "unknown"
    assert report.dex_data_freshness.status == "unknown"

    assert report.market_observation_id == 1
    assert report.dex_observation_id == 2

    assert report.dex_evidence is not None
    assert report.dex_evidence.source == "DexScreener"
    assert report.dex_evidence.dex_id == "orca"
    assert report.dex_evidence.price_usd == Decimal("57.51")

    assert report.price_comparison is not None
    assert report.price_verification_status == "discrepancy"
    assert report.price_comparison.status == "discrepancy"
    assert report.price_comparison.difference_percentage > Decimal("1.0")

    assert len(recorded) == 2

    assert recorded[0]["source"] == "CoinGecko On-chain API"
    assert recorded[0]["price_usd"] == Decimal(
        "55.337730583040335096827280208"
    )

    assert recorded[1]["source"] == "DexScreener"
    assert recorded[1]["price_usd"] == Decimal("57.51")
    assert recorded[1]["dex_id"] == "orca"
    assert recorded[1]["quote_symbol"] == "USDC"

    assert get_check(
        report,
        "coingecko_observation_recorded",
    ).status == "passed"

    assert get_check(
        report,
        "dex_observation_recorded",
    ).status == "passed"

    assert get_check(
        report,
        "coingecko_data_freshness",
    ).status == "not_performed"

    assert report.generated_at.tzinfo is not None


def test_unified_integrity_detects_price_within_tolerance(monkeypatch):
    mock_data_sources(
        monkeypatch,
        dex_pairs=[
            make_dex_pair(
                price_usd="55.50",
                liquidity_usd="1000000",
            )
        ],
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.price_verification_status == "within_tolerance"
    assert report.price_comparison is not None
    assert report.price_comparison.difference_percentage <= Decimal("1.0")

    verification_check = get_check(
        report,
        "cross_source_price_verification",
    )

    assert verification_check.status == "passed"


def test_unified_integrity_detects_missing_price_change(monkeypatch):
    mock_data_sources(
        monkeypatch,
        market_response=make_market_response(
            include_price_change=False
        ),
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.completeness == "partial"
    assert report.market_data.price_change_24h is None

    assert get_check(
        report,
        "price_change_24h_available",
    ).status == "warning"


def test_unified_integrity_detects_uninitialized_mint(monkeypatch):
    mock_data_sources(
        monkeypatch,
        solana_response=make_solana_response(
            is_initialized=False
        ),
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.completeness == "partial"
    assert report.solana_mint.is_initialized is False

    assert get_check(
        report,
        "solana_mint_initialized",
    ).status == "warning"


def test_unified_integrity_rejects_empty_token_address(monkeypatch):
    def unexpected_call(*args, **kwargs):
        pytest.fail("Data sources and storage should not be called.")

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_token_price",
        unexpected_call,
    )

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_account_info",
        unexpected_call,
    )

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_token_pairs",
        unexpected_call,
    )

    monkeypatch.setattr(
        unified_integrity,
        "record_market_observation",
        unexpected_call,
    )

    with pytest.raises(
        ValueError,
        match="Token address cannot be empty.",
    ):
        analyze_unified_integrity("")


def test_unified_integrity_rejects_missing_market_token(monkeypatch):
    recorded = mock_data_sources(
        monkeypatch,
        market_response=make_market_response(
            token_address="AnotherTokenAddress"
        ),
    )

    with pytest.raises(
        ValueError,
        match="CoinGecko response does not contain the requested token price.",
    ):
        analyze_unified_integrity(TOKEN_ADDRESS)

    assert recorded == []


def test_unified_integrity_handles_no_eligible_dex_pool(monkeypatch):
    recorded = mock_data_sources(
        monkeypatch,
        dex_pairs=[],
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.dex_evidence is None
    assert report.price_comparison is None
    assert report.dex_observation_id is None
    assert report.price_verification_status == "not_performed"

    assert report.market_observation_id == 1
    assert len(recorded) == 1
    assert recorded[0]["source"] == "CoinGecko On-chain API"

    assert get_check(
        report,
        "dex_pool_available",
    ).status == "warning"

    assert get_check(
        report,
        "dex_observation_recorded",
    ).status == "not_performed"

    assert get_check(
        report,
        "cross_source_price_verification",
    ).status == "not_performed"


def test_unified_integrity_handles_dex_connection_failure(monkeypatch):
    mock_data_sources(monkeypatch)

    def fail_dex_request(token_address):
        raise httpx.ConnectError("DexScreener connection failed")

    monkeypatch.setattr(
        unified_integrity,
        "get_solana_token_pairs",
        fail_dex_request,
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.dex_evidence is None
    assert report.price_comparison is None
    assert report.dex_observation_id is None
    assert report.price_verification_status == "not_performed"

    assert get_check(
        report,
        "dex_observation_recorded",
    ).status == "not_performed"


def test_unified_integrity_handles_coingecko_storage_failure(monkeypatch):
    recorded_sources = []

    def mock_record(**kwargs):
        recorded_sources.append(kwargs["source"])

        if kwargs["source"] == "CoinGecko On-chain API":
            raise sqlite3.OperationalError("Database unavailable")

        return 2

    mock_data_sources(monkeypatch)

    monkeypatch.setattr(
        unified_integrity,
        "record_market_observation",
        mock_record,
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.market_observation_id is None
    assert report.dex_observation_id == 2
    assert report.price_comparison is not None
    assert report.price_verification_status == "discrepancy"

    assert get_check(
        report,
        "coingecko_observation_recorded",
    ).status == "warning"

    assert get_check(
        report,
        "dex_observation_recorded",
    ).status == "passed"


def test_unified_integrity_handles_dex_storage_failure(monkeypatch):
    recorded_sources = []

    def mock_record(**kwargs):
        recorded_sources.append(kwargs["source"])

        if kwargs["source"] == "DexScreener":
            raise sqlite3.OperationalError("Database unavailable")

        return 1

    mock_data_sources(monkeypatch)

    monkeypatch.setattr(
        unified_integrity,
        "record_market_observation",
        mock_record,
    )

    report = analyze_unified_integrity(TOKEN_ADDRESS)

    assert report.market_observation_id == 1
    assert report.dex_observation_id is None
    assert report.dex_evidence is not None
    assert report.price_comparison is not None
    assert report.price_verification_status == "discrepancy"

    assert get_check(
        report,
        "coingecko_observation_recorded",
    ).status == "passed"

    assert get_check(
        report,
        "dex_observation_recorded",
    ).status == "warning"
