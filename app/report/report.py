"""
Governance-gap report
=====================

Turns the scored inventory into the artifact a Head of Architecture or risk
committee actually wants: how many agents are running, how many are ungoverned,
which sensitive-data agents have no controls, and a ranked remediation list.
"""

from __future__ import annotations

from app.inventory.model import AgentRecord, GovernanceStatus


def build_report(records: list[AgentRecord]) -> dict:
    total = len(records)
    shadow = [r for r in records if r.governance_status == GovernanceStatus.SHADOW]
    registered_only = [r for r in records
                       if r.governance_status == GovernanceStatus.REGISTERED_ONLY]
    governed = [r for r in records if r.governance_status == GovernanceStatus.GOVERNED]
    high_risk = [r for r in records if r.risk_score >= 60]

    # Coverage counts ONLY fully governed agents — registered-only deliberately
    # does not count as "covered". An agent that's in a registry but has no audit
    # trail is a paper control, not a real one, and a coverage metric that counted
    # it would flatter the org's true posture. The threshold of 60 for "high risk"
    # is the point at which an agent has at least two compounding risk factors.
    coverage = round(len(governed) / total * 100, 1) if total else 0.0

    return {
        "summary": {
            "total_agents_discovered": total,
            "governed": len(governed),
            "registered_only": len(registered_only),
            "shadow": len(shadow),
            "governance_coverage_pct": coverage,
            "high_risk_count": len(high_risk),
        },
        "top_risks": [
            {"agent_id": r.agent_id, "name": r.name, "risk_score": r.risk_score,
             "status": r.governance_status.value, "factors": r.risk_factors}
            for r in records[:5]
        ],
        "inventory": [r.to_dict() for r in records],
    }


def render_text(report: dict) -> str:
    s = report["summary"]
    lines = [
        "LIGHTHOUSE — Agent Discovery & Governance-Gap Report",
        "=" * 54,
        f"Agents discovered : {s['total_agents_discovered']}",
        f"Governed          : {s['governed']}",
        f"Registered only   : {s['registered_only']}",
        f"SHADOW (ungoverned): {s['shadow']}",
        f"Governance coverage: {s['governance_coverage_pct']}%",
        f"High-risk (>=60)  : {s['high_risk_count']}",
        "",
        "TOP RISKS",
        "-" * 54,
    ]
    for r in report["top_risks"]:
        lines.append(f"[{r['risk_score']:>3}] {r['name']} ({r['status']})")
        for f in r["factors"]:
            lines.append(f"        - {f}")
    return "\n".join(lines)
