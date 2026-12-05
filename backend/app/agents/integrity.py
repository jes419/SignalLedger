
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from backend.app.validators.token_price import TokenPriceResponse


class IntegrityCheck(BaseModel):
    check: str
    status: Literal["passed", "warning"]
    message: str


class IntegrityReport(BaseModel):
    token_address: str
    source: str
    analyzed_at: datetime
    completeness: Literal["complete", "partial"]
    price: Decimal
    price_change_24h: Decimal | None
    checks: list[IntegrityCheck]


def analyze_token_price_integrity(
    token_address: str,
    response: TokenPriceResponse,
) -> IntegrityReport:
    token_address = token_address.strip()

    if not token_address:
        raise ValueError("Token address cannot be empty.")

    attributes = response.data.attributes
    price = attributes.token_prices.get(token_address)

    if price is None:
        raise ValueError(
            "Response does not contain the requested token price."
        )

    if not price.is_finite() or price <= 0:
        raise ValueError("Token price must be finite and positive.")

    price_change = (
        attributes.h24_price_change_percentage.get(token_address)
    )

    checks = [
        IntegrityCheck(
            check="token_address_match",
            status="passed",
            message="The response contains the requested token address.",
        ),
        IntegrityCheck(
            check="token_price_available",
            status="passed",
            message="A token price is available.",
        ),
        IntegrityCheck(
            check="token_price_valid",
            status="passed",
            message="The token price is finite and positive.",
        ),
    ]

    if price_change is None:
        checks.append(
            IntegrityCheck(
                check="price_change_24h_available",
                status="warning",
                message="The 24-hour price change is unavailable.",
            )
        )
        completeness = "partial"
    else:
        checks.append(
            IntegrityCheck(
                check="price_change_24h_available",
                status="passed",
                message="The 24-hour price change is available.",
            )
        )
        completeness = "complete"

    return IntegrityReport(
        token_address=token_address,
        source="CoinGecko On-chain API",
        analyzed_at=datetime.now(timezone.utc),
        completeness=completeness,
        price=price,
        price_change_24h=price_change,
        checks=checks,
    )
