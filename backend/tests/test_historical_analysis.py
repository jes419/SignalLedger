
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from backend.app.agents import historical_analysis
from backend.app.agents.historical_analysis import (
    analyze_market_observation_history,
)


TOKEN_ADDRESS = "So11111111111111111111111111111111111111112"

BASE_TIME = datetime(
    2026, 12, 5, 9, 0, 0,
    tzinfo=timezone.utc,
)


def make_observation(
    observation_id,
    source,
    price,
    observed_at,
):
    return {
        "id": observation_id,
        "token_address": TOKEN_ADDRESS,
        "source": source,
        "price_usd": str(price),
        "observed_at": observed_at.isoformat(),
    }


def mock_observations(monkeypatch, records):
    calls = []

    def mock_get_recent_observations(
        token_address,
        limit=20,
    ):
        calls.append(
            {
                "token_address": token_address,
                "limit": limit,
            }
        )
        return records[:limit]

    monkeypatch.setattr(
        historical_analysis,
        "get_recent_observations",
        mock_get_recent_observations,
    )

    return calls


def test_historical_analysis_calculates_price_changes_and_gaps(
    monkeypatch,
):
    dex_previous = make_observation(
        1,
        "DexScreener",
        "57.18",
        BASE_TIME,
    )

    dex_latest = make_observation(
        3,
        "DexScreener",
        "56.91",
        BASE_TIME + timedelta(seconds=448),
    )

    cg_previous = make_observation(
        2,
        "CoinGecko On-chain API",
        "55.3377",
        BASE_TIME,
    )

    cg_latest = make_observation(
        4,
        "CoinGecko On-chain API",
        "55.3377",
        BASE_TIME + timedelta(seconds=448),
    )

    records = [
        dex_latest,
        cg_latest,
        dex_previous,
        cg_previous,
    ]

    calls = mock_observations(monkeypatch, records)

    report = analyze_market_observation_history(
        TOKEN_ADDRESS,
        expected_interval_seconds=120,
    )

    assert report.token_address == TOKEN_ADDRESS
    assert report.total_observations == 4
    assert report.expected_interval_seconds == 120
    assert report.generated_at.tzinfo is not None

    assert calls == [
        {
            "token_address": TOKEN_ADDRESS,
            "limit": 100,
        }
    ]

    sources = {
        source.source: source
        for source in report.sources
    }

    dex = sources["DexScreener"]
    coingecko = sources["CoinGecko On-chain API"]

    assert dex.observation_count == 2
    assert dex.latest_price_usd == Decimal("56.91")
    assert dex.previous_price_usd == Decimal("57.18")
    assert dex.price_change_usd == Decimal("-0.27")

    expected_dex_change = (
        Decimal("-0.27") / Decimal("57.18")
    ) * Decimal("100")

    assert dex.price_change_percentage == expected_dex_change
    assert dex.interval_seconds == Decimal("448.0")
    assert dex.monitoring_gap_detected is True
    assert dex.status == "gap_detected"

    assert coingecko.observation_count == 2
    assert coingecko.latest_price_usd == Decimal("55.3377")
    assert coingecko.previous_price_usd == Decimal("55.3377")
    assert coingecko.price_change_usd == Decimal("0.0000")
    assert coingecko.price_change_percentage == Decimal("0")
    assert coingecko.monitoring_gap_detected is True
    assert coingecko.status == "gap_detected"


def test_historical_analysis_detects_normal_interval(
    monkeypatch,
):
    records = [
        make_observation(
            1,
            "DexScreener",
            "57.18",
            BASE_TIME,
        ),
        make_observation(
            2,
            "DexScreener",
            "57.20",
            BASE_TIME + timedelta(seconds=60),
        ),
    ]

    mock_observations(monkeypatch, records)

    report = analyze_market_observation_history(
        TOKEN_ADDRESS,
        expected_interval_seconds=120,
    )

    result = report.sources[0]

    assert result.interval_seconds == Decimal("60.0")
    assert result.monitoring_gap_detected is False
    assert result.status == "normal_interval"
    assert result.price_change_usd == Decimal("0.02")


