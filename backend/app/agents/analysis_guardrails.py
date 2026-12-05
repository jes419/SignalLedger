
import re
from typing import Any

from pydantic import BaseModel

from backend.app.agents.historical_analysis import (
    HistoricalAnalysisReport,
)
from backend.app.agents.unified_integrity import (
    UnifiedIntegrityReport,
)


class EvidenceItem(BaseModel):
    evidence_id: str
    label: str
    value: str
    source: str


def _add_evidence(
    catalog: list[EvidenceItem],
    evidence_id: str,
    label: str,
    value: Any,
    source: str,
) -> None:
    if value is None:
        return

    catalog.append(
        EvidenceItem(
            evidence_id=evidence_id,
            label=label,
            value=str(value),
            source=source,
        )
    )


def _source_slug(source: str) -> str:
    return re.sub(
        r"[^a-z0-9]+",
        "_",
        source.lower(),
    ).strip("_")


def build_evidence_catalog(
    unified_report: UnifiedIntegrityReport,
    historical_report: HistoricalAnalysisReport,
) -> list[EvidenceItem]:
    catalog: list[EvidenceItem] = []

    market = unified_report.market_data
    mint = unified_report.solana_mint

    _add_evidence(
        catalog,
        "coingecko_price_usd",
        "CoinGecko USD price",
        market.price,
        market.source,
    )

    _add_evidence(
        catalog,
        "coingecko_price_change_24h",
        "CoinGecko 24-hour price change",
        market.price_change_24h,
        market.source,
    )

    _add_evidence(
        catalog,
        "solana_context_slot",
        "Solana RPC context slot",
        mint.context_slot,
        mint.source,
    )

    _add_evidence(
        catalog,
        "solana_mint_decimals",
        "Solana mint decimals",
        mint.decimals,
        mint.source,
    )

    _add_evidence(
        catalog,
        "solana_mint_initialized",
        "Solana mint initialized status",
        mint.is_initialized,
        mint.source,
    )

    _add_evidence(
        catalog,
        "coingecko_freshness_status",
        "CoinGecko freshness status",
        unified_report.market_data_freshness.status,
        market.source,
    )

    _add_evidence(
        catalog,
        "coingecko_retrieved_at",
        "CoinGecko retrieval time",
        unified_report.market_data_freshness.retrieved_at.isoformat(),
        market.source,
    )

    _add_evidence(
        catalog,
        "coingecko_source_timestamp",
        "CoinGecko provider timestamp",
        (
            unified_report.market_data_freshness.source_timestamp.isoformat()
            if unified_report.market_data_freshness.source_timestamp
            else None
        ),
        market.source,
    )

    if unified_report.dex_data_freshness is not None:
        dex_freshness = unified_report.dex_data_freshness

        _add_evidence(
            catalog,
            "dex_freshness_status",
            "DexScreener freshness status",
            dex_freshness.status,
            dex_freshness.source,
        )

        _add_evidence(
            catalog,
            "dex_retrieved_at",
            "DexScreener retrieval time",
            dex_freshness.retrieved_at.isoformat(),
            dex_freshness.source,
        )

        _add_evidence(
            catalog,
            "dex_source_timestamp",
            "DexScreener provider timestamp",
            (
                dex_freshness.source_timestamp.isoformat()
                if dex_freshness.source_timestamp
                else None
            ),
            dex_freshness.source,
        )

    if unified_report.dex_evidence is not None:
        dex = unified_report.dex_evidence

        _add_evidence(
            catalog,
            "dex_price_usd",
            "DEX USD price",
            dex.price_usd,
            dex.source,
        )

        _add_evidence(
            catalog,
            "dex_liquidity_usd",
            "DEX reported USD liquidity",
            dex.liquidity_usd,
            dex.source,
        )

        _add_evidence(
            catalog,
            "dex_id",
            "DEX identifier",
            dex.dex_id,
            dex.source,
        )

        _add_evidence(
            catalog,
            "dex_pair_address",
            "DEX pool address",
            dex.pair_address,
            dex.source,
        )

    if unified_report.price_comparison is not None:
        comparison = unified_report.price_comparison

        _add_evidence(
            catalog,
            "price_difference_usd",
            "Absolute price difference in USD",
            comparison.difference_usd,
            "Price comparison engine",
        )

        _add_evidence(
            catalog,
            "price_difference_percentage",
            "Price difference percentage",
            comparison.difference_percentage,
            "Price comparison engine",
        )

        _add_evidence(
            catalog,
            "price_tolerance_percentage",
            "Configured price tolerance",
            comparison.tolerance_percentage,
            "Price comparison engine",
        )

        _add_evidence(
            catalog,
            "price_comparison_status",
            "Price comparison result",
            comparison.status,
            "Price comparison engine",
        )

    _add_evidence(
        catalog,
        "unified_completeness",
        "Unified data completeness",
        unified_report.completeness,
        "Unified Integrity Engine",
    )

    _add_evidence(
        catalog,
        "total_historical_observations",
        "Total historical observations",
        historical_report.total_observations,
        "Historical Analysis Engine",
    )

    _add_evidence(
        catalog,
        "expected_monitoring_interval",
        "Configured monitoring interval in seconds",
        historical_report.expected_interval_seconds,
        "Historical Analysis Engine",
    )

    for source_report in historical_report.sources:
        slug = _source_slug(source_report.source)
        source = source_report.source

        historical_fields = [
            (
                "observation_count",
                "Observation count",
                source_report.observation_count,
            ),
            (
                "latest_price_usd",
                "Latest historical price",
                source_report.latest_price_usd,
            ),
            (
                "previous_price_usd",
                "Previous historical price",
                source_report.previous_price_usd,
            ),
            (
                "price_change_usd",
                "Historical price change in USD",
                source_report.price_change_usd,
            ),
            (
                "price_change_percentage",
                "Historical price change percentage",
                source_report.price_change_percentage,
            ),
            (
                "interval_seconds",
                "Interval between recorded observations",
                source_report.interval_seconds,
            ),
            (
                "monitoring_gap_detected",
                "Monitoring gap detection result",
                source_report.monitoring_gap_detected,
            ),
            (
                "historical_status",
                "Historical analysis status",
                source_report.status,
            ),
            (
                "latest_observed_at",
                "Latest recorded observation time",
                source_report.latest_observed_at.isoformat(),
            ),
            (
                "previous_observed_at",
                "Previous recorded observation time",
                (
                    source_report.previous_observed_at.isoformat()
                    if source_report.previous_observed_at
                    else None
                ),
            ),
        ]

        for field_name, label, value in historical_fields:
            _add_evidence(
                catalog,
                f"historical_{slug}_{field_name}",
                label,
                value,
                source,
            )

    for check in unified_report.checks:
        _add_evidence(
            catalog,
            f"integrity_check_{check.check}",
            f"Integrity check: {check.check}",
            check.status,
            "Unified Integrity Engine",
        )

    return catalog


