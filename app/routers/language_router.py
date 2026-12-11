from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from app.ai.language.service import LanguageService
from app.ai.language.memory import store_document, search_memory
import PyPDF2
import io

router = APIRouter()
language_service = LanguageService()

class SummarizeRequest(BaseModel):
    text: str

class AskRequest(BaseModel):
    question: str
    context: str

@router.post("/summarize")
async def summarize(req: SummarizeRequest):
    return await language_service.summarize_document(req.text)

@router.post("/ask")
async def ask(req: AskRequest):
    return await language_service.ask_question(req.question, req.context)

@router.post("/upload_document")
async def upload_document(file: UploadFile = File(...)):
    try:
        content = await file.read()
        if file.filename.endswith(".pdf"):
            reader = PyPDF2.PdfReader(io.BytesIO(content))
            text = ""
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
        else:
            text = content.decode("utf-8", errors="ignore")
            
        if not text.strip():
            raise HTTPException(status_code=400, detail="Document contains no readable text.")
            
        chunks = store_document(text, file.filename)
        return {"status": "success", "message": f"Successfully indexed {file.filename} into {chunks} memory vectors."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class ChatRequest(BaseModel):
    query: str

@router.post("/chat")
async def chat_with_memory(req: ChatRequest):
    try:
        context_chunks = search_memory(req.query, top_k=3)
        context = "\n\n".join(context_chunks)
        
        if not context.strip():
            context = "No relevant documents found in memory."
            
        answer = await language_service.ask_question(req.query, context)
        
        return {"answer": answer["answer"], "context": context}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
