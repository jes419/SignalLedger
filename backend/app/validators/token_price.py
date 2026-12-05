
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TokenPriceAttributes(BaseModel):
    model_config = ConfigDict(extra="ignore")

    token_prices: dict[str, Decimal]
    h24_price_change_percentage: dict[str, Decimal] = Field(
        default_factory=dict
    )

    @field_validator("token_prices")
    @classmethod
    def validate_token_prices(
        cls,
        prices: dict[str, Decimal],
    ) -> dict[str, Decimal]:
        if not prices:
            raise ValueError("Token prices cannot be empty.")

        for address, price in prices.items():
            if not address.strip():
                raise ValueError("Token address cannot be empty.")

            if not price.is_finite() or price <= 0:
                raise ValueError("Token prices must be finite and positive.")

        return prices

    @field_validator("h24_price_change_percentage")
    @classmethod
    def validate_price_changes(
        cls,
        changes: dict[str, Decimal],
    ) -> dict[str, Decimal]:
        for address, change in changes.items():
            if not address.strip():
                raise ValueError("Token address cannot be empty.")

            if not change.is_finite():
                raise ValueError("Price changes must be finite.")

        return changes


class TokenPriceData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    id: str
    type: Literal["simple_token_price"]
    attributes: TokenPriceAttributes


class TokenPriceResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    data: TokenPriceData
