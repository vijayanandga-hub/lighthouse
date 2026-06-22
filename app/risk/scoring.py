"""
Risk scoring
============

Assigns each discovered agent a 0-100 risk score and a list of human-readable
risk factors. The scoring is deliberately transparent and rule-based, not a
black box — in a regulated setting you must be able to explain *why* an agent
scored high.

Risk rises with: being a shadow agent, touching sensitive data, lacking an audit
trail, and holding side-effecting tools (things that can act on the outside
world, e.g. send/notify/write). The combination is what matters — a shadow agent
that touches financial data AND can send messages with no audit trail is the
nightmare case and should top the report.
"""

from __future__ import annotations

from app.inventory.model import AgentRecord, GovernanceStatus, DataSensitivity

# Heuristic: an agent that can only *read* is far less dangerous than one that can
# *act* on the outside world. We infer "can act" from tool names because shadow
# agents — the ones we most want to catch — by definition never declared their
# capabilities anywhere. Name-matching is deliberately blunt and errs toward
# flagging, which is the safe direction for a discovery tool. A production version
# would use a tool's declared schema where one exists.
_SIDE_EFFECT_HINTS = ("send", "sms", "email", "write", "post", "exec", "delete", "transfer")

# Data-sensitivity weights. The ordering matters more than the absolute values:
# financial and PII dominate so any agent touching customer-impacting data floats
# to the top regardless of its other attributes. INTERNAL stays low but non-zero
# so a purely internal agent still registers a small footprint. These weights are
# the institution's risk appetite expressed as numbers — meant to be tuned per
# organisation, which is why they live in one place.
_DATA_WEIGHT = {
    DataSensitivity.NONE: 0,
    DataSensitivity.INTERNAL: 10,
    DataSensitivity.PII: 30,
    DataSensitivity.FINANCIAL: 35,
}


def score(rec: AgentRecord) -> AgentRecord:
    # Additive model: each risk dimension contributes points independently, so the
    # final score reflects how many ways an agent is exposed, not just its single
    # worst trait. We also accumulate a parallel list of `factors` — every point
    # added is justified by a human-readable line, so the score is never a bare
    # number a risk committee has to take on faith.
    points = 0
    factors: list[str] = []

    # Governance status is the heaviest single factor: a shadow agent is the whole
    # reason this tool exists. REGISTERED_ONLY is a milder concern — known, but
    # operating without runtime evidence — so it earns fewer points.
    if rec.governance_status == GovernanceStatus.SHADOW:
        points += 40
        factors.append("Shadow agent — running but in no registry")
    elif rec.governance_status == GovernanceStatus.REGISTERED_ONLY:
        points += 15
        factors.append("Registered but no runtime audit trail")

    # Scored separately from governance status so that even a registered agent is
    # penalised if there is no audit trail on what it actually did. The two
    # signals overlap but are not the same: registration is a declaration, an
    # audit trail is evidence.
    if not rec.has_audit_trail:
        points += 15
        factors.append("No audit trail on observed activity")

    # Use the single highest sensitivity rather than summing, so an agent touching
    # both PII and financial data isn't double-counted into an inflated score — the
    # worst data it can reach is what defines the blast radius.
    if rec.data_access:
        top = max(rec.data_access, key=lambda s: _DATA_WEIGHT[s])
        points += _DATA_WEIGHT[top]
        # Only surface data access as a *factor* when it's genuinely sensitive;
        # listing "accesses internal data" as a risk factor would be noise.
        if _DATA_WEIGHT[top] >= 30:
            factors.append(f"Accesses {top.value} data")

    side_effect_tools = [t for t in rec.tools
                         if any(h in t.lower() for h in _SIDE_EFFECT_HINTS)]
    if side_effect_tools:
        points += 15
        factors.append(f"Holds side-effecting tools: {', '.join(side_effect_tools)}")

    # A missing owner only matters for ungoverned agents — a governed agent is
    # accountable through its governance regardless of the owner field, so we don't
    # penalise it here and avoid a misleading factor on an otherwise-clean record.
    if not rec.owner and rec.governance_status != GovernanceStatus.GOVERNED:
        points += 5
        factors.append("No named owner")

    # Cap at 100 so the score reads as an intuitive 0-100 severity, even though the
    # raw points of a worst-case agent can exceed that.
    rec.risk_score = min(points, 100)
    rec.risk_factors = factors
    return rec


def score_all(records: list[AgentRecord]) -> list[AgentRecord]:
    # Sort descending so the report leads with the agents that need attention
    # first — the triage order a governance team would actually work down.
    scored = [score(r) for r in records]
    scored.sort(key=lambda r: r.risk_score, reverse=True)
    return scored