def _contains_prohibited_recommendation(value: str) -> bool:
    pattern = re.compile(
        r"\b("
        r"buy|sell|hold|purchase|"
        r"invest in|recommend buying|recommend selling|"
        r"trade now|open a position|close a position"
        r")\b",
        re.IGNORECASE,
    )

    return pattern.search(value) is not None


def _validate_narrative_text(
    value: str,
    field_name: str,
) -> None:
    if re.search(r"\d", value):
        raise RuntimeError(
            f"AI Analyst included a numeric claim in {field_name}. "
            "Numeric facts must be referenced through the evidence catalog."
        )

    if _contains_prohibited_recommendation(value):
        raise RuntimeError(
            f"AI Analyst included prohibited investment language in {field_name}."
        )


def _category_is_supported(
    category: str,
    unified_report: UnifiedIntegrityReport,
    historical_report: HistoricalAnalysisReport,
) -> bool:
    if category == "price_discrepancy":
        return (
            unified_report.price_comparison is not None
            and unified_report.price_comparison.status == "discrepancy"
        )

    if category == "historical_movement":
        return any(
            source.price_change_percentage is not None
            for source in historical_report.sources
        )

    if category == "monitoring_gap":
        return any(
            source.monitoring_gap_detected is True
            for source in historical_report.sources
        )

    if category == "source_freshness":
        freshness_statuses = [
            unified_report.market_data_freshness.status
        ]

        if unified_report.dex_data_freshness is not None:
            freshness_statuses.append(
                unified_report.dex_data_freshness.status
            )

        return any(
            status in ("unknown", "stale")
            for status in freshness_statuses
        )

    if category == "data_quality":
        return any(
            check.status in ("warning", "not_performed")
            for check in unified_report.checks
        ) or any(
            source.status == "insufficient_history"
            for source in historical_report.sources
        )

    if category == "insufficient_evidence":
        return (
            historical_report.total_observations < 2
            or unified_report.price_comparison is None
            or any(
                source.status == "insufficient_history"
                for source in historical_report.sources
            )
        )

    return False


