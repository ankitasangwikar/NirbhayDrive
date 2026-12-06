from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.common import Identifier, StoredModel, UTCDateTime

AlertSeverity = Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
AlertStatus = Literal["active", "acknowledged", "resolved"]


class AlertCreate(BaseModel):
    """Manual alert request. Content is always built from a real risk assessment."""

    model_config = ConfigDict(extra="forbid")

    incident_id: Identifier
    assessment_id: Optional[Identifier] = Field(default=None, description="Defaults to the incident's latest assessment")


class AlertUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: AlertStatus
    note: Optional[str] = Field(default=None, max_length=500)


class Alert(StoredModel):
    alert_id: str
    incident_id: str
    assessment_id: str
    severity: AlertSeverity
    risk_score: int
    ttc_seconds: Optional[float] = None
    message: str
    explanation: str
    recommended_action: str
    timestamp: UTCDateTime
    status: AlertStatus
    source: Literal["auto", "manual"]
    note: Optional[str] = None
    updated_at: UTCDateTime
