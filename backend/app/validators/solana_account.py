
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SolanaRpcContext(BaseModel):
    slot: int = Field(ge=0)


class SolanaMintInfo(BaseModel):
    model_config = ConfigDict(
        extra="ignore",
        populate_by_name=True,
    )

    decimals: int = Field(ge=0, le=255)
    supply: str
    is_initialized: bool = Field(
        validation_alias="isInitialized"
    )

    @field_validator("supply")
    @classmethod
    def validate_supply(cls, value: str) -> str:
        if not value.isdigit():
            raise ValueError("Mint supply must be a non-negative integer.")

        return value


class SolanaParsedMint(BaseModel):
    type: Literal["mint"]
    info: SolanaMintInfo


class SolanaParsedAccountData(BaseModel):
    model_config = ConfigDict(extra="ignore")

    parsed: SolanaParsedMint


class SolanaAccountValue(BaseModel):
    model_config = ConfigDict(extra="ignore")

    owner: Literal[
        "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
    ]
    data: SolanaParsedAccountData


class SolanaMintAccountResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")

    context: SolanaRpcContext
    value: SolanaAccountValue
