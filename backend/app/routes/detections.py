from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Body, Depends, Query

from app.database import get_db
from app.integrations.computer_vision import parse_cv_payload
from app.models.common import Page
from app.models.detection import Detection, DetectionIngestResponse, VehicleType, ViolationType
from app.services import detection_service

router = APIRouter(prefix="/detections", tags=["Detections (Computer Vision)"])

EXAMPLE = {
    "vehicle_id": "veh_101", "timestamp": "2026-12-06T10:15:30Z", "vehicle_type": "car",
    "bounding_box": {"x1": 120, "y1": 80, "x2": 340, "y2": 260}, "confidence": 0.91,
    "lane_id": "L2", "lane_position": "center", "lane_departure": False,
    "violation_type": "none", "evidence_frame": "frames/cam01/000123.jpg",
}


@router.post("", status_code=201, response_model=DetectionIngestResponse)
async def create_detections(
    payload: Any = Body(..., description="One detection, a list, or {'detections': [...]}", examples=[EXAMPLE]),
    db=Depends(get_db),
):
    return await detection_service.create_detections(db, parse_cv_payload(payload))


@router.get("", response_model=Page[Detection])
async def list_detections(
    vehicle_id: Optional[str] = None,
    vehicle_type: Optional[VehicleType] = None,
    lane_departure: Optional[bool] = None,
    violation_type: Optional[ViolationType] = None,
    start: Optional[datetime] = Query(None, description="Detection timestamp >= start (ISO 8601)"),
    end: Optional[datetime] = Query(None, description="Detection timestamp <= end (ISO 8601)"),
    since: Optional[datetime] = Query(None, description="Polling: only detections received after this time"),
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0),
    db=Depends(get_db),
):
    return await detection_service.list_detections(
        db, vehicle_id=vehicle_id, vehicle_type=vehicle_type, lane_departure=lane_departure,
        violation_type=violation_type, start=start, end=end, since=since, limit=limit, skip=skip,
    )


@router.get("/{detection_id}", response_model=Detection)
async def get_detection(detection_id: str, db=Depends(get_db)):
    return await detection_service.get_detection(db, detection_id)
