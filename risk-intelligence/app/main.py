from fastapi import FastAPI
from .schemas import RiskAssessmentRequest, RiskAssessmentResponse, CounterfactualRequest
from .engine import assess_risk, assess_counterfactual

app = FastAPI(
    title="NIRBHAY DRIVE - Risk Intelligence API",
    version="1.0.0",
    description="Transparent, rule-based road-risk assessment. Not a trained ML model."
)

@app.get("/health")
def health():
    return {"status": "ok", "service": "risk-intelligence", "version": "1.0.0"}

@app.post("/api/v1/assess", response_model=RiskAssessmentResponse)
def assess(payload: RiskAssessmentRequest):
    return assess_risk(payload)

@app.post("/api/v1/counterfactual")
def counterfactual(payload: CounterfactualRequest):
    return assess_counterfactual(payload)
