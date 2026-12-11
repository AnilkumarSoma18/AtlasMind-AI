from fastapi import APIRouter
from pydantic import BaseModel
from app.ai.memory.service import MemoryService

router = APIRouter()
memory_service = MemoryService()

class StoreMemoryRequest(BaseModel):
    user_id: str
    content: str

class RetrieveMemoryRequest(BaseModel):
    user_id: str
    query: str

@router.post("/store")
async def store_memory(req: StoreMemoryRequest):
    return await memory_service.store_memory(req.user_id, req.content)

@router.post("/retrieve")
async def retrieve_memory(req: RetrieveMemoryRequest):
    return await memory_service.retrieve_memory(req.user_id, req.query)
