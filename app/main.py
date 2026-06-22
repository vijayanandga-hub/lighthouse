"""
Lighthouse entrypoints — both a CLI and a small FastAPI service.

  CLI:   python -m app.main            (prints the governance-gap report)
  API:   uvicorn app.main:api          (GET /scan returns the report as JSON)
"""
from __future__ import annotations

from app.inventory.builder import InventoryBuilder
from app.risk.scoring import score_all
from app.report.report import build_report, render_text


def run_scan() -> dict:
    records = InventoryBuilder().build()
    records = score_all(records)
    return build_report(records)


# ---- FastAPI (optional) ----
try:
    from fastapi import FastAPI
    api = FastAPI(title="Lighthouse — Agent Discovery", version="0.1.0")

    @api.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @api.get("/scan")
    def scan() -> dict:
        return run_scan()
except ImportError:  # FastAPI not installed -> CLI still works
    api = None


if __name__ == "__main__":
    print(render_text(run_scan()))
