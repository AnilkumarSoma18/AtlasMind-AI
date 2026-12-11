from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from app.ai.reasoning.service import ReasoningService

router = APIRouter()
reasoning_service = ReasoningService()

class ReasoningRequest(BaseModel):
    query: str
    evidence: List[str]

@router.post("/reason")
async def reason(req: ReasoningRequest):
    return await reasoning_service.multi_step_reasoning(req.query, req.evidence)
