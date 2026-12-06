from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.database import get_db
from app.models.common import Page, Severity
from app.models.incident import Incident, IncidentCreate, IncidentStatus, IncidentType, IncidentUpdate
from app.services import incident_service

router = APIRouter(prefix="/incidents", tags=["Incidents"])


@router.post("", status_code=201, response_model=Incident)
async def create_incident(data: IncidentCreate, db=Depends(get_db)):
    return await incident_service.create_incident(db, data)


@router.get("", response_model=Page[Incident])
async def list_incidents(
    severity: Optional[Severity] = None,
    status: Optional[IncidentStatus] = None,
    incident_type: Optional[IncidentType] = None,
    vehicle_id: Optional[str] = None,
    start: Optional[datetime] = Query(None, description="Incident timestamp >= start (ISO 8601)"),
    end: Optional[datetime] = Query(None, description="Incident timestamp <= end (ISO 8601)"),
    since: Optional[datetime] = Query(None, description="Polling: only incidents updated after this time"),
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0),
    db=Depends(get_db),
):
    return await incident_service.list_incidents(
        db, severity=severity, status=status, incident_type=incident_type, vehicle_id=vehicle_id,
        start=start, end=end, since=since, limit=limit, skip=skip,
    )


@router.get("/{incident_id}", response_model=Incident)
async def get_incident(incident_id: str, db=Depends(get_db)):
    return await incident_service.get_incident(db, incident_id)


@router.patch("/{incident_id}", response_model=Incident)
async def update_incident(incident_id: str, data: IncidentUpdate, db=Depends(get_db)):
    return await incident_service.update_incident(db, incident_id, data)
