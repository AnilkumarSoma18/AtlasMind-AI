from typing import Any, Dict, List

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ai.prediction.service import PredictionService

router = APIRouter()
prediction_service = PredictionService()


class ForecastRequest(BaseModel):
    time_series_data: List[Dict[str, Any]]
    periods: int = Field(default=30, ge=1, le=365)
    interval_width: float = Field(default=0.95, ge=0.5, le=0.999)


class AnomalyRequest(BaseModel):
    data: List[float]


@router.post("/forecast")
async def forecast(req: ForecastRequest):
    return await prediction_service.forecast(
        req.time_series_data,
        periods=req.periods,
        interval_width=req.interval_width,
    )


@router.post("/anomalies")
async def detect_anomalies(req: AnomalyRequest):
    return await prediction_service.detect_anomalies(req.data)
