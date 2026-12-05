
import sqlite3
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

import httpx
from pydantic import BaseModel

from backend.app.agents.dex_verification import (
    DexPriceEvidence,
    select_best_dex_price,
)
from backend.app.agents.freshness import (
    SourceFreshnessReport,
    evaluate_source_freshness,
)
from backend.app.agents.price_comparison import (
    PriceComparisonReport,
    compare_token_prices,
)
from backend.app.services.coingecko import get_solana_token_price
from backend.app.services.dexscreener import get_solana_token_pairs
from backend.app.services.observations import record_market_observation
from backend.app.services.solana import get_solana_account_info
from backend.app.validators.solana_account import SolanaMintAccountResponse
from backend.app.validators.token_price import TokenPriceResponse


class MarketDataEvidence(BaseModel):
    source: Literal["CoinGecko On-chain API"]
    price: Decimal
    price_change_24h: Decimal | None


class SolanaMintEvidence(BaseModel):
    source: Literal["Solana Mainnet RPC"]
    context_slot: int
    owner: str
    account_type: Literal["mint"]
    decimals: int
    supply: str
    is_initialized: bool


class UnifiedIntegrityCheck(BaseModel):
    check: str
    status: Literal["passed", "warning", "not_performed"]
    message: str


class UnifiedIntegrityReport(BaseModel):
    token_address: str
    generated_at: datetime
    completeness: Literal["complete", "partial"]
    market_data: MarketDataEvidence
    solana_mint: SolanaMintEvidence
    market_data_freshness: SourceFreshnessReport
    dex_data_freshness: SourceFreshnessReport | None
    market_observation_id: int | None
    dex_observation_id: int | None
    dex_evidence: DexPriceEvidence | None
    price_comparison: PriceComparisonReport | None
    price_verification_status: Literal[
        "within_tolerance",
        "discrepancy",
        "not_performed",
    ]
    price_verification_note: str
    checks: list[UnifiedIntegrityCheck]


def _freshness_check_status(
    freshness: SourceFreshnessReport,
) -> Literal["passed", "warning", "not_performed"]:
    if freshness.status == "fresh":
        return "passed"

    if freshness.status == "stale":
        return "warning"

    return "not_performed"


