from app.config import settings
from app.database import ping_database
from app.integrations.risk_engine import RiskEngineClient
from app.models.common import utc_now
from app.models.health import HealthResponse


async def get_health_status(db, engine: RiskEngineClient) -> HealthResponse:
    db_ok = db is not None and await ping_database(db)
    return HealthResponse(
        status="ok" if db_ok else "degraded",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        database="connected" if db_ok else "disconnected",
        risk_engine=await engine.status(),
        timestamp=utc_now(),
    )
