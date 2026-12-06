from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.common import Identifier, Severity, StoredModel, UTCDateTime

IncidentType = Literal[
    "rear_end", "intersection", "lane_change", "lane_departure",
    "near_miss", "collision", "traffic_violation", "general",
]
IncidentStatus = Literal["open", "investigating", "resolved", "dismissed"]


class Location(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    description: Optional[str] = Field(default=None, max_length=200)
    camera_id: Optional[str] = Field(default=None, max_length=64)

    @model_validator(mode="after")
    def lat_lon_together(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("latitude and longitude must be provided together")
        return self


class IncidentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp: Optional[UTCDateTime] = None
    location: Optional[Location] = None
    vehicle_ids: list[Identifier] = Field(min_length=1, max_length=50)
    detection_ids: list[Identifier] = Field(default_factory=list, max_length=200)
    detection_details: dict[str, Any] = Field(default_factory=dict)
    incident_type: IncidentType = "general"
    status: IncidentStatus = "open"
    description: Optional[str] = Field(default=None, max_length=1000)


class IncidentUpdate(BaseModel):
    """Risk fields are not editable here: they come only from the risk engine."""

    model_config = ConfigDict(extra="forbid")

    status: Optional[IncidentStatus] = None
    incident_type: Optional[IncidentType] = None
    location: Optional[Location] = None
    vehicle_ids: Optional[list[Identifier]] = Field(default=None, min_length=1, max_length=50)
    detection_ids: Optional[list[Identifier]] = Field(default=None, max_length=200)
    detection_details: Optional[dict[str, Any]] = None
    description: Optional[str] = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def check_fields(self):
        if not self.model_fields_set:
            raise ValueError("Provide at least one field to update")
        for name in ("status", "incident_type", "vehicle_ids", "detection_ids", "detection_details"):
            if name in self.model_fields_set and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null")
        return self


class Incident(StoredModel):
    incident_id: str
    timestamp: UTCDateTime
    location: Optional[Location] = None
    vehicle_ids: list[str]
    detection_ids: list[str] = Field(default_factory=list)
    detection_details: dict[str, Any] = Field(default_factory=dict)
    incident_type: IncidentType
    status: IncidentStatus
    description: Optional[str] = None
    risk_score: Optional[int] = None
    severity: Optional[Severity] = None
    ttc_seconds: Optional[float] = None
    latest_assessment_id: Optional[str] = None
    created_at: UTCDateTime
    updated_at: UTCDateTime
