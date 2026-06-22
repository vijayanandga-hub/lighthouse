"""
Domain model
============

An AgentRecord is the unified representation of a discovered agent, regardless of
which source it was found through. The whole point of the inventory is that an
agent found via an MCP endpoint and an agent found in OpenTelemetry traces
collapse into one record with one risk score.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from enum import Enum


class GovernanceStatus(str, Enum):
    GOVERNED = "governed"          # registered AND has an audit trail
    REGISTERED_ONLY = "registered" # in a registry but no runtime audit evidence
    SHADOW = "shadow"              # found in the wild, in no registry — the risk

class DataSensitivity(str, Enum):
    NONE = "none"
    INTERNAL = "internal"
    PII = "pii"
    FINANCIAL = "financial"


@dataclass
class AgentRecord:
    agent_id: str
    name: str
    discovered_via: list[str] = field(default_factory=list)
    tools: list[str] = field(default_factory=list)
    data_access: list[DataSensitivity] = field(default_factory=list)
    # Both default to the *worse* assumption: an agent is presumed ungoverned
    # until a scanner proves otherwise. A discovery tool should fail safe — the
    # cost of wrongly flagging a benign agent is a moment of triage; the cost of
    # wrongly clearing a risky one is an ungoverned agent left running.
    has_audit_trail: bool = False
    in_registry: bool = False
    owner: str | None = None
    governance_status: GovernanceStatus = GovernanceStatus.SHADOW
    risk_score: int = 0
    risk_factors: list[str] = field(default_factory=list)

    def merge(self, other: "AgentRecord") -> None:
        """Fold a second sighting of the same agent into this record.

        The merge is deliberately *union/OR* across every dimension, never
        overwrite. The reasoning: each scanner sees a partial truth, and the
        safest combined picture is the most complete one. If telemetry saw an
        audit trail but the registry entry didn't mention one, the agent *does*
        have a trail — so we OR the booleans. If one source saw an extra tool the
        others missed, that tool is real — so we union the lists. Taking the union
        means we never lose a capability or a data-access fact just because one
        scanner was blind to it, which is exactly the failure that would let a
        risky agent look safe."""
        self.discovered_via = sorted(set(self.discovered_via) | set(other.discovered_via))
        self.tools = sorted(set(self.tools) | set(other.tools))
        self.data_access = list({*self.data_access, *other.data_access})
        self.has_audit_trail = self.has_audit_trail or other.has_audit_trail
        self.in_registry = self.in_registry or other.in_registry
        # Keep the first non-null owner we learn; ownership rarely conflicts and
        # the first source to name one is as good as any.
        self.owner = self.owner or other.owner

    def to_dict(self) -> dict:
        d = asdict(self)
        d["data_access"] = [s.value for s in self.data_access]
        d["governance_status"] = self.governance_status.value
        return d
