from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.database import get_db
from app.models.alert import Alert, AlertCreate, AlertSeverity, AlertStatus, AlertUpdate
from app.models.common import Page
from app.services import alert_service

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.post("", status_code=201, response_model=Alert)
async def create_alert(data: AlertCreate, db=Depends(get_db)):
    return await alert_service.create_manual_alert(db, data)


@router.get("", response_model=Page[Alert])
async def list_alerts(
    status: Optional[AlertStatus] = None,
    severity: Optional[AlertSeverity] = None,
    incident_id: Optional[str] = None,
    since: Optional[datetime] = Query(None, description="Polling: only alerts created/updated after this time"),
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0),
    db=Depends(get_db),
):
    return await alert_service.list_alerts(
        db, status=status, severity=severity, incident_id=incident_id, since=since, limit=limit, skip=skip
    )


@router.get("/{alert_id}", response_model=Alert)
async def get_alert(alert_id: str, db=Depends(get_db)):
    return await alert_service.get_alert(db, alert_id)


@router.patch("/{alert_id}", response_model=Alert)
async def update_alert(alert_id: str, data: AlertUpdate, db=Depends(get_db)):
    return await alert_service.update_alert(db, alert_id, data)
