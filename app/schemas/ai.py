from pydantic import BaseModel
from typing import List, Dict, Any

class GenericResponse(BaseModel):
    status: str
    data: Dict[str, Any]

class TextQuery(BaseModel):
    text: str

class TextResponse(BaseModel):
    status: str
    result: str
