"""NIRBHAY DRIVE - Pydantic schemas for the validated per-vehicle-per-frame JSON export."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator

VerificationStatus = Literal["pending_review", "confirmed", "rejected"]
VehicleType = Literal["car", "motorcycle", "bus", "truck"]
ViolationType = Literal["UNSAFE_LANE_CHANGE", "PROHIBITED_CROSSING", "LANE_DEPARTURE",
                        "HEAVY_VEHICLE_RESTRICTED_LANE", "WRONG_DIRECTION", "PROHIBITED_REGION"]


class BoundingBox(BaseModel):
    x1: int = Field(ge=0)
    y1: int = Field(ge=0)
    x2: int = Field(ge=0)
    y2: int = Field(ge=0)

    @model_validator(mode="after")
    def _ordered(self) -> "BoundingBox":
        if self.x2 < self.x1 or self.y2 < self.y1:
            raise ValueError("bounding box must satisfy x1 <= x2 and y1 <= y2")
        return self


class VehicleFrameRecord(BaseModel):
    """One tracked vehicle on one frame."""
    video_id: str = Field(min_length=1)
    vehicle_id: int = Field(ge=0, description="ByteTrack track id")
    vehicle_type: VehicleType = Field(description="majority YOLO class over the whole track")
    timestamp_sec: float = Field(ge=0)
    timestamp: str = Field(description="mm:ss.mmm video time")
    frame_number: int = Field(ge=0)
    bounding_box: BoundingBox
    lane_id: Optional[int] = Field(description="lane under the box bottom-centre on this frame; null = outside all lanes")
    previous_lane_id: Optional[int] = Field(
        description="confirmed lane the vehicle is leaving (when outside it / mid-change), else the lane it left at "
                    "its last confirmed lane change; null if it never changed lane")
    lane_departure: bool = Field(description="true while the vehicle is in a confirmed LANE_DEPARTURE")
    violation_type: Optional[ViolationType] = Field(
        description="violation whose confirmation window [event frame, confirmed frame] covers this frame")
    detection_confidence: float = Field(ge=0, le=1, description="YOLO confidence of this detection")
    violation_confidence: Optional[float] = Field(
        default=None, ge=0, le=1,
        description="mean YOLO confidence of this vehicle over the violation's confirmation window "
                    "(a detection-reliability score, not a legal certainty)")
    evidence_frame_path: Optional[str] = None
    verification_status: VerificationStatus = "pending_review"

    @model_validator(mode="after")
    def _consistent(self) -> "VehicleFrameRecord":
        if (self.violation_type is None) != (self.violation_confidence is None):
            raise ValueError("violation_confidence must be set exactly when violation_type is set")
        if self.lane_departure and self.lane_id is not None:
            raise ValueError("lane_departure requires lane_id to be null")
        return self


class ExportSummary(BaseModel):
    frames_processed: int = Field(ge=0)
    fps: float = Field(gt=0)
    width: int = Field(ge=0)
    height: int = Field(ge=0)
    unique_vehicles: int = Field(ge=0)
    records: int = Field(ge=0)
    violation_records: int = Field(ge=0)
    violations_by_type: dict[str, int]
    lane_source: str
    lanes_detected: int = Field(ge=0)


class VideoAnalysisExport(BaseModel):
    schema_version: Literal["1.0"] = "1.0"
    video_id: str = Field(min_length=1)
    source_video: str
    annotated_video: str
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    model: str = "yolo11n + bytetrack"
    summary: ExportSummary
    records: list[VehicleFrameRecord]
