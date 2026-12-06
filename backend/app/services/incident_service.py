from datetime import datetime
from typing import Optional

from app.database import INCIDENTS
from app.errors import NotFoundError, UnprocessableError
from app.models.common import Page, date_range, new_id, to_utc, utc_now
from app.models.incident import Incident, IncidentCreate, IncidentUpdate
from app.models.risk import RiskAssessment
from app.services import detection_service
from app.services.live_events import broker
from app.services.query import paginate


async def _check_detection_ids(db, detection_ids: list[str]) -> None:
    missing = await detection_service.find_missing_detection_ids(db, detection_ids)
    if missing:
        raise UnprocessableError("Unknown detection_ids", details={"missing_detection_ids": missing})


async def create_incident(db, data: IncidentCreate) -> Incident:
    await _check_detection_ids(db, data.detection_ids)
    now = utc_now()
    incident = Incident(
        **data.model_dump(exclude={"timestamp"}),
        incident_id=new_id("inc"),
        timestamp=data.timestamp or now,
        created_at=now,
        updated_at=now,
    )
    await db[INCIDENTS].insert_one(incident.model_dump())
    broker.publish("incident.created", incident.model_dump(mode="json"))
    return incident


async def get_incident(db, incident_id: str) -> Incident:
    doc = await db[INCIDENTS].find_one({"incident_id": incident_id}, {"_id": 0})
    if doc is None:
        raise NotFoundError(f"Incident '{incident_id}' not found")
    return Incident.model_validate(doc)


async def list_incidents(
    db, *, severity: Optional[str] = None, status: Optional[str] = None, incident_type: Optional[str] = None,
    vehicle_id: Optional[str] = None, start: Optional[datetime] = None, end: Optional[datetime] = None,
    since: Optional[datetime] = None, limit: int = 50, skip: int = 0,
) -> Page:
    query: dict = {}
    if severity:
        query["severity"] = severity
    if status:
        query["status"] = status
    if incident_type:
        query["incident_type"] = incident_type
    if vehicle_id:
        query["vehicle_ids"] = vehicle_id
    query.update(date_range("timestamp", start, end))
    if since is not None:
        query["updated_at"] = {"$gt": to_utc(since)}
    return await paginate(db[INCIDENTS], query, Incident, "timestamp", limit, skip)


async def _save_changes(db, incident_id: str, changes: dict, event: str = "incident.updated") -> Incident:
    changes["updated_at"] = utc_now()
    result = await db[INCIDENTS].update_one({"incident_id": incident_id}, {"$set": changes})
    if result.matched_count == 0:
        raise NotFoundError(f"Incident '{incident_id}' not found")
    incident = await get_incident(db, incident_id)
    broker.publish(event, incident.model_dump(mode="json"))
    return incident


async def update_incident(db, incident_id: str, data: IncidentUpdate) -> Incident:
    await get_incident(db, incident_id)
    changes = data.model_dump(exclude_unset=True)
    if "detection_ids" in changes:
        await _check_detection_ids(db, changes["detection_ids"])
    return await _save_changes(db, incident_id, changes)


async def apply_risk_result(db, incident_id: str, assessment: RiskAssessment) -> Incident:
    result = assessment.result
    return await _save_changes(db, incident_id, {
        "risk_score": result.risk_score,
        "severity": result.severity,
        "ttc_seconds": result.ttc_seconds,
        "latest_assessment_id": assessment.assessment_id,
    })
