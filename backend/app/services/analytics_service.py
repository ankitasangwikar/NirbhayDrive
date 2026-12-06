"""Dashboard analytics computed from live MongoDB data (no hardcoded values)."""
from datetime import timedelta

from app.database import ALERTS, DETECTIONS, INCIDENTS, RISK_ASSESSMENTS
from app.models.alert import Alert
from app.models.analytics import (
    DailyCount, IncidentAnalyticsResponse, RiskAnalyticsResponse, RiskAssessmentSummary,
    RiskCounts, SummaryResponse, VehicleActivity, VehiclesResponse,
)
from app.models.common import to_utc, utc_now
from app.models.incident import Incident
from app.services.query import count_by


def _risk_counts(raw: dict) -> RiskCounts:
    counts = {(key if key is not None else "UNASSESSED"): value for key, value in raw.items()}
    return RiskCounts(**{k: v for k, v in counts.items() if k in RiskCounts.model_fields})


async def summary(db) -> SummaryResponse:
    recent = await db[ALERTS].find({}, {"_id": 0}).sort("timestamp", -1).limit(5).to_list(length=5)
    return SummaryResponse(
        generated_at=utc_now(),
        total_detections=await db[DETECTIONS].count_documents({}),
        unique_vehicles=len(await db[DETECTIONS].distinct("vehicle_id")),
        total_incidents=await db[INCIDENTS].count_documents({}),
        open_incidents=await db[INCIDENTS].count_documents({"status": {"$in": ["open", "investigating"]}}),
        active_alerts=await db[ALERTS].count_documents({"status": "active"}),
        risk_counts=_risk_counts(await count_by(db[INCIDENTS], "severity")),
        recent_alerts=[Alert.model_validate(a) for a in recent],
    )


async def vehicles(db, limit: int = 10) -> VehiclesResponse:
    pipeline = [
        {"$sort": {"timestamp": 1}},
        {"$group": {
            "_id": "$vehicle_id",
            "vehicle_type": {"$last": "$vehicle_type"},
            "detections": {"$sum": 1},
            "lane_departures": {"$sum": {"$cond": [{"$eq": ["$lane_departure", True]}, 1, 0]}},
            "violations": {"$sum": {"$cond": [{"$ne": ["$violation_type", "none"]}, 1, 0]}},
            "last_seen": {"$max": "$timestamp"},
        }},
        {"$sort": {"detections": -1, "_id": 1}},
        {"$limit": limit},
    ]
    rows = await db[DETECTIONS].aggregate(pipeline).to_list(length=limit)
    violations = await count_by(db[DETECTIONS], "violation_type", {"violation_type": {"$ne": "none"}})
    return VehiclesResponse(
        generated_at=utc_now(),
        total_detections=await db[DETECTIONS].count_documents({}),
        unique_vehicles=len(await db[DETECTIONS].distinct("vehicle_id")),
        lane_departures=await db[DETECTIONS].count_documents({"lane_departure": True}),
        by_vehicle_type=await count_by(db[DETECTIONS], "vehicle_type"),
        violations_by_type=violations,
        top_vehicles=[
            VehicleActivity(vehicle_id=r["_id"], **{k: v for k, v in r.items() if k != "_id"}) for r in rows
        ],
    )


async def incidents(db, days: int = 7) -> IncidentAnalyticsResponse:
    today = utc_now().date()
    start_day = today - timedelta(days=days - 1)
    buckets = {(start_day + timedelta(days=i)).isoformat(): 0 for i in range(days)}
    start = utc_now().replace(year=start_day.year, month=start_day.month, day=start_day.day,
                              hour=0, minute=0, second=0, microsecond=0)
    async for doc in db[INCIDENTS].find({"timestamp": {"$gte": start}}, {"_id": 0, "timestamp": 1}):
        key = to_utc(doc["timestamp"]).date().isoformat()
        if key in buckets:
            buckets[key] += 1
    recent = await db[INCIDENTS].find({}, {"_id": 0}).sort("timestamp", -1).limit(10).to_list(length=10)
    return IncidentAnalyticsResponse(
        generated_at=utc_now(),
        total_incidents=await db[INCIDENTS].count_documents({}),
        by_status=await count_by(db[INCIDENTS], "status"),
        by_type=await count_by(db[INCIDENTS], "incident_type"),
        by_severity=_risk_counts(await count_by(db[INCIDENTS], "severity")),
        history=[DailyCount(date=d, count=c) for d, c in buckets.items()],
        recent_incidents=[Incident.model_validate(i) for i in recent],
    )


async def risks(db) -> RiskAnalyticsResponse:
    match = {"kind": "assessment"}
    stats = await db[RISK_ASSESSMENTS].aggregate([
        {"$match": match},
        {"$group": {"_id": None, "avg": {"$avg": "$result.risk_score"}, "max": {"$max": "$result.risk_score"}, "n": {"$sum": 1}}},
    ]).to_list(length=1)
    stat = stats[0] if stats else {"avg": None, "max": None, "n": 0}
    recent = await db[RISK_ASSESSMENTS].find(match, {"_id": 0}).sort("created_at", -1).limit(10).to_list(length=10)
    return RiskAnalyticsResponse(
        generated_at=utc_now(),
        total_assessments=stat["n"],
        average_risk_score=round(stat["avg"], 1) if stat["avg"] is not None else None,
        max_risk_score=stat["max"],
        assessment_distribution=_risk_counts(await count_by(db[RISK_ASSESSMENTS], "result.severity", match)),
        incident_distribution=_risk_counts(await count_by(db[INCIDENTS], "severity")),
        recent_assessments=[
            RiskAssessmentSummary(
                assessment_id=r["assessment_id"], incident_id=r["incident_id"],
                risk_score=r["result"]["risk_score"], severity=r["result"]["severity"],
                ttc_seconds=r["result"].get("ttc_seconds"), created_at=r["created_at"],
            ) for r in recent
        ],
    )
