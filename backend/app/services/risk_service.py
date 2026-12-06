"""Orchestrates risk assessment. Scoring itself is done ONLY by Sumit's engine."""
from typing import Optional, get_args

from pydantic import ValidationError

from app.database import RISK_ASSESSMENTS
from app.errors import UpstreamError
from app.integrations.risk_engine import RiskEngineClient
from app.models.common import new_id, utc_now
from app.models.incident import Incident
from app.models.risk import (
    CounterfactualRequest, CounterfactualResult, RiskAssessment, RiskAssessRequest,
    RiskAssessResponse, RiskHistoryResponse, RiskResult, Scenario,
)
from app.services import alert_service, incident_service
from app.services.live_events import broker

ENGINE_SCENARIOS = set(get_args(Scenario))


def build_engine_payload(request: RiskAssessRequest, incident: Incident) -> dict:
    """Map backend data to the engine's RiskAssessmentRequest contract."""
    payload = request.model_dump(exclude_none=True)
    if request.scenario is None:
        payload["scenario"] = incident.incident_type if incident.incident_type in ENGINE_SCENARIOS else "general"
    return payload


def _validate(model, raw: dict):
    try:
        return model.model_validate(raw)
    except ValidationError:
        raise UpstreamError("Risk engine response did not match the expected contract")


async def assess(db, engine: RiskEngineClient, request: RiskAssessRequest) -> RiskAssessResponse:
    incident = await incident_service.get_incident(db, request.incident_id)
    payload = build_engine_payload(request, incident)
    result = _validate(RiskResult, await engine.assess(payload))

    assessment = RiskAssessment(
        assessment_id=new_id("risk"), incident_id=incident.incident_id, kind="assessment",
        input=payload, result=result, created_at=utc_now(),
    )
    await db[RISK_ASSESSMENTS].insert_one(assessment.model_dump())
    incident = await incident_service.apply_risk_result(db, incident.incident_id, assessment)
    alert, reason = await alert_service.create_auto_alert(db, assessment, incident)
    broker.publish("risk.assessed", {
        "assessment_id": assessment.assessment_id, "incident_id": incident.incident_id,
        "risk_score": result.risk_score, "severity": result.severity, "ttc_seconds": result.ttc_seconds,
    })
    return RiskAssessResponse(
        assessment=assessment, incident=incident, alert=alert, alert_created=alert is not None, alert_reason=reason
    )


async def counterfactual(db, engine: RiskEngineClient, request: CounterfactualRequest) -> RiskAssessment:
    """What-if comparison. Stored for history; does not change the incident or create alerts."""
    incident = await incident_service.get_incident(db, request.request.incident_id)
    payload = {
        "request": build_engine_payload(request.request, incident),
        "ego_speed_reduction_mps": request.ego_speed_reduction_mps,
        "additional_gap_m": request.additional_gap_m,
    }
    result = _validate(CounterfactualResult, await engine.counterfactual(payload))
    assessment = RiskAssessment(
        assessment_id=new_id("cf"), incident_id=incident.incident_id, kind="counterfactual",
        input=payload, counterfactual=result, created_at=utc_now(),
    )
    await db[RISK_ASSESSMENTS].insert_one(assessment.model_dump())
    return assessment


async def get_latest_assessment(db, incident_id: str) -> Optional[RiskAssessment]:
    doc = await db[RISK_ASSESSMENTS].find_one(
        {"incident_id": incident_id, "kind": "assessment"}, {"_id": 0}, sort=[("created_at", -1)]
    )
    return RiskAssessment.model_validate(doc) if doc else None


async def get_assessment(db, assessment_id: str) -> Optional[RiskAssessment]:
    doc = await db[RISK_ASSESSMENTS].find_one({"assessment_id": assessment_id}, {"_id": 0})
    return RiskAssessment.model_validate(doc) if doc else None


async def get_history(db, incident_id: str, kind: Optional[str] = None, limit: int = 50) -> RiskHistoryResponse:
    await incident_service.get_incident(db, incident_id)
    query = {"incident_id": incident_id}
    if kind:
        query["kind"] = kind
    total = await db[RISK_ASSESSMENTS].count_documents(query)
    docs = await db[RISK_ASSESSMENTS].find(query, {"_id": 0}).sort("created_at", -1).limit(limit).to_list(length=limit)
    return RiskHistoryResponse(
        incident_id=incident_id,
        latest=await get_latest_assessment(db, incident_id),
        total=total,
        assessments=[RiskAssessment.model_validate(d) for d in docs],
    )