def test_historical_analysis_requires_two_observations(
    monkeypatch,
):
    records = [
        make_observation(
            1,
            "DexScreener",
            "57.18",
            BASE_TIME,
        )
    ]

    mock_observations(monkeypatch, records)

    report = analyze_market_observation_history(TOKEN_ADDRESS)

    result = report.sources[0]

    assert report.total_observations == 1
    assert result.observation_count == 1
    assert result.previous_price_usd is None
    assert result.price_change_usd is None
    assert result.price_change_percentage is None
    assert result.interval_seconds is None
    assert result.monitoring_gap_detected is None
    assert result.status == "insufficient_history"


def test_historical_analysis_handles_no_observations(monkeypatch):
    mock_observations(monkeypatch, [])

    report = analyze_market_observation_history(TOKEN_ADDRESS)

    assert report.total_observations == 0
    assert report.sources == []


def test_historical_analysis_sorts_observations_by_time(
    monkeypatch,
):
    records = [
        make_observation(
            2,
            "DexScreener",
            "57.20",
            BASE_TIME + timedelta(seconds=60),
        ),
        make_observation(
            1,
            "DexScreener",
            "57.18",
            BASE_TIME,
        ),
    ]

    mock_observations(monkeypatch, records)

    report = analyze_market_observation_history(TOKEN_ADDRESS)

    result = report.sources[0]

    assert result.previous_price_usd == Decimal("57.18")
    assert result.latest_price_usd == Decimal("57.20")
    assert result.interval_seconds == Decimal("60.0")


def test_historical_analysis_rejects_empty_token_address(monkeypatch):
    def unexpected_call(*args, **kwargs):
        pytest.fail("Observation storage should not be called.")

    monkeypatch.setattr(
        historical_analysis,
        "get_recent_observations",
        unexpected_call,
    )

    with pytest.raises(
        ValueError,
        match="Token address cannot be empty.",
    ):
        analyze_market_observation_history("")


@pytest.mark.parametrize("limit", [0, -1, True, "10"])
def test_historical_analysis_rejects_invalid_limit(
    monkeypatch,
    limit,
):
    mock_observations(monkeypatch, [])

    with pytest.raises(
        ValueError,
        match="Limit must be a positive integer.",
    ):
        analyze_market_observation_history(
            TOKEN_ADDRESS,
            limit=limit,
        )


@pytest.mark.parametrize(
    "interval",
    [0, -1, True, "120"],
)
def test_historical_analysis_rejects_invalid_interval(
    monkeypatch,
    interval,
):
    mock_observations(monkeypatch, [])

    with pytest.raises(
        ValueError,
        match="Expected interval must be a positive integer.",
    ):
        analyze_market_observation_history(
            TOKEN_ADDRESS,
            expected_interval_seconds=interval,
        )


def test_historical_analysis_rejects_invalid_timestamp(
    monkeypatch,
):
    records = [
        {
            "id": 1,
            "source": "DexScreener",
            "price_usd": "57.18",
            "observed_at": "invalid-timestamp",
        }
    ]

    mock_observations(monkeypatch, records)

    with pytest.raises(
        ValueError,
        match="An observation contains an invalid timestamp.",
    ):
        analyze_market_observation_history(TOKEN_ADDRESS)


def test_historical_analysis_rejects_timezone_naive_timestamp(
    monkeypatch,
):
    records = [
        {
            "id": 1,
            "source": "DexScreener",
            "price_usd": "57.18",
            "observed_at": "2026-12-05T09:00:00",
        }
    ]

    mock_observations(monkeypatch, records)

    with pytest.raises(
        ValueError,
        match="Observation timestamps must include timezone information.",
    ):
        analyze_market_observation_history(TOKEN_ADDRESS)


@pytest.mark.parametrize(
    "price",
    ["0", "-1", "NaN", "Infinity", "invalid"],
)
def test_historical_analysis_rejects_invalid_prices(
    monkeypatch,
    price,
):
    records = [
        {
            "id": 1,
            "source": "DexScreener",
            "price_usd": price,
            "observed_at": BASE_TIME.isoformat(),
        }
    ]

    mock_observations(monkeypatch, records)

    with pytest.raises(
        ValueError,
        match="Historical observation prices must be positive and finite.",
    ):
        analyze_market_observation_history(TOKEN_ADDRESS)
