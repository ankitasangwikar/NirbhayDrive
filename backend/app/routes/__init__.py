from app.routes.alerts import router as alerts_router
from app.routes.analytics import router as analytics_router
from app.routes.detections import router as detections_router
from app.routes.health import router as health_router
from app.routes.incidents import router as incidents_router
from app.routes.live import router as live_router
from app.routes.risk import router as risk_router

API_ROUTERS = [detections_router, incidents_router, risk_router, alerts_router, analytics_router, live_router]

__all__ = ["health_router", "API_ROUTERS"]
