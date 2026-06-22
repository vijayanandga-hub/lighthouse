# ADR 0002 — Transparent, rule-based risk scoring

## Status
Accepted

## Context
Each discovered agent needs a risk score so a finite governance team can triage
thousands of agents. The score must be defensible to a risk committee — in a
regulated institution you have to explain *why* an agent is flagged.

## Decision
Risk is a transparent, additive rule set, not a learned black box. Points accrue
from governance status (shadow > registered-only > governed), data sensitivity
(financial/PII weighted highest), absence of an audit trail, and possession of
side-effecting tools. Every record carries the human-readable factors that
produced its score.

## Consequences
- Any score can be explained in one sentence per factor — audit-ready.
- The weights are explicit and tunable per institution's risk appetite.
- It is intentionally conservative: a learned model might score "better" but
  could not be defended to a regulator, which defeats the purpose.
