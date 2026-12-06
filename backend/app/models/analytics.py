from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.alert import Alert
from app.models.incident import Incident


class RiskCounts(BaseModel):
    LOW: int = 0
    MEDIUM: int = 0
    HIGH: int = 0
    CRITICAL: int = 0
    INSUFFICIENT_DATA: int = 0
    UNASSESSED: int = 0


class SummaryResponse(BaseModel):
    generated_at: datetime
    total_detections: int
    unique_vehicles: int
    total_incidents: int
    open_incidents: int
    active_alerts: int
    risk_counts: RiskCounts
    recent_alerts: list[Alert]


class VehicleActivity(BaseModel):
    vehicle_id: str
    vehicle_type: Optional[str] = None
    detections: int
    lane_departures: int
    violations: int
    last_seen: Optional[datetime] = None


class VehiclesResponse(BaseModel):
    generated_at: datetime
    total_detections: int
    unique_vehicles: int
    lane_departures: int
    by_vehicle_type: dict[str, int]
    violations_by_type: dict[str, int]
    top_vehicles: list[VehicleActivity]


class DailyCount(BaseModel):
    date: str
    count: int


class IncidentAnalyticsResponse(BaseModel):
    generated_at: datetime
    total_incidents: int
    by_status: dict[str, int]
    by_type: dict[str, int]
    by_severity: RiskCounts
    history: list[DailyCount]
    recent_incidents: list[Incident]


class RiskAssessmentSummary(BaseModel):
    assessment_id: str
    incident_id: str
    risk_score: int
    severity: str
    ttc_seconds: Optional[float] = None
    created_at: datetime


class RiskAnalyticsResponse(BaseModel):
    generated_at: datetime
    total_assessments: int
    average_risk_score: Optional[float] = None
    max_risk_score: Optional[int] = None
    assessment_distribution: RiskCounts
    incident_distribution: RiskCounts
    recent_assessments: list[RiskAssessmentSummary]
