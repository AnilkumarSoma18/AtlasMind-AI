from typing import Any, Dict, Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.ai.agents.coordinator import CoordinatorAgent

router = APIRouter()
coordinator = CoordinatorAgent()


class OrchestrateRequest(BaseModel):
    prompt: str
    state: Optional[Dict[str, Any]] = None


@router.post("/orchestrate")
async def orchestrate(req: OrchestrateRequest):
    return await coordinator.execute_complex_task(req.prompt, req.state)