def analyze_unified_integrity(
    token_address: str,
) -> UnifiedIntegrityReport:
    token_address = token_address.strip()

    if not token_address:
        raise ValueError("Token address cannot be empty.")

    market_response = get_solana_token_price(token_address)
    market_retrieved_at = datetime.now(timezone.utc)

    validated_market = TokenPriceResponse.model_validate(
        market_response
    )

    attributes = validated_market.data.attributes

    price = attributes.token_prices.get(token_address)

    if price is None:
        raise ValueError(
            "CoinGecko response does not contain the requested token price."
        )

    price_change = (
        attributes.h24_price_change_percentage.get(token_address)
    )

    market_data_freshness = evaluate_source_freshness(
        source="CoinGecko On-chain API",
        source_timestamp=None,
        retrieved_at=market_retrieved_at,
        max_age_seconds=120,
    )

    market_observation_id = None
    market_storage_error = False

    try:
        market_observation_id = record_market_observation(
            token_address=token_address,
            source="CoinGecko On-chain API",
            price_usd=price,
            observed_at=market_retrieved_at,
        )
    except (sqlite3.Error, OSError):
        market_storage_error = True

    rpc_response = get_solana_account_info(token_address)

    validated_account = SolanaMintAccountResponse.model_validate(
        rpc_response
    )

    mint = validated_account.value.data.parsed.info
    initialized = mint.is_initialized

    dex_evidence = None
    dex_data_freshness = None
    price_comparison = None
    dex_observation_id = None
    dex_storage_error = False

    price_verification_status: Literal[
        "within_tolerance",
        "discrepancy",
        "not_performed",
    ] = "not_performed"

    price_verification_note = (
        "Independent DEX price verification could not be performed."
    )

    try:
        pairs = get_solana_token_pairs(token_address)
        dex_retrieved_at = datetime.now(timezone.utc)

        dex_data_freshness = evaluate_source_freshness(
            source="DexScreener",
            source_timestamp=None,
            retrieved_at=dex_retrieved_at,
            max_age_seconds=120,
        )

        dex_evidence = select_best_dex_price(
            token_address,
            pairs,
        )

        price_comparison = compare_token_prices(
            token_address,
            price,
            dex_evidence,
        )

        price_verification_status = price_comparison.status

        price_verification_note = (
            f"Observed price difference: "
            f"{price_comparison.difference_percentage}% "
            f"against a tolerance of "
            f"{price_comparison.tolerance_percentage}%. "
            "This comparison does not establish which source is correct. "
            "Source freshness remains unverified because provider "
            "update timestamps were not available."
        )

    except (httpx.HTTPError, RuntimeError, ValueError):
        price_verification_status = "not_performed"
        price_verification_note = (
            "DEX price comparison was not performed because "
            "valid pool data could not be retrieved or selected."
        )

    if dex_evidence is not None:
        try:
            dex_observation_id = record_market_observation(
                token_address=token_address,
                source="DexScreener",
                price_usd=dex_evidence.price_usd,
                observed_at=dex_retrieved_at,
                dex_id=dex_evidence.dex_id,
                pair_address=dex_evidence.pair_address,
                liquidity_usd=dex_evidence.liquidity_usd,
                quote_symbol=dex_evidence.quote_symbol,
            )
        except (sqlite3.Error, OSError):
            dex_storage_error = True

    completeness = (
        "complete"
        if price_change is not None and initialized
        else "partial"
    )

    if price_verification_status == "within_tolerance":
        comparison_status = "passed"
        comparison_message = (
            "The CoinGecko and DEX prices are within the configured tolerance."
        )
    elif price_verification_status == "discrepancy":
        comparison_status = "warning"
        comparison_message = (
            "The CoinGecko and DEX prices differ beyond the configured tolerance."
        )
    else:
        comparison_status = "not_performed"
        comparison_message = (
            "Independent price comparison was not completed."
        )

    market_storage_status: Literal[
        "passed",
        "warning",
    ] = (
        "warning"
        if market_storage_error
        else "passed"
    )

    if market_storage_error:
        market_storage_message = (
            "The CoinGecko observation could not be saved to SQLite."
        )
    else:
        market_storage_message = (
            "The CoinGecko price observation was saved to SQLite."
        )

    if dex_evidence is None:
        dex_storage_status = "not_performed"
        dex_storage_message = (
            "No DEX observation was available to record."
        )
    elif dex_storage_error:
        dex_storage_status = "warning"
        dex_storage_message = (
            "The DEX price observation could not be saved to SQLite."
        )
    else:
        dex_storage_status = "passed"
        dex_storage_message = (
            "The selected DEX price observation was saved to SQLite."
        )

    checks = [
        UnifiedIntegrityCheck(
            check="coingecko_price_available",
            status="passed",
            message="CoinGecko returned the requested token price.",
        ),
        UnifiedIntegrityCheck(
            check="coingecko_observation_recorded",
            status=market_storage_status,
            message=market_storage_message,
        ),
        UnifiedIntegrityCheck(
            check="solana_mint_account_valid",
            status="passed",
            message="The Solana RPC response passed mint account validation.",
        ),
        UnifiedIntegrityCheck(
            check="solana_mint_initialized",
            status="passed" if initialized else "warning",
            message=(
                "The Solana mint account is initialized."
                if initialized
                else "The Solana mint account is not initialized."
            ),
        ),
        UnifiedIntegrityCheck(
            check="price_change_24h_available",
            status="passed" if price_change is not None else "warning",
            message=(
                "The 24-hour price change is available."
                if price_change is not None
                else "The 24-hour price change is unavailable."
            ),
        ),
        UnifiedIntegrityCheck(
            check="coingecko_data_freshness",
            status=_freshness_check_status(
                market_data_freshness
            ),
            message=market_data_freshness.message,
        ),
        UnifiedIntegrityCheck(
            check="dex_pool_available",
            status=(
                "passed"
                if dex_evidence is not None
                else "warning"
            ),
            message=(
                "A valid Solana DEX pool with positive reported liquidity was selected."
                if dex_evidence is not None
                else "No eligible DEX pool was available for price comparison."
            ),
        ),
        UnifiedIntegrityCheck(
            check="dex_observation_recorded",
            status=dex_storage_status,
            message=dex_storage_message,
        ),
        UnifiedIntegrityCheck(
            check="dex_data_freshness",
            status=(
                _freshness_check_status(dex_data_freshness)
                if dex_data_freshness is not None
                else "not_performed"
            ),
            message=(
                dex_data_freshness.message
                if dex_data_freshness is not None
                else "DexScreener data freshness could not be evaluated."
            ),
        ),
        UnifiedIntegrityCheck(
            check="cross_source_price_verification",
            status=comparison_status,
            message=comparison_message,
        ),
    ]

    return UnifiedIntegrityReport(
        token_address=token_address,
        generated_at=datetime.now(timezone.utc),
        completeness=completeness,
        market_data=MarketDataEvidence(
            source="CoinGecko On-chain API",
            price=price,
            price_change_24h=price_change,
        ),
        solana_mint=SolanaMintEvidence(
            source="Solana Mainnet RPC",
            context_slot=validated_account.context.slot,
            owner=validated_account.value.owner,
            account_type=validated_account.value.data.parsed.type,
            decimals=mint.decimals,
            supply=mint.supply,
            is_initialized=initialized,
        ),
        market_data_freshness=market_data_freshness,
        dex_data_freshness=dex_data_freshness,
        market_observation_id=market_observation_id,
        dex_observation_id=dex_observation_id,
        dex_evidence=dex_evidence,
        price_comparison=price_comparison,
        price_verification_status=price_verification_status,
        price_verification_note=price_verification_note,
        checks=checks,
    )
