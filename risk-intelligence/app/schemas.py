from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

class VehicleState(BaseModel):
    vehicle_id: str = Field(min_length=1)
    speed_mps: float = Field(ge=0, description="Speed in metres per second")
    acceleration_mps2: Optional[float] = Field(default=None, description="Longitudinal acceleration; negative means braking")

class RiskAssessmentRequest(BaseModel):
    incident_id: str = Field(min_length=1)
    ego_vehicle: VehicleState
    lead_vehicle: Optional[VehicleState] = None
    gap_m: Optional[float] = Field(default=None, ge=0, description="Longitudinal gap between ego and lead vehicle")
    scenario: Literal["rear_end", "intersection", "lane_change", "general"] = "general"
    road_context: Optional[str] = None

    @model_validator(mode="after")
    def validate_gap(self):
        if self.lead_vehicle is not None and self.gap_m is None:
            raise ValueError("gap_m is required when lead_vehicle is provided")
        return self

class CounterfactualRequest(BaseModel):
    request: RiskAssessmentRequest
    ego_speed_reduction_mps: float = Field(default=0, ge=0, le=30)
    additional_gap_m: float = Field(default=0, ge=0, le=500)

class RiskAssessmentResponse(BaseModel):
    incident_id: str
    risk_score: int = Field(ge=0, le=100)
    severity: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL", "INSUFFICIENT_DATA"]
    ttc_seconds: Optional[float] = None
    closing_speed_mps: Optional[float] = None
    factors: list[str]
    explanation: str
    recommendations: list[str]
    method: str = "transparent_rule_based_v1"
