from fastapi import APIRouter

from backend.schemas.schemas import CompareInput, PredictionInput, PredictionResult
from backend.services import prediction_service as svc

router = APIRouter(prefix="/api", tags=["prediction"])


@router.get("/teams")
def get_teams():
    return {"teams": svc.teams()}


@router.post("/predict", response_model=PredictionResult)
def predict(body: PredictionInput):
    return svc.predict_detailed(body)


@router.post("/predict/compare")
def compare(body: CompareInput):
    a, b = svc.predict_detailed(body.scenario_a), svc.predict_detailed(body.scenario_b)
    return {"scenario_a": a, "scenario_b": b, "difference": b["predicted_score"] - a["predicted_score"]}
