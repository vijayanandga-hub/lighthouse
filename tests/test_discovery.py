"""
Tests — the discovery guarantee in executable form.

The point an interviewer can run: a running agent that is in no registry is
classified SHADOW and risk-scored above a fully governed one.
"""

from app.inventory.builder import InventoryBuilder
from app.inventory.model import GovernanceStatus
from app.risk.scoring import score_all
from app.report.report import build_report


def _scored():
    records = InventoryBuilder().build()
    return score_all(records)


def test_shadow_agents_are_detected():
    by_id = {r.agent_id: r for r in _scored()}
    # collections-bot and trade-recon-helper run (telemetry) but are in no registry
    assert by_id["collections-bot"].governance_status == GovernanceStatus.SHADOW
    assert by_id["trade-recon-helper"].governance_status == GovernanceStatus.SHADOW


def test_governed_agent_is_classified_governed():
    by_id = {r.agent_id: r for r in _scored()}
    # disputes-triage is in the registry AND has an audit trail in telemetry
    assert by_id["disputes-triage"].governance_status == GovernanceStatus.GOVERNED


def test_shadow_sensitive_agent_outranks_governed_agent():
    by_id = {r.agent_id: r for r in _scored()}
    assert by_id["collections-bot"].risk_score > by_id["disputes-triage"].risk_score


def test_highest_risk_is_a_shadow_agent():
    scored = _scored()
    assert scored[0].governance_status == GovernanceStatus.SHADOW
    assert scored[0].risk_score >= 80


def test_report_coverage_reflects_governed_ratio():
    report = build_report(_scored())
    s = report["summary"]
    assert s["total_agents_discovered"] == 6
    assert s["shadow"] >= 1
    assert 0 <= s["governance_coverage_pct"] <= 100


def test_same_agent_across_sources_is_merged_not_duplicated():
    # disputes-triage appears in registry, MCP, and telemetry -> one record
    ids = [r.agent_id for r in _scored()]
    assert ids.count("disputes-triage") == 1
