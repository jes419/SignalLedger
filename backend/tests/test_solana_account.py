
import pytest

from pydantic import ValidationError

from backend.app.validators.solana_account import (
    SolanaMintAccountResponse,
)


TOKEN_PROGRAM = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"


def make_valid_payload():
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
                        "isInitialized": True,
                    },
                }
            },
        },
    }


def test_valid_solana_mint_account():
    validated = SolanaMintAccountResponse.model_validate(
        make_valid_payload()
    )

    mint = validated.value.data.parsed.info

    assert validated.context.slot == 477689594
    assert validated.value.owner == TOKEN_PROGRAM
    assert validated.value.data.parsed.type == "mint"
    assert mint.decimals == 9
    assert mint.supply == "0"
    assert mint.is_initialized is True


def test_rejects_invalid_account_owner():
    payload = make_valid_payload()
    payload["value"]["owner"] = "InvalidTokenProgram"

    with pytest.raises(ValidationError):
        SolanaMintAccountResponse.model_validate(payload)


def test_rejects_invalid_account_type():
    payload = make_valid_payload()
    payload["value"]["data"]["parsed"]["type"] = "account"

    with pytest.raises(ValidationError):
        SolanaMintAccountResponse.model_validate(payload)


@pytest.mark.parametrize("decimals", [-1, 256])
def test_rejects_invalid_mint_decimals(decimals):
    payload = make_valid_payload()
    payload["value"]["data"]["parsed"]["info"]["decimals"] = decimals

    with pytest.raises(ValidationError):
        SolanaMintAccountResponse.model_validate(payload)


@pytest.mark.parametrize("supply", ["-1", "abc", "1.5"])
def test_rejects_invalid_mint_supply(supply):
    payload = make_valid_payload()
    payload["value"]["data"]["parsed"]["info"]["supply"] = supply

    with pytest.raises(ValidationError):
        SolanaMintAccountResponse.model_validate(payload)


def test_rejects_negative_context_slot():
    payload = make_valid_payload()
    payload["context"]["slot"] = -1

    with pytest.raises(ValidationError):
        SolanaMintAccountResponse.model_validate(payload)
