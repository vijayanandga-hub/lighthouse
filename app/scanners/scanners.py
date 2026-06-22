"""
Discovery scanners
==================

Each scanner finds agents through a different vector and returns AgentRecords.
The inventory merges across them. Three vectors are implemented, mirroring how
real agent-discovery platforms work:

  1. RegistryScanner   — agents an org *says* it has (a registry/catalog API)
  2. McpEndpointScanner — agents/tools exposed on live MCP server endpoints
  3. TelemetryScanner   — agents inferred from runtime traces (OpenTelemetry-style)

The interesting discovery is the *difference*: an agent seen in telemetry but
absent from the registry is a SHADOW agent — the highest-risk finding.

All scanners run against local fixture data by default (stub mode) so the whole
tool runs with no external systems. Each scanner documents where its real
implementation would connect.
"""

from __future__ import annotations

import abc
import json
from pathlib import Path

from app.inventory.model import AgentRecord, DataSensitivity

_DATA = Path(__file__).resolve().parents[2] / "data"


class Scanner(abc.ABC):
    name: str

    @abc.abstractmethod
    def scan(self) -> list[AgentRecord]:
        ...


def _load(fixture: str) -> list[dict]:
    return json.loads((_DATA / fixture).read_text())


def _sensitivities(values: list[str]) -> list[DataSensitivity]:
    return [DataSensitivity(v) for v in values]


class RegistryScanner(Scanner):
    """Agents the organisation has formally registered.
    Real impl: call the agent registry / catalog API (e.g. Bedrock AgentCore,
    Gemini Agent Registry) and read the AgentCards."""
    name = "registry"

    def scan(self) -> list[AgentRecord]:
        records = []
        for a in _load("registry_fixture.json"):
            records.append(AgentRecord(
                agent_id=a["agent_id"], name=a["name"],
                discovered_via=[self.name], tools=a.get("tools", []),
                data_access=_sensitivities(a.get("data_access", [])),
                in_registry=True, owner=a.get("owner")))
        return records


class McpEndpointScanner(Scanner):
    """Agents/tools exposed on reachable MCP server endpoints.
    Real impl: probe known MCP endpoints, read their advertised tool schemas."""
    name = "mcp_endpoint"

    def scan(self) -> list[AgentRecord]:
        records = []
        for a in _load("mcp_fixture.json"):
            records.append(AgentRecord(
                agent_id=a["agent_id"], name=a["name"],
                discovered_via=[self.name], tools=a.get("tools", []),
                data_access=_sensitivities(a.get("data_access", []))))
        return records


class TelemetryScanner(Scanner):
    """Agents inferred from runtime traces — this is how shadow agents surface.
    Real impl: query an OpenTelemetry backend for LLM/agent spans and group by
    service. The presence of an audit-log span is what distinguishes a governed
    agent from one merely running."""
    name = "telemetry"

    def scan(self) -> list[AgentRecord]:
        records = []
        for a in _load("telemetry_fixture.json"):
            records.append(AgentRecord(
                agent_id=a["agent_id"], name=a["name"],
                discovered_via=[self.name], tools=a.get("tools", []),
                data_access=_sensitivities(a.get("data_access", [])),
                has_audit_trail=a.get("has_audit_trail", False)))
        return records


ALL_SCANNERS: list[Scanner] = [RegistryScanner(), McpEndpointScanner(), TelemetryScanner()]
