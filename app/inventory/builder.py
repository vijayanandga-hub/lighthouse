"""
Inventory builder
=================

Runs every scanner, merges sightings of the same agent into one record, and
classifies each agent's governance status. The classification is the core
insight of the tool:

  - SHADOW          : seen running (telemetry/MCP) but NOT in the registry
  - REGISTERED_ONLY : in the registry but no runtime audit evidence
  - GOVERNED        : in the registry AND has an audit trail
"""

from __future__ import annotations

from app.inventory.model import AgentRecord, GovernanceStatus
from app.scanners.scanners import ALL_SCANNERS, Scanner


class InventoryBuilder:
    def __init__(self, scanners: list[Scanner] | None = None) -> None:
        self._scanners = scanners if scanners is not None else ALL_SCANNERS

    def build(self) -> list[AgentRecord]:
        # Key by agent_id so the same agent seen by multiple scanners collapses
        # into one record. This dict-keyed merge is the heart of the tool: the
        # governance gap only becomes visible once a single agent's sightings from
        # different sources are reconciled into one view.
        merged: dict[str, AgentRecord] = {}
        for scanner in self._scanners:
            for rec in scanner.scan():
                if rec.agent_id in merged:
                    merged[rec.agent_id].merge(rec)
                else:
                    merged[rec.agent_id] = rec

        # Classify only after all sightings are merged — classifying earlier would
        # judge an agent on partial information from a single scanner.
        for rec in merged.values():
            rec.governance_status = self._classify(rec)
        return list(merged.values())

    @staticmethod
    def _classify(rec: AgentRecord) -> GovernanceStatus:
        # Order is deliberate. Registry-absence is checked first because it's the
        # disqualifying condition: no matter what else is true, an agent in no
        # registry is shadow. Only among registered agents does the audit trail
        # decide between fully GOVERNED and merely REGISTERED_ONLY.
        if not rec.in_registry:
            return GovernanceStatus.SHADOW
        if rec.has_audit_trail:
            return GovernanceStatus.GOVERNED
        return GovernanceStatus.REGISTERED_ONLY
