
from datetime import datetime, timezone
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field


FreshnessStatus = Literal["fresh", "stale", "unknown"]


class SourceFreshnessReport(BaseModel):
    source: str
    status: FreshnessStatus
    source_timestamp: datetime | None
    retrieved_at: datetime
    age_seconds: Decimal | None
    max_age_seconds: int = Field(gt=0)
    message: str


def evaluate_source_freshness(
    source: str,
    source_timestamp: datetime | None,
    retrieved_at: datetime | None = None,
    max_age_seconds: int = 120,
) -> SourceFreshnessReport:
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Source name cannot be empty.")

    if isinstance(max_age_seconds, bool) or not isinstance(max_age_seconds, int):
        raise ValueError("Maximum age must be a positive integer.")

    if max_age_seconds <= 0:
        raise ValueError("Maximum age must be greater than zero.")

    if retrieved_at is None:
        retrieved_at = datetime.now(timezone.utc)

    if retrieved_at.tzinfo is None or retrieved_at.utcoffset() is None:
        raise ValueError(
            "Retrieved timestamp must include timezone information."
        )

    retrieved_at = retrieved_at.astimezone(timezone.utc)

    if source_timestamp is None:
        return SourceFreshnessReport(
            source=source,
            status="unknown",
            source_timestamp=None,
            retrieved_at=retrieved_at,
            age_seconds=None,
            max_age_seconds=max_age_seconds,
            message=(
                "The source did not provide an update timestamp. "
                "Freshness cannot be verified."
            ),
        )

    if (
        source_timestamp.tzinfo is None
        or source_timestamp.utcoffset() is None
    ):
        raise ValueError(
            "Source timestamp must include timezone information."
        )

    source_timestamp = source_timestamp.astimezone(timezone.utc)

    age_seconds = Decimal(
        str((retrieved_at - source_timestamp).total_seconds())
    )

    if age_seconds < 0:
        return SourceFreshnessReport(
            source=source,
            status="unknown",
            source_timestamp=source_timestamp,
            retrieved_at=retrieved_at,
            age_seconds=age_seconds,
            max_age_seconds=max_age_seconds,
            message=(
                "The source timestamp is later than the retrieval time. "
                "Freshness cannot be reliably determined."
            ),
        )

    if age_seconds > Decimal(max_age_seconds):
        return SourceFreshnessReport(
            source=source,
            status="stale",
            source_timestamp=source_timestamp,
            retrieved_at=retrieved_at,
            age_seconds=age_seconds,
            max_age_seconds=max_age_seconds,
            message=(
                "The source timestamp exceeds the configured maximum age."
            ),
        )

    return SourceFreshnessReport(
        source=source,
        status="fresh",
        source_timestamp=source_timestamp,
        retrieved_at=retrieved_at,
        age_seconds=age_seconds,
        max_age_seconds=max_age_seconds,
        message=(
            "The source timestamp is within the configured maximum age."
        ),
    )
