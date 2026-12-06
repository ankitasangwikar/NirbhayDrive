from .schemas import RiskAssessmentRequest, RiskAssessmentResponse

def assess_risk(data: RiskAssessmentRequest) -> RiskAssessmentResponse:
    factors: list[str] = []
    recommendations: list[str] = []
    ttc = None
    closing_speed = None

    # TTC is calculated only for a supplied lead vehicle and positive closing speed.
    if data.lead_vehicle is not None and data.gap_m is not None:
        closing_speed = data.ego_vehicle.speed_mps - data.lead_vehicle.speed_mps
        if closing_speed > 0:
            ttc = data.gap_m / closing_speed
            factors.append(f"Positive closing speed: {closing_speed:.2f} m/s")
            factors.append(f"Time to collision estimate: {ttc:.2f} s")
        else:
            factors.append("No positive closing speed toward the lead vehicle")

    acceleration = data.ego_vehicle.acceleration_mps2
    if acceleration is not None and acceleration <= -3.5:
        factors.append(f"Hard braking detected: {acceleration:.2f} m/s²")

    score = 10
    if data.scenario == "intersection":
        score += 10
        factors.append("Intersection scenario selected")
    elif data.scenario == "lane_change":
        score += 8
        factors.append("Lane-change scenario selected")

    if ttc is not None:
        if ttc <= 1.0:
            score += 65
            recommendations += ["Create space immediately; brake smoothly and avoid abrupt steering."]
        elif ttc <= 2.0:
            score += 50
            recommendations += ["Increase following distance and reduce speed."]
        elif ttc <= 3.0:
            score += 30
            recommendations += ["Maintain a larger safety gap and monitor the lead vehicle."]
        elif ttc <= 5.0:
            score += 15
            recommendations += ["Continue monitoring the gap and avoid accelerating toward the lead vehicle."]
    elif data.lead_vehicle is not None:
        factors.append("TTC unavailable because the ego vehicle is not closing on the lead vehicle")

    if acceleration is not None and acceleration <= -3.5:
        score += 10
        recommendations.append("Check for a sudden hazard and maintain extra distance.")

    score = max(0, min(100, score))
    if data.lead_vehicle is None and acceleration is None:
        severity = "INSUFFICIENT_DATA"
        score = 0
        explanation = "Insufficient motion and interaction data for a meaningful risk assessment."
        recommendations = ["Provide vehicle interaction data, gap, and/or acceleration before interpreting risk."]
    else:
        if score >= 75:
            severity = "CRITICAL"
        elif score >= 50:
            severity = "HIGH"
        elif score >= 30:
            severity = "MEDIUM"
        else:
            severity = "LOW"
        explanation = (
            f"Rule-based assessment produced a score of {score}/100 ({severity}). "
            + ("; ".join(factors) if factors else "No strong risk indicators were supplied.")
        )
        if not recommendations:
            recommendations = ["Maintain a safe speed and following distance; continue monitoring conditions."]

    return RiskAssessmentResponse(
        incident_id=data.incident_id,
        risk_score=score,
        severity=severity,
        ttc_seconds=round(ttc, 3) if ttc is not None else None,
        closing_speed_mps=round(closing_speed, 3) if closing_speed is not None else None,
        factors=factors,
        explanation=explanation,
        recommendations=recommendations,
    )

def assess_counterfactual(request):
    original = assess_risk(request.request)
    modified = request.request.model_copy(deep=True)
    modified.ego_vehicle.speed_mps = max(0, modified.ego_vehicle.speed_mps - request.ego_speed_reduction_mps)
    if modified.gap_m is not None:
        modified.gap_m += request.additional_gap_m
    revised = assess_risk(modified)
    return {
        "original": original.model_dump(),
        "counterfactual": revised.model_dump(),
        "score_change": revised.risk_score - original.risk_score,
        "note": "Illustrative rule-based scenario comparison, not a prediction of real-world outcomes."
    }
