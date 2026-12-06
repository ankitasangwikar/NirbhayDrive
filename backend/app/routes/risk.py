from typing import Literal, Optional

from fastapi import APIRouter, Depends, Query

from app.database import get_db
from app.integrations.risk_engine import RiskEngineClient, get_risk_engine
from app.models.risk import CounterfactualRequest, RiskAssessment, RiskAssessRequest, RiskAssessResponse, RiskHistoryResponse
from app.services import risk_service

router = APIRouter(prefix="/risk", tags=["Risk Intelligence"])


@router.post("/assess", status_code=201, response_model=RiskAssessResponse)
async def assess_risk(
    data: RiskAssessRequest, db=Depends(get_db), engine: RiskEngineClient = Depends(get_risk_engine)
):
    return await risk_service.assess(db, engine, data)


@router.post("/counterfactual", status_code=201, response_model=RiskAssessment)
async def counterfactual(
    data: CounterfactualRequest, db=Depends(get_db), engine: RiskEngineClient = Depends(get_risk_engine)
):
    return await risk_service.counterfactual(db, engine, data)


@router.get("/{incident_id}", response_model=RiskHistoryResponse)
async def risk_history(
    incident_id: str,
    kind: Optional[Literal["assessment", "counterfactual"]] = None,
    limit: int = Query(50, ge=1, le=200),
    db=Depends(get_db),
):
    return await risk_service.get_history(db, incident_id, kind, limit)
