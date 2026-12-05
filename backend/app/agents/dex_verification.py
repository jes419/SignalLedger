
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator


class DexToken(BaseModel):
    model_config = ConfigDict(extra="ignore")

    address: str
    name: str | None = None
    symbol: str | None = None


class DexLiquidity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    usd: Decimal | None = None

    @field_validator("usd")
    @classmethod
    def validate_liquidity(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and (
            not value.is_finite() or value < 0
        ):
            raise ValueError("Liquidity must be a non-negative finite number.")

        return value


class DexPair(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
    )

    chain_id: str = Field(alias="chainId")
    dex_id: str = Field(alias="dexId")
    pair_address: str = Field(alias="pairAddress")
    price_usd: Decimal | None = Field(default=None, alias="priceUsd")
    price_native: Decimal | None = Field(default=None, alias="priceNative")
    base_token: DexToken = Field(alias="baseToken")
    quote_token: DexToken = Field(alias="quoteToken")
    liquidity: DexLiquidity | None = None

    @field_validator("price_usd", "price_native")
    @classmethod
    def validate_prices(cls, value: Decimal | None) -> Decimal | None:
        if value is not None and (
            not value.is_finite() or value <= 0
        ):
            raise ValueError("Pair prices must be positive finite numbers.")

        return value


class DexPriceEvidence(BaseModel):
    source: Literal["DexScreener"]
    chain_id: Literal["solana"]
    token_address: str
    token_symbol: str | None
    dex_id: str
    pair_address: str
    quote_symbol: str | None
    price_usd: Decimal
    liquidity_usd: Decimal
    price_basis: Literal["base_token", "derived_from_quote_token"]


def select_best_dex_price(
    token_address: str,
    pairs: list[dict[str, Any]],
) -> DexPriceEvidence:
    token_address = token_address.strip()

    if not token_address:
        raise ValueError("Token address cannot be empty.")

    candidates = []

    for raw_pair in pairs:
        try:
            pair = DexPair.model_validate(raw_pair)
        except ValidationError:
            continue

        if pair.chain_id.lower() != "solana":
            continue

        liquidity_usd = (
            pair.liquidity.usd
            if pair.liquidity is not None
            else None
        )

        if liquidity_usd is None or liquidity_usd <= 0:
            continue

        if pair.price_usd is None:
            continue

        if pair.base_token.address == token_address:
            token_price_usd = pair.price_usd
            price_basis = "base_token"
            token_symbol = pair.base_token.symbol
            quote_symbol = pair.quote_token.symbol

        elif pair.quote_token.address == token_address:
            if pair.price_native is None:
                continue

            token_price_usd = pair.price_usd / pair.price_native

            if not token_price_usd.is_finite() or token_price_usd <= 0:
                continue

            price_basis = "derived_from_quote_token"
            token_symbol = pair.quote_token.symbol
            quote_symbol = pair.base_token.symbol

        else:
            continue

        candidates.append(
            DexPriceEvidence(
                source="DexScreener",
                chain_id="solana",
                token_address=token_address,
                token_symbol=token_symbol,
                dex_id=pair.dex_id,
                pair_address=pair.pair_address,
                quote_symbol=quote_symbol,
                price_usd=token_price_usd,
                liquidity_usd=liquidity_usd,
                price_basis=price_basis,
            )
        )

    if not candidates:
        raise ValueError(
            "No valid Solana DEX pool with a positive USD price "
            "and positive liquidity was found for this token."
        )

    return max(
        candidates,
        key=lambda candidate: candidate.liquidity_usd,
    )