def remove_unsupported_findings(
    content: Any,
    unified_report: UnifiedIntegrityReport,
    historical_report: HistoricalAnalysisReport,
) -> list[str]:
    retained_findings = []
    removed_categories = []

    for finding in content.findings:
        if _category_is_supported(
            finding.category,
            unified_report,
            historical_report,
        ):
            retained_findings.append(finding)
        else:
            removed_categories.append(finding.category)

    content.findings = retained_findings

    return removed_categories


def _required_categories(
    unified_report: UnifiedIntegrityReport,
    historical_report: HistoricalAnalysisReport,
) -> set[str]:
    required = set()

    if (
        unified_report.price_comparison is not None
        and unified_report.price_comparison.status == "discrepancy"
    ):
        required.add("price_discrepancy")

    if any(
        source.monitoring_gap_detected is True
        for source in historical_report.sources
    ):
        required.add("monitoring_gap")

    freshness_statuses = [
        unified_report.market_data_freshness.status
    ]

    if unified_report.dex_data_freshness is not None:
        freshness_statuses.append(
            unified_report.dex_data_freshness.status
        )

    if any(
        status in ("unknown", "stale")
        for status in freshness_statuses
    ):
        required.add("source_freshness")

    return required


def derive_overall_assessment(
    unified_report: UnifiedIntegrityReport,
    historical_report: HistoricalAnalysisReport,
) -> str:
    has_price_discrepancy = (
        unified_report.price_verification_status == "discrepancy"
    )

    has_monitoring_gap = any(
        source.monitoring_gap_detected is True
        for source in historical_report.sources
    )

    has_warning = any(
        check.status == "warning"
        for check in unified_report.checks
    )

    has_stale_source = (
        unified_report.market_data_freshness.status == "stale"
        or (
            unified_report.dex_data_freshness is not None
            and unified_report.dex_data_freshness.status == "stale"
        )
    )

    if (
        has_price_discrepancy
        or has_monitoring_gap
        or has_warning
        or has_stale_source
    ):
        return "review_required"

    has_unknown_freshness = (
        unified_report.market_data_freshness.status == "unknown"
        or (
            unified_report.dex_data_freshness is not None
            and unified_report.dex_data_freshness.status == "unknown"
        )
    )

    has_insufficient_history = (
        historical_report.total_observations < 2
        or any(
            source.status == "insufficient_history"
            for source in historical_report.sources
        )
    )

    if (
        has_unknown_freshness
        or has_insufficient_history
        or unified_report.price_verification_status == "not_performed"
    ):
        return "insufficient_evidence"

    return "healthy"


def validate_agent_content(
    content: Any,
    evidence_catalog: list[EvidenceItem],
    unified_report: UnifiedIntegrityReport,
    historical_report: HistoricalAnalysisReport,
) -> str:
    allowed_evidence_ids = {
        item.evidence_id
        for item in evidence_catalog
    }

    _validate_narrative_text(
        content.summary,
        "summary",
    )

    for limitation in content.limitations:
        _validate_narrative_text(
            limitation,
            "limitations",
        )

    seen_categories = set()

    for finding in content.findings:
        if finding.category in seen_categories:
            raise RuntimeError(
                "AI Analyst returned duplicate finding categories."
            )

        seen_categories.add(finding.category)

        _validate_narrative_text(
            finding.title,
            "finding title",
        )

        _validate_narrative_text(
            finding.explanation,
            "finding explanation",
        )

        if not _category_is_supported(
            finding.category,
            unified_report,
            historical_report,
        ):
            raise RuntimeError(
                f"AI Analyst returned an unsupported finding category: "
                f"{finding.category}."
            )

        if not finding.evidence:
            raise RuntimeError(
                f"Finding {finding.category} has no evidence references."
            )

        for evidence_id in finding.evidence:
            if evidence_id not in allowed_evidence_ids:
                raise RuntimeError(
                    f"AI Analyst referenced unknown evidence ID: {evidence_id}."
                )

    missing_categories = (
        _required_categories(
            unified_report,
            historical_report,
        )
        - seen_categories
    )

    if missing_categories:
        missing = ", ".join(sorted(missing_categories))

        raise RuntimeError(
            f"AI Analyst omitted required evidence categories: {missing}."
        )

    return derive_overall_assessment(
        unified_report,
        historical_report,
    )
