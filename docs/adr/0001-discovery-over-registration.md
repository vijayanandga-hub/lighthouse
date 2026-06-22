# ADR 0001 — Discovery over registration

## Status
Accepted

## Context
A registry catalogs the agents an organisation *knows* it has. But in a large
enterprise a significant share of production AI is unmapped — agents stood up by
individual teams that were never registered. Those ungoverned agents are the
highest-risk surface precisely because no control plane knows they exist.

## Decision
Lighthouse does not trust the registry as the source of truth. It discovers
agents through multiple independent vectors (registry API, live MCP endpoints,
runtime telemetry) and treats the **difference** between "running" and
"registered" as the primary signal. An agent observed running that is absent from
the registry is classified SHADOW.

## Consequences
- The tool surfaces the agents that matter most — the ones nobody declared.
- It requires more than one data source; a single source cannot reveal a gap.
- Discovery is never "done": new scanners can be added behind the Scanner
  interface without touching the inventory or scoring logic.
