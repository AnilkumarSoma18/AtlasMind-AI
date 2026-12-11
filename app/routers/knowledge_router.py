from fastapi import APIRouter
from pydantic import BaseModel
from typing import List
from app.ai.knowledge.service import KnowledgeService

router = APIRouter()
knowledge_service = KnowledgeService()

class ExtractRequest(BaseModel):
    text: str

class BuildGraphRequest(BaseModel):
    documents: List[str]

@router.post("/extract")
async def extract_entities(req: ExtractRequest):
    return await knowledge_service.extract_entities(req.text)

@router.post("/build")
async def build_graph(req: BuildGraphRequest):
    return await knowledge_service.build_graph(req.documents)
