# Lighthouse — AI Agent Discovery & Governance-Gap Scanner for BFSI

*Finds the agents nobody registered. In a regulated estate, the agents that went dark are the real exposure.*

Lighthouse discovers AI agents running across an enterprise through multiple
independent vectors, merges them into a single inventory, and **risk-scores every
agent by data access and governance gaps** — surfacing the shadow agents that no
registry knows about and no control plane governs.

> You cannot govern an agent you don't know exists. As agent fleets scale from
> dozens to thousands, the highest-risk agents are the ones in no inventory yet.
> Lighthouse is built to find them.

---

## The problem

A registry tells you which agents you *declared*. It says nothing about the agent
a team stood up last month that touches customer PII, can send SMS, and has no
audit trail. Lighthouse is built on one idea: **discover agents from how they
actually behave, then treat the gap between "running" and "governed" as the
signal that matters.**

---

## How it works

```
 Registry API ─┐
 MCP endpoints ─┼─▶  Inventory  ─▶  Classify  ─▶  Risk score  ─▶  Governance-gap
 Telemetry ─────┘     (merge)      governance     (explainable)      report
                                     status
```

Three discovery scanners, each a different vector:

| Scanner | Finds | Real-world source |
|---------|-------|-------------------|
| Registry | Agents the org declared | Agent registry / catalog API |
| MCP endpoint | Agents/tools exposed on live endpoints | MCP server probes |
| Telemetry | Agents inferred from runtime traces | OpenTelemetry agent spans |

An agent seen in **telemetry** but absent from the **registry** is a **shadow
agent** — the headline finding.

### Governance classification

- **GOVERNED** — in the registry *and* has an audit trail
- **REGISTERED_ONLY** — declared, but no runtime audit evidence
- **SHADOW** — running, but in no registry at all

### Risk scoring (transparent, not a black box)

Points accrue from shadow status, sensitive-data access (financial/PII weighted
highest), missing audit trail, and side-effecting tools (things that can *act* —
send, write, transfer). Every score ships with the human-readable factors behind
it, so it's defensible to a risk committee.

---

## Run it

Runs fully offline against fixture data — no live systems, no credentials.

```bash
pip install -r requirements.txt
python -m app.main          # prints the governance-gap report
# or
uvicorn app.main:api        # GET /scan returns the report as JSON
pytest                      # the discovery + scoring tests
```

### Example output

```
Agents discovered : 6
Governed          : 1
SHADOW (ungoverned): 3
Governance coverage: 16.7%

TOP RISKS
[100] Collections Outreach Bot (shadow)
        - Shadow agent — running but in no registry
        - No audit trail on observed activity
        - Accesses financial data
        - Holds side-effecting tools: sms-send
        - No named owner
```

---

## What to read first

1. `docs/adr/0001-discovery-over-registration.md` — why discovery beats registration
2. `app/scanners/scanners.py` — the three discovery vectors
3. `app/inventory/builder.py` — merge + governance classification
4. `app/risk/scoring.py` — the explainable risk engine
5. `tests/test_discovery.py` — proof a shadow agent outranks a governed one

## Tests

`pytest` proves the core guarantee: an agent running but absent from the registry
is classified SHADOW and scored above a fully governed agent.
