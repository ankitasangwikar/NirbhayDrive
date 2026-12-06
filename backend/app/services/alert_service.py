from typing import Optional

from pymongo.errors import DuplicateKeyError

from app.config import settings
from app.database import ALERTS
from app.errors import ConflictError, NotFoundError
from app.models.alert import Alert, AlertCreate, AlertUpdate
from app.models.common import SEVERITY_RANK, Page, new_id, to_utc, utc_now
from app.models.incident import Incident
from app.models.risk import RiskAssessment
from app.services.live_events import broker
from app.services.query import paginate

OPEN_STATUSES = ["active", "acknowledged"]
ALLOWED_TRANSITIONS = {"active": {"acknowledged", "resolved"}, "acknowledged": {"resolved"}, "resolved": set()}


def build_alert(assessment: RiskAssessment, incident: Incident, source: str) -> Alert:
    """Alert text comes straight from the risk engine's explanation and recommendations."""
    result = assessment.result
    message = f"{result.severity} risk: {incident.incident_type.replace('_', ' ')} incident {incident.incident_id}"
    if result.ttc_seconds is not None:
        message += f" (time to collision {result.ttc_seconds:.1f}s)"
    now = utc_now()
    return Alert(
        alert_id=new_id("alr"), incident_id=incident.incident_id, assessment_id=assessment.assessment_id,
        severity=result.severity, risk_score=result.risk_score, ttc_seconds=result.ttc_seconds,
        message=message, explanation=result.explanation,
        recommended_action=" ".join(result.recommendations) or "Continue monitoring.",
        timestamp=now, status="active", source=source, updated_at=now,
    )


async def _find_open_duplicate(db, incident_id: str, severity: str) -> Optional[dict]:
    return await db[ALERTS].find_one(
        {"incident_id": incident_id, "severity": severity, "status": {"$in": OPEN_STATUSES}}, {"_id": 0}
    )


def _open_key(incident_id: str, severity: str) -> str:
    # Unique while the alert is open, so concurrent requests cannot create duplicates.
    return f"{incident_id}:{severity}"


async def _insert(db, alert: Alert) -> Optional[Alert]:
    doc = {**alert.model_dump(), "open_key": _open_key(alert.incident_id, alert.severity)}
    try:
        await db[ALERTS].insert_one(doc)
    except DuplicateKeyError:
        return None
    broker.publish("alert.created", alert.model_dump(mode="json"))
    return alert


async def create_auto_alert(db, assessment: RiskAssessment, incident: Incident) -> tuple[Optional[Alert], str]:
    severity = assessment.result.severity
    if severity == "INSUFFICIENT_DATA":
        return None, "Insufficient data: no alert raised"
    if SEVERITY_RANK[severity] < SEVERITY_RANK[settings.ALERT_MIN_SEVERITY]:
        return None, f"Severity {severity} is below alert threshold {settings.ALERT_MIN_SEVERITY}"
    duplicate = await _find_open_duplicate(db, incident.incident_id, severity)
    if duplicate:
        return None, f"Open {severity} alert {duplicate['alert_id']} already exists for this incident"
    alert = await _insert(db, build_alert(assessment, incident, "auto"))
    return (alert, "Alert raised") if alert else (None, f"Open {severity} alert already exists for this incident")


async def create_manual_alert(db, data: AlertCreate) -> Alert:
    from app.services import incident_service, risk_service  # avoid circular import

    incident = await incident_service.get_incident(db, data.incident_id)
    if data.assessment_id:
        assessment = await risk_service.get_assessment(db, data.assessment_id)
        if assessment is None or assessment.incident_id != incident.incident_id or assessment.kind != "assessment":
            raise NotFoundError(f"Risk assessment '{data.assessment_id}' not found for this incident")
    else:
        assessment = await risk_service.get_latest_assessment(db, incident.incident_id)
        if assessment is None:
            raise ConflictError("Incident has no risk assessment yet. Run POST /api/risk/assess first.")
    if assessment.result.severity == "INSUFFICIENT_DATA":
        raise ConflictError("Cannot raise an alert from an INSUFFICIENT_DATA assessment")
    duplicate = await _find_open_duplicate(db, incident.incident_id, assessment.result.severity)
    if duplicate:
        raise ConflictError("An open alert with this severity already exists", details={"alert_id": duplicate["alert_id"]})
    alert = await _insert(db, build_alert(assessment, incident, "manual"))
    if alert is None:
        raise ConflictError("An open alert with this severity already exists")
    return alert


async def get_alert(db, alert_id: str) -> Alert:
    doc = await db[ALERTS].find_one({"alert_id": alert_id}, {"_id": 0})
    if doc is None:
        raise NotFoundError(f"Alert '{alert_id}' not found")
    return Alert.model_validate(doc)


async def list_alerts(db, *, status=None, severity=None, incident_id=None, since=None, limit=50, skip=0) -> Page:
    query: dict = {}
    if status:
        query["status"] = status
    if severity:
        query["severity"] = severity
    if incident_id:
        query["incident_id"] = incident_id
    if since is not None:
        query["updated_at"] = {"$gt": to_utc(since)}
    return await paginate(db[ALERTS], query, Alert, "timestamp", limit, skip)


async def update_alert(db, alert_id: str, data: AlertUpdate) -> Alert:
    alert = await get_alert(db, alert_id)
    if data.status == alert.status and data.note is None:
        return alert
    if data.status != alert.status and data.status not in ALLOWED_TRANSITIONS[alert.status]:
        raise ConflictError(f"Cannot change alert status from '{alert.status}' to '{data.status}'")
    changes = {"status": data.status, "updated_at": utc_now()}
    if data.note is not None:
        changes["note"] = data.note
    update = {"$set": changes}
    if data.status == "resolved":
        update["$unset"] = {"open_key": ""}
    await db[ALERTS].update_one({"alert_id": alert_id}, update)
    alert = await get_alert(db, alert_id)
    broker.publish("alert.updated", alert.model_dump(mode="json"))
    return alert
