from fastapi import APIRouter, Depends

from app.database import get_db_optional
from app.integrations.risk_engine import RiskEngineClient, get_risk_engine
from app.models.health import HealthResponse
from app.services.health_service import get_health_status

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(db=Depends(get_db_optional), engine: RiskEngineClient = Depends(get_risk_engine)):
    return await get_health_status(db, engine)
