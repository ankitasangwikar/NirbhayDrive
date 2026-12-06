from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.alert import Alert
from app.models.common import Identifier, Severity, StoredModel, UTCDateTime
from app.models.incident import Incident

# Same scenario values as Sumit's risk-intelligence module.
Scenario = Literal["rear_end", "intersection", "lane_change", "general"]


class VehicleState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    vehicle_id: Identifier
    speed_mps: float = Field(ge=0, le=100, description="Speed in metres per second")
    acceleration_mps2: Optional[float] = Field(default=None, ge=-30, le=30, description="Negative = braking")


class RiskAssessRequest(BaseModel):
    """Backend request. Field names match the risk engine's RiskAssessmentRequest."""

    model_config = ConfigDict(extra="forbid")

    incident_id: Identifier
    ego_vehicle: VehicleState
    lead_vehicle: Optional[VehicleState] = None
    gap_m: Optional[float] = Field(default=None, ge=0, le=1000)
    scenario: Optional[Scenario] = Field(default=None, description="Defaults from the incident type")
    road_context: Optional[str] = Field(default=None, max_length=100)

    @model_validator(mode="after")
    def gap_needed_with_lead(self):
        if self.lead_vehicle is not None and self.gap_m is None:
            raise ValueError("gap_m is required when lead_vehicle is provided")
        return self


class CounterfactualRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request: RiskAssessRequest
    ego_speed_reduction_mps: float = Field(default=0, ge=0, le=30)
    additional_gap_m: float = Field(default=0, ge=0, le=500)


class RiskResult(StoredModel):
    """Response produced by Sumit's risk engine (POST /api/v1/assess)."""

    incident_id: str
    risk_score: int = Field(ge=0, le=100)
    severity: Severity
    ttc_seconds: Optional[float] = None
    closing_speed_mps: Optional[float] = None
    factors: list[str]
    explanation: str
    recommendations: list[str]
    method: str


class CounterfactualResult(StoredModel):
    """Response produced by Sumit's risk engine (POST /api/v1/counterfactual)."""

    original: RiskResult
    counterfactual: RiskResult
    score_change: int
    note: str


class RiskAssessment(StoredModel):
    assessment_id: str
    incident_id: str
    kind: Literal["assessment", "counterfactual"]
    input: dict[str, Any]
    result: Optional[RiskResult] = None
    counterfactual: Optional[CounterfactualResult] = None
    created_at: UTCDateTime


class RiskAssessResponse(BaseModel):
    assessment: RiskAssessment
    incident: Incident
    alert_created: bool
    alert_reason: str
    alert: Optional[Alert] = None


class RiskHistoryResponse(BaseModel):
    incident_id: str
    latest: Optional[RiskAssessment] = None
    total: int
    assessments: list[RiskAssessment]
