from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, Any
from app.ai.decision.service import DecisionService

router = APIRouter()
decision_service = DecisionService()

class DecisionRequest(BaseModel):
    state: Dict[str, Any]

@router.post("/recommend")
async def recommend(req: DecisionRequest):
    return await decision_service.recommend_action(req.state)
