
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Literal

from pydantic import BaseModel

from backend.app.services.observations import get_recent_observations


HistoricalStatus = Literal[
    "insufficient_history",
    "normal_interval",
    "gap_detected",
]


class HistoricalSourceAnalysis(BaseModel):
    source: str
    observation_count: int
    latest_price_usd: Decimal
    previous_price_usd: Decimal | None
    price_change_usd: Decimal | None
    price_change_percentage: Decimal | None
    latest_observed_at: datetime
    previous_observed_at: datetime | None
    interval_seconds: Decimal | None
    expected_interval_seconds: int
    monitoring_gap_detected: bool | None
    status: HistoricalStatus
    message: str


class HistoricalAnalysisReport(BaseModel):
    token_address: str
    generated_at: datetime
    expected_interval_seconds: int
    total_observations: int
    sources: list[HistoricalSourceAnalysis]


def _parse_observation_timestamp(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(
            "An observation contains an invalid timestamp."
        ) from exc

    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(
            "Observation timestamps must include timezone information."
        )

    return result.astimezone(timezone.utc)


def _parse_observation_price(value: str) -> Decimal:
    try:
        price = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError(
            "Historical observation prices must be positive and finite."
        ) from exc

    if not price.is_finite() or price <= 0:
        raise ValueError(
            "Historical observation prices must be positive and finite."
        )

    return price


def analyze_market_observation_history(
    token_address: str,
    limit: int = 100,
    expected_interval_seconds: int = 120,
) -> HistoricalAnalysisReport:
    if not isinstance(token_address, str) or not token_address.strip():
        raise ValueError("Token address cannot be empty.")

    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ValueError("Limit must be a positive integer.")

    if (
        isinstance(expected_interval_seconds, bool)
        or not isinstance(expected_interval_seconds, int)
        or expected_interval_seconds <= 0
    ):
        raise ValueError(
            "Expected interval must be a positive integer."
        )

    records = get_recent_observations(
        token_address=token_address.strip(),
        limit=limit,
    )

    grouped_records = {}

    for record in records:
        source = record["source"]

        grouped_records.setdefault(source, []).append(
            {
                "id": record["id"],
                "price": _parse_observation_price(
                    record["price_usd"]
                ),
                "observed_at": _parse_observation_timestamp(
                    record["observed_at"]
                ),
            }
        )

    source_reports = []

    for source, observations in grouped_records.items():
        observations.sort(
            key=lambda item: (
                item["observed_at"],
                item["id"],
            )
        )

        latest = observations[-1]

        if len(observations) < 2:
            source_reports.append(
                HistoricalSourceAnalysis(
                    source=source,
                    observation_count=len(observations),
                    latest_price_usd=latest["price"],
                    previous_price_usd=None,
                    price_change_usd=None,
                    price_change_percentage=None,
                    latest_observed_at=latest["observed_at"],
                    previous_observed_at=None,
                    interval_seconds=None,
                    expected_interval_seconds=expected_interval_seconds,
                    monitoring_gap_detected=None,
                    status="insufficient_history",
                    message=(
                        "At least two observations are required "
                        "to calculate historical price movement."
                    ),
                )
            )
            continue

        previous = observations[-2]

        price_change_usd = latest["price"] - previous["price"]

        price_change_percentage = (
            price_change_usd / previous["price"]
        ) * Decimal("100")

        interval_seconds = Decimal(
            str(
                (
                    latest["observed_at"]
                    - previous["observed_at"]
                ).total_seconds()
            )
        )

        gap_detected = (
            interval_seconds > Decimal(expected_interval_seconds)
        )

        if gap_detected:
            status = "gap_detected"
            message = (
                "The interval between recorded observations "
                "exceeds the configured monitoring interval."
            )
        else:
            status = "normal_interval"
            message = (
                "The interval between recorded observations "
                "is within the configured monitoring interval."
            )

        source_reports.append(
            HistoricalSourceAnalysis(
                source=source,
                observation_count=len(observations),
                latest_price_usd=latest["price"],
                previous_price_usd=previous["price"],
                price_change_usd=price_change_usd,
                price_change_percentage=price_change_percentage,
                latest_observed_at=latest["observed_at"],
                previous_observed_at=previous["observed_at"],
                interval_seconds=interval_seconds,
                expected_interval_seconds=expected_interval_seconds,
                monitoring_gap_detected=gap_detected,
                status=status,
                message=message,
            )
        )

    return HistoricalAnalysisReport(
        token_address=token_address.strip(),
        generated_at=datetime.now(timezone.utc),
        expected_interval_seconds=expected_interval_seconds,
        total_observations=len(records),
        sources=source_reports,
    )
