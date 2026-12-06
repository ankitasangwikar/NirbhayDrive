from datetime import datetime
from typing import Optional

from app.database import DETECTIONS
from app.errors import NotFoundError
from app.models.common import Page, date_range, new_id, to_utc, utc_now
from app.models.detection import Detection, DetectionCreate, DetectionIngestResponse
from app.services.live_events import broker
from app.services.query import paginate


async def create_detections(db, items: list[DetectionCreate]) -> DetectionIngestResponse:
    received_at = utc_now()
    detections = [
        Detection(**item.model_dump(), detection_id=new_id("det"), received_at=received_at) for item in items
    ]
    await db[DETECTIONS].insert_many([d.model_dump() for d in detections])
    broker.publish("detection.created", {
        "count": len(detections),
        "detection_ids": [d.detection_id for d in detections],
        "vehicle_ids": sorted({d.vehicle_id for d in detections}),
        "lane_departures": sum(1 for d in detections if d.lane_departure),
    })
    return DetectionIngestResponse(
        inserted=len(detections), detection_ids=[d.detection_id for d in detections], detections=detections
    )


async def get_detection(db, detection_id: str) -> Detection:
    doc = await db[DETECTIONS].find_one({"detection_id": detection_id}, {"_id": 0})
    if doc is None:
        raise NotFoundError(f"Detection '{detection_id}' not found")
    return Detection.model_validate(doc)


async def list_detections(
    db, *, vehicle_id: Optional[str] = None, vehicle_type: Optional[str] = None,
    lane_departure: Optional[bool] = None, violation_type: Optional[str] = None,
    start: Optional[datetime] = None, end: Optional[datetime] = None, since: Optional[datetime] = None,
    limit: int = 50, skip: int = 0,
) -> Page:
    query: dict = {}
    if vehicle_id:
        query["vehicle_id"] = vehicle_id
    if vehicle_type:
        query["vehicle_type"] = vehicle_type
    if lane_departure is not None:
        query["lane_departure"] = lane_departure
    if violation_type:
        query["violation_type"] = violation_type
    query.update(date_range("timestamp", start, end))
    if since is not None:
        query["received_at"] = {"$gt": to_utc(since)}
    return await paginate(db[DETECTIONS], query, Detection, "timestamp", limit, skip)


async def find_missing_detection_ids(db, detection_ids: list[str]) -> list[str]:
    if not detection_ids:
        return []
    found = await db[DETECTIONS].distinct("detection_id", {"detection_id": {"$in": detection_ids}})
    return sorted(set(detection_ids) - set(found))
