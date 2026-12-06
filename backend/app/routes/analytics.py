from fastapi import APIRouter, Depends, Query

from app.database import get_db
from app.models.analytics import IncidentAnalyticsResponse, RiskAnalyticsResponse, SummaryResponse, VehiclesResponse
from app.services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Dashboard Analytics"])


@router.get("/summary", response_model=SummaryResponse)
async def summary(db=Depends(get_db)):
    return await analytics_service.summary(db)


@router.get("/vehicles", response_model=VehiclesResponse)
async def vehicles(limit: int = Query(10, ge=1, le=100), db=Depends(get_db)):
    return await analytics_service.vehicles(db, limit)


@router.get("/incidents", response_model=IncidentAnalyticsResponse)
async def incidents(days: int = Query(7, ge=1, le=90), db=Depends(get_db)):
    return await analytics_service.incidents(db, days)


@router.get("/risks", response_model=RiskAnalyticsResponse)
async def risks(db=Depends(get_db)):
    return await analytics_service.risks(db)
