
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel

from backend.app.agents.dex_verification import DexPriceEvidence


class PriceComparisonReport(BaseModel):
    token_address: str
    generated_at: datetime
    coingecko_source: Literal["CoinGecko On-chain API"]
    coingecko_price_usd: Decimal
    dex_evidence: DexPriceEvidence
    dex_price_usd: Decimal
    difference_usd: Decimal
    difference_percentage: Decimal
    tolerance_percentage: Decimal
    status: Literal["within_tolerance", "discrepancy"]
    interpretation: str


def compare_token_prices(
    token_address: str,
    coingecko_price_usd: Decimal | str | int,
    dex_evidence: DexPriceEvidence,
    tolerance_percentage: Decimal | str | int = Decimal("1.0"),
) -> PriceComparisonReport:
    token_address = token_address.strip()

    if not token_address:
        raise ValueError("Token address cannot be empty.")

    if dex_evidence.token_address != token_address:
        raise ValueError(
            "DEX evidence token address does not match the requested token."
        )

    try:
        coingecko_price = Decimal(str(coingecko_price_usd))
        tolerance = Decimal(str(tolerance_percentage))
    except (InvalidOperation, ValueError):
        raise ValueError("Prices and tolerance must be valid decimal numbers.")

    dex_price = dex_evidence.price_usd

    if not coingecko_price.is_finite() or coingecko_price <= 0:
        raise ValueError("CoinGecko price must be positive and finite.")

    if not dex_price.is_finite() or dex_price <= 0:
        raise ValueError("DEX price must be positive and finite.")

    if not tolerance.is_finite() or tolerance < 0:
        raise ValueError(
            "Tolerance must be a non-negative finite number."
        )

    difference_usd = abs(dex_price - coingecko_price)

    difference_percentage = (
        difference_usd / coingecko_price
    ) * Decimal("100")

    has_discrepancy = difference_percentage > tolerance

    status = (
        "discrepancy"
        if has_discrepancy
        else "within_tolerance"
    )

    interpretation = (
        "The DEX and CoinGecko prices differ beyond the configured tolerance."
        if has_discrepancy
        else "The DEX and CoinGecko prices are within the configured tolerance."
    )

    return PriceComparisonReport(
        token_address=token_address,
        generated_at=datetime.now(timezone.utc),
        coingecko_source="CoinGecko On-chain API",
        coingecko_price_usd=coingecko_price,
        dex_evidence=dex_evidence,
        dex_price_usd=dex_price,
        difference_usd=difference_usd,
        difference_percentage=difference_percentage,
        tolerance_percentage=tolerance,
        status=status,
        interpretation=interpretation,
    )
