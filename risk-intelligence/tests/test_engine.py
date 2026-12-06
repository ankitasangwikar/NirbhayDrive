from app.schemas import RiskAssessmentRequest, VehicleState
from app.engine import assess_risk

def test_rear_end_ttc_and_critical_risk():
    payload = RiskAssessmentRequest(
        incident_id="test-001",
        scenario="rear_end",
        ego_vehicle=VehicleState(vehicle_id="ego", speed_mps=20, acceleration_mps2=-4),
        lead_vehicle=VehicleState(vehicle_id="lead", speed_mps=8),
        gap_m=10,
    )
    result = assess_risk(payload)
    assert result.ttc_seconds == round(10 / 12, 3)
    assert result.severity == "CRITICAL"
    assert 0 <= result.risk_score <= 100

def test_no_closing_speed_has_no_ttc():
    payload = RiskAssessmentRequest(
        incident_id="test-002",
        ego_vehicle=VehicleState(vehicle_id="ego", speed_mps=10),
        lead_vehicle=VehicleState(vehicle_id="lead", speed_mps=12),
        gap_m=15,
    )
    result = assess_risk(payload)
    assert result.ttc_seconds is None
    assert result.closing_speed_mps == -2

def test_insufficient_data_is_not_mislabelled_low():
    payload = RiskAssessmentRequest(
        incident_id="test-003",
        ego_vehicle=VehicleState(vehicle_id="ego", speed_mps=10),
    )
    result = assess_risk(payload)
    assert result.severity == "INSUFFICIENT_DATA"
