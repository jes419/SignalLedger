
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class MarketObservationRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: int = Field(gt=0)
    token_address: str = Field(min_length=1)
    source: str = Field(min_length=1)
    price_usd: str = Field(min_length=1)
    observed_at: datetime
    source_timestamp: datetime | None = None
    dex_id: str | None = None
    pair_address: str | None = None
    liquidity_usd: str | None = None
    quote_symbol: str | None = None
