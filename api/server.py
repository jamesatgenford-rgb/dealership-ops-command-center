import json
import os
from typing import List, Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from core.repository import LeadRepository
from core.desking import compute_monthly_payment
from core.inventory_rules import filter_curated_new_inventory
from core.telemetry import INCIDENTS_PATH, TELEMETRY_LOG_PATH, track_execution
import deal_miner

app = FastAPI(
    title="Dealership Operations & Acquisition API",
    description="REST microservice exposing CRM lead pipelines, desking payment math, valuation heuristics, and live system telemetry.",
    version="2.0.0",
)

DEFAULT_DB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "team_crm.db")


class DeskingRequest(BaseModel):
    vehicle_price: float = Field(..., gt=0, description="Selling price in USD")
    down_payment: float = Field(0.0, ge=0, description="Cash down + net trade equity")
    apr: float = Field(6.99, ge=0, le=35.0, description="Annual Percentage Rate (%)")
    term_months: int = Field(72, ge=12, le=96, description="Loan term in months")
    tax_rate: float = Field(0.06, ge=0, le=0.15, description="State sales tax rate (WV = 6%)")
    doc_fee: float = Field(499.0, ge=0, description="Dealer documentation fee")


class DeskingResponse(BaseModel):
    amount_financed: float
    monthly_payment: float
    total_interest: float
    term_months: int
    apr: float


class ValuationRequest(BaseModel):
    title: str = Field(..., min_length=3, json_schema_extra={"example": "2022 Ford F-250 Super Duty Lariat"})
    ask_price: int = Field(..., gt=0, json_schema_extra={"example": 42000})
    miles: int = Field(65000, ge=0, json_schema_extra={"example": 48000})


@app.get("/api/v1/health")
@track_execution("fastapi", "health_check")
def health_check():
    """Real-time service health and observability summary."""
    metrics_count = 0
    if os.path.exists(TELEMETRY_LOG_PATH):
        with open(TELEMETRY_LOG_PATH, "r", encoding="utf-8") as f:
            metrics_count = sum(1 for line in f if line.strip())

    open_incidents = 0
    if os.path.exists(INCIDENTS_PATH):
        try:
            with open(INCIDENTS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    open_incidents = sum(1 for i in data if not i.get("resolved"))
        except Exception:
            pass

    return {
        "status": "healthy" if open_incidents == 0 else "degraded",
        "tracked_operations": metrics_count,
        "open_incidents": open_incidents,
    }


@app.post("/api/v1/desking/calculate", response_model=DeskingResponse)
@track_execution("fastapi", "desking_calculate")
def calculate_desking(req: DeskingRequest):
    """Exact automotive desking payment calculator with WV tax & fee structure."""
    taxable = max(0.0, req.vehicle_price - req.down_payment)
    taxes = taxable * req.tax_rate
    principal = max(0.0, taxable + taxes + req.doc_fee)

    monthly = compute_monthly_payment(principal, req.apr, req.term_months)

    total_paid = monthly * req.term_months
    total_interest = max(0.0, total_paid - principal)

    return DeskingResponse(
        amount_financed=round(principal, 2),
        monthly_payment=round(monthly, 2),
        total_interest=round(total_interest, 2),
        term_months=req.term_months,
        apr=req.apr,
    )


@app.post("/api/v1/valuation/estimate")
@track_execution("fastapi", "valuation_estimate")
def estimate_vehicle_book(req: ValuationRequest):
    """Estimate wholesale/retail book value and spread for private-party acquisitions."""
    est_book = deal_miner._est_book(req.title, req.ask_price, miles=req.miles)
    spread = est_book - req.ask_price
    tier = "Hot" if spread >= 2200 else ("Warm" if spread >= 800 else "Cold")
    return {
        "title": req.title,
        "ask_price": req.ask_price,
        "estimated_book": est_book,
        "spread": spread,
        "recommended_priority": tier,
    }


@app.get("/api/v1/leads/{owner_user}")
@track_execution("fastapi", "fetch_leads")
def get_user_leads(owner_user: str, priority: Optional[str] = None):
    """Retrieve active CRM leads for a consultant via the Data Access Layer."""
    if not os.path.exists(DEFAULT_DB):
        return {"owner": owner_user, "count": 0, "leads": []}
    repo = LeadRepository(DEFAULT_DB)
    leads = repo.fetch_active_leads(owner_user)
    if priority:
        leads = [l for l in leads if str(l.get("priority", "")).lower() == priority.lower()]
    return {"owner": owner_user, "count": len(leads), "leads": leads}


@app.get("/api/v1/inventory/curated")
@track_execution("fastapi", "curated_inventory")
def get_curated_inventory():
    """Return curated new-vehicle showroom inventory with pinned VDP and model caps."""
    cache_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "inv_cache.json")
    if not os.path.exists(cache_path):
        return {"count": 0, "vehicles": []}
    with open(cache_path, "r", encoding="utf-8") as f:
        raw = json.load(f)
    items = raw if isinstance(raw, list) else raw.get("vehicles", [])
    curated = filter_curated_new_inventory(items)
    return {"count": len(curated), "vehicles": curated}
