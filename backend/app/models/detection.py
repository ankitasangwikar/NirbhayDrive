from datetime import datetime
from typing import Annotated, Literal, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, StringConstraints, field_validator, model_validator

from app.models.common import Identifier, StoredModel, UTCDateTime

VehicleType = Literal["car", "motorcycle", "bus", "truck", "bicycle", "auto_rickshaw", "pedestrian", "other"]
LanePosition = Literal["left", "center", "right", "unknown"]
ViolationType = Literal[
    "none", "lane_departure", "wrong_way", "overspeeding", "signal_violation",
    "tailgating", "unsafe_lane_change", "other",
    "prohibited_crossing", "heavy_vehicle_restricted_lane", "prohibited_region",
]


def _int_to_str(value):
    return str(value) if isinstance(value, int) and not isinstance(value, bool) else value


ShortRef = Annotated[
    Optional[Annotated[str, StringConstraints(max_length=64)]], BeforeValidator(_int_to_str), Field(default=None)
]


class BoundingBox(BaseModel):
    """Pixel coordinates: (x1, y1) top-left, (x2, y2) bottom-right."""

    model_config = ConfigDict(extra="forbid")
    x1: float = Field(ge=0)
    y1: float = Field(ge=0)
    x2: float = Field(ge=0)
    y2: float = Field(ge=0)

    @model_validator(mode="after")
    def check_corners(self):
        if self.x2 <= self.x1 or self.y2 <= self.y1:
            raise ValueError("bounding_box requires x2 > x1 and y2 > y1")
        return self


class DetectionCreate(BaseModel):
    """One vehicle detection sent by the Computer Vision module (Shreya)."""

    model_config = ConfigDict(extra="forbid")

    vehicle_id: Identifier
    timestamp: UTCDateTime
    vehicle_type: VehicleType
    bounding_box: BoundingBox
    confidence: float = Field(ge=0, le=1)
    lane_id: ShortRef
    lane_position: LanePosition = "unknown"
    lane_departure: bool = False
    violation_type: ViolationType = "none"
    evidence_frame: Optional[str] = Field(default=None, max_length=2048, description="URL or file path of a saved frame, never raw image data")
    camera_id: ShortRef
    frame_id: ShortRef
    speed_mps: Optional[float] = Field(default=None, ge=0, le=100)
    acceleration_mps2: Optional[float] = Field(default=None, ge=-30, le=30)

    @field_validator("evidence_frame")
    @classmethod
    def reject_embedded_media(cls, value: Optional[str]):
        if value is not None and value.strip().lower().startswith("data:"):
            raise ValueError("evidence_frame must be a reference (URL or file path), not embedded image/video data")
        return value


class Detection(DetectionCreate):
    model_config = ConfigDict(extra="ignore")

    detection_id: str
    received_at: datetime


class DetectionIngestResponse(StoredModel):
    inserted: int
    detection_ids: list[str]
    detections: list[Detection]
