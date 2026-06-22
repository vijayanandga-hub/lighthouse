# ADR 0003 — Stub-first, runnable with zero dependencies

## Status
Accepted

## Context
A discovery tool naturally wants to reach live registries, MCP endpoints, and a
telemetry backend. That would make it impossible for a reviewer to run without
standing up infrastructure.

## Decision
Every scanner runs against local fixture data by default. The scanner interface
is identical to a live implementation; each scanner documents exactly where its
real connection would go. The full pipeline — discovery, merge, classification,
scoring, reporting — runs end-to-end offline.

## Consequences
- Anyone can clone and run it in seconds; the logic is fully demonstrable.
- The fixtures are designed to contain a realistic shadow-agent scenario.
- Swapping a fixture scanner for a live one is isolated to that one class.
