
import sqlite3
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from backend.app.services.observations import (
    DEFAULT_DB_PATH,
    get_recent_observations,
    init_observation_store,
    record_market_observation,
)


TOKEN_ADDRESS = "So11111111111111111111111111111111111111112"
OTHER_TOKEN_ADDRESS = "AnotherTokenAddress"


def test_init_observation_store_creates_database(tmp_path):
    database = tmp_path / "observations.db"

    result = init_observation_store(database)

    assert result == str(database)
    assert database.exists()

    with sqlite3.connect(database) as connection:
        tables = connection.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            """
        ).fetchall()

    assert ("market_observations",) in tables


def test_default_database_path_is_inside_project_data_directory():
    assert DEFAULT_DB_PATH.name == "market_observations.db"
    assert DEFAULT_DB_PATH.parent.name == "data"


def test_records_and_retrieves_market_observations(tmp_path):
    database = tmp_path / "observations.db"

    coingecko_id = record_market_observation(
        token_address=TOKEN_ADDRESS,
        source="CoinGecko On-chain API",
        price_usd="55.3377",
        db_path=database,
    )

    dex_id = record_market_observation(
        token_address=TOKEN_ADDRESS,
        source="DexScreener",
        price_usd="57.61",
        dex_id="orca",
        pair_address="Czfq3xZZDmsdGdUyrNLtRhGc47cXcZtLG4crryfu44zE",
        liquidity_usd="13800000",
        quote_symbol="USDC",
        db_path=database,
    )

    records = get_recent_observations(
        TOKEN_ADDRESS,
        db_path=database,
    )

    assert coingecko_id == 1
    assert dex_id == 2
    assert len(records) == 2

    assert records[0]["source"] == "DexScreener"
    assert records[0]["price_usd"] == "57.61"
    assert records[0]["dex_id"] == "orca"
    assert records[0]["liquidity_usd"] == "13800000"
    assert records[0]["quote_symbol"] == "USDC"

    assert records[1]["source"] == "CoinGecko On-chain API"
    assert records[1]["price_usd"] == "55.3377"


def test_observations_are_filtered_by_token_address(tmp_path):
    database = tmp_path / "observations.db"

    record_market_observation(
        token_address=TOKEN_ADDRESS,
        source="CoinGecko On-chain API",
        price_usd="55.00",
        db_path=database,
    )

    record_market_observation(
        token_address=OTHER_TOKEN_ADDRESS,
        source="CoinGecko On-chain API",
        price_usd="10.00",
        db_path=database,
    )

    records = get_recent_observations(
        TOKEN_ADDRESS,
        db_path=database,
    )

    assert len(records) == 1
    assert records[0]["token_address"] == TOKEN_ADDRESS


def test_observations_are_returned_newest_first(tmp_path):
    database = tmp_path / "observations.db"

    first_time = datetime(
        2026, 12, 5, 8, 0, tzinfo=timezone.utc
    )
    second_time = first_time + timedelta(minutes=1)

    record_market_observation(
        token_address=TOKEN_ADDRESS,
        source="CoinGecko On-chain API",
        price_usd="55.00",
        observed_at=first_time,
        db_path=database,
    )

    record_market_observation(
        token_address=TOKEN_ADDRESS,
        source="CoinGecko On-chain API",
        price_usd="56.00",
        observed_at=second_time,
        db_path=database,
    )

    records = get_recent_observations(
        TOKEN_ADDRESS,
        db_path=database,
    )

    assert records[0]["price_usd"] == "56.00"
    assert records[1]["price_usd"] == "55.00"


def test_observation_timestamps_are_normalized_to_utc(tmp_path):
    database = tmp_path / "observations.db"

    observed_at = datetime(
        2026, 12, 5, 16, 0,
        tzinfo=timezone(timedelta(hours=8)),
    )

    source_timestamp = datetime(
        2026, 12, 5, 15, 59,
        tzinfo=timezone(timedelta(hours=8)),
    )

    record_market_observation(
        token_address=TOKEN_ADDRESS,
        source="CoinGecko On-chain API",
        price_usd=Decimal("55.50"),
        observed_at=observed_at,
        source_timestamp=source_timestamp,
        db_path=database,
    )

    records = get_recent_observations(
        TOKEN_ADDRESS,
        db_path=database,
    )

    assert records[0]["observed_at"] == "2026-12-05T08:00:00+00:00"
    assert records[0]["source_timestamp"] == "2026-12-05T07:59:00+00:00"


def test_rejects_empty_token_address(tmp_path):
    with pytest.raises(
        ValueError,
        match="Token address cannot be empty.",
    ):
        record_market_observation(
            token_address="",
            source="CoinGecko",
            price_usd="55.00",
            db_path=tmp_path / "observations.db",
        )


def test_rejects_empty_source_name(tmp_path):
    with pytest.raises(
        ValueError,
        match="Source name cannot be empty.",
    ):
        record_market_observation(
            token_address=TOKEN_ADDRESS,
            source=" ",
            price_usd="55.00",
            db_path=tmp_path / "observations.db",
        )


@pytest.mark.parametrize(
    "price",
    ["0", "-1", "NaN", "Infinity", "invalid"],
)
def test_rejects_invalid_prices(tmp_path, price):
    with pytest.raises(ValueError):
        record_market_observation(
            token_address=TOKEN_ADDRESS,
            source="CoinGecko",
            price_usd=price,
            db_path=tmp_path / "observations.db",
        )


def test_rejects_negative_liquidity(tmp_path):
    with pytest.raises(
        ValueError,
        match="Liquidity cannot be negative.",
    ):
        record_market_observation(
            token_address=TOKEN_ADDRESS,
            source="DexScreener",
            price_usd="55.00",
            liquidity_usd="-100",
            db_path=tmp_path / "observations.db",
        )


def test_rejects_naive_observation_timestamp(tmp_path):
    with pytest.raises(
        ValueError,
        match="Observation timestamp must include timezone information.",
    ):
        record_market_observation(
            token_address=TOKEN_ADDRESS,
            source="CoinGecko",
            price_usd="55.00",
            observed_at=datetime(2026, 12, 5, 8, 0),
            db_path=tmp_path / "observations.db",
        )


def test_rejects_naive_source_timestamp(tmp_path):
    with pytest.raises(
        ValueError,
        match="Source timestamp must include timezone information.",
    ):
        record_market_observation(
            token_address=TOKEN_ADDRESS,
            source="CoinGecko",
            price_usd="55.00",
            source_timestamp=datetime(2026, 12, 5, 8, 0),
            db_path=tmp_path / "observations.db",
        )


def test_rejects_invalid_retrieval_limit(tmp_path):
    with pytest.raises(
        ValueError,
        match="Limit must be a positive integer.",
    ):
        get_recent_observations(
            TOKEN_ADDRESS,
            limit=0,
            db_path=tmp_path / "observations.db",
        )


def test_retrieves_only_requested_number_of_observations(tmp_path):
    database = tmp_path / "observations.db"

    for price in ("55.00", "56.00", "57.00"):
        record_market_observation(
            token_address=TOKEN_ADDRESS,
            source="CoinGecko On-chain API",
            price_usd=price,
            db_path=database,
        )

    records = get_recent_observations(
        TOKEN_ADDRESS,
        limit=2,
        db_path=database,
    )

    assert len(records) == 2
