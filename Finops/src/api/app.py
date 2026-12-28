"""FastAPI backend serving FinOpsFlow DuckDB marts and anomaly alerts."""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from src.api.queries import (
    fetch_anomalies,
    fetch_daily_spend,
    fetch_kpis,
    fetch_sankey_flow,
    fetch_service_breakdown,
    fetch_unit_economics,
    fetch_waterfall_breakdown,
    get_db_path,
)

app = FastAPI(
    title="FinOpsFlow API",
    version="1.0.0",
    description="Cloud Cost Intelligence, FOCUS 1.0 Spend Flow & Unit Economics API",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "service": "FinOpsFlow API",
        "docs": "/docs",
        "health": "/api/health",
    }


@app.get("/api/health")
def health_check() -> dict[str, object]:
    db_path = get_db_path()
    return {
        "status": "ok",
        "database_exists": db_path.exists(),
        "database_path": str(db_path),
    }


@app.get("/api/kpis")
def get_kpis(
    provider: str | None = Query(default=None),
    business_unit: str | None = Query(default=None),
) -> dict[str, object]:
    try:
        return fetch_kpis(provider=provider, business_unit=business_unit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/spend/daily")
def get_daily_spend(
    provider: str | None = Query(default=None),
    business_unit: str | None = Query(default=None),
) -> list[dict[str, object]]:
    try:
        return fetch_daily_spend(provider=provider, business_unit=business_unit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/spend/sankey")
def get_sankey_flow(
    provider: str | None = Query(default=None),
    business_unit: str | None = Query(default=None),
) -> dict[str, object]:
    try:
        return fetch_sankey_flow(provider=provider, business_unit=business_unit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/spend/waterfall")
def get_waterfall_breakdown(
    provider: str | None = Query(default=None),
    business_unit: str | None = Query(default=None),
) -> list[dict[str, object]]:
    try:
        return fetch_waterfall_breakdown(provider=provider, business_unit=business_unit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/spend/services")
def get_service_breakdown(
    provider: str | None = Query(default=None),
    business_unit: str | None = Query(default=None),
) -> list[dict[str, object]]:
    try:
        return fetch_service_breakdown(provider=provider, business_unit=business_unit)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/unit-economics")
def get_unit_economics() -> list[dict[str, object]]:
    try:
        return fetch_unit_economics()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/anomalies")
def get_anomalies(only_flagged: bool = Query(default=True)) -> list[dict[str, object]]:
    try:
        return fetch_anomalies(only_flagged=only_flagged)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
