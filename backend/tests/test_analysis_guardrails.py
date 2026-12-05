from types import SimpleNamespace

import pytest

from backend.app.agents.analysis_guardrails import (
    EvidenceItem,
    derive_overall_assessment,
    remove_unsupported_findings,
    validate_agent_content,
)


def make_reports():
    unified_report = SimpleNamespace(
        market_data_freshness=SimpleNamespace(status="unknown"),
        dex_data_freshness=SimpleNamespace(status="unknown"),
        price_comparison=SimpleNamespace(status="discrepancy"),
        price_verification_status="discrepancy",
        checks=[
            SimpleNamespace(status="passed"),
        ],
    )

    historical_report = SimpleNamespace(
        total_observations=4,
        sources=[
            SimpleNamespace(
                source="DexScreener",
                price_change_percentage=-0.47,
                monitoring_gap_detected=True,
                status="gap_detected",
            ),
            SimpleNamespace(
                source="CoinGecko",
                price_change_percentage=0,
                monitoring_gap_detected=True,
                status="gap_detected",
            ),
        ],
    )

    evidence_catalog = [
        EvidenceItem(
            evidence_id="price_comparison_status",
            label="Price comparison result",
            value="discrepancy",
            source="Price comparison engine",
        ),
        EvidenceItem(
            evidence_id="historical_dexscreener_monitoring_gap_detected",
            label="DEX monitoring gap",
            value="True",
            source="DexScreener",
        ),
        EvidenceItem(
            evidence_id="coingecko_freshness_status",
            label="CoinGecko freshness status",
            value="unknown",
            source="CoinGecko",
        ),
    ]

    return unified_report, historical_report, evidence_catalog


def make_content():
    return SimpleNamespace(
        summary=(
            "The reports show a cross-source price discrepancy, "
            "recording gaps, and unknown source freshness."
        ),
        findings=[
            SimpleNamespace(
                category="price_discrepancy",
                title="Cross-source price discrepancy",
                explanation=(
                    "The reported prices differ beyond the configured tolerance."
                ),
                evidence=["price_comparison_status"],
            ),
            SimpleNamespace(
                category="monitoring_gap",
                title="Historical recording gap",
                explanation=(
                    "SignalLedger recorded gaps between historical observations."
                ),
                evidence=[
                    "historical_dexscreener_monitoring_gap_detected"
                ],
            ),
            SimpleNamespace(
                category="source_freshness",
                title="Source freshness is unknown",
                explanation=(
                    "Provider update timestamps are unavailable in the reports."
                ),
                evidence=["coingecko_freshness_status"],
            ),
        ],
        limitations=[
            "The available evidence cannot identify which price source is incorrect.",
        ],
    )


def test_accepts_valid_evidence_grounded_analysis():
    unified, historical, catalog = make_reports()

    result = validate_agent_content(
        make_content(),
        catalog,
        unified,
        historical,
    )

    assert result == "review_required"


def test_rejects_numeric_claim_in_summary():
    unified, historical, catalog = make_reports()
    content = make_content()
    content.summary = "The price difference is 2 percent."

    with pytest.raises(RuntimeError, match="numeric claim"):
        validate_agent_content(
            content,
            catalog,
            unified,
            historical,
        )


def test_rejects_prohibited_investment_language():
    unified, historical, catalog = make_reports()
    content = make_content()
    content.findings[0].title = "Buy this token"

    with pytest.raises(RuntimeError, match="investment language"):
        validate_agent_content(
            content,
            catalog,
            unified,
            historical,
        )


def test_rejects_unknown_evidence_id():
    unified, historical, catalog = make_reports()
    content = make_content()
    content.findings[0].evidence = ["invented_evidence"]

    with pytest.raises(RuntimeError, match="unknown evidence ID"):
        validate_agent_content(
            content,
            catalog,
            unified,
            historical,
        )


def test_rejects_unsupported_finding_category():
    unified, historical, catalog = make_reports()
    content = make_content()
    content.findings[0].category = "data_quality"

    with pytest.raises(RuntimeError, match="unsupported finding category"):
        validate_agent_content(
            content,
            catalog,
            unified,
            historical,
        )


def test_rejects_duplicate_finding_categories():
    unified, historical, catalog = make_reports()
    content = make_content()
    content.findings[1].category = "price_discrepancy"

    with pytest.raises(RuntimeError, match="duplicate finding categories"):
        validate_agent_content(
            content,
            catalog,
            unified,
            historical,
        )


def test_rejects_missing_required_finding_categories():
    unified, historical, catalog = make_reports()
    content = make_content()
    content.findings = content.findings[:1]

    with pytest.raises(RuntimeError, match="omitted required evidence categories"):
        validate_agent_content(
            content,
            catalog,
            unified,
            historical,
        )


def test_derives_insufficient_evidence_when_freshness_is_unknown():
    unified, historical, _ = make_reports()

    unified.price_comparison = SimpleNamespace(status="within_tolerance")
    unified.price_verification_status = "within_tolerance"

    for source in historical.sources:
        source.monitoring_gap_detected = False

    result = derive_overall_assessment(
        unified,
        historical,
    )

    assert result == "insufficient_evidence"


def test_derives_review_required_when_monitoring_gap_exists():
    unified, historical, _ = make_reports()

    unified.price_comparison = SimpleNamespace(status="within_tolerance")
    unified.price_verification_status = "within_tolerance"

    for source in historical.sources:
        source.monitoring_gap_detected = True

    result = derive_overall_assessment(
        unified,
        historical,
    )

    assert result == "review_required"


def test_removes_unsupported_insufficient_evidence_finding():
    unified, historical, _ = make_reports()
    content = make_content()
    content.findings.append(
        SimpleNamespace(
            category="insufficient_evidence",
        )
    )

    removed = remove_unsupported_findings(
        content,
        unified,
        historical,
    )

    assert removed == ["insufficient_evidence"]
    assert "insufficient_evidence" not in [
        finding.category for finding in content.findings
    ]
    assert "source_freshness" in [
        finding.category for finding in content.findings
    ]


def test_retains_supported_insufficient_evidence_finding():
    unified, historical, _ = make_reports()
    historical.total_observations = 1
    content = make_content()
    content.findings.append(
        SimpleNamespace(
            category="insufficient_evidence",
        )
    )

    removed = remove_unsupported_findings(
        content,
        unified,
        historical,
    )

    assert removed == []
    assert "insufficient_evidence" in [
        finding.category for finding in content.findings
    ]
