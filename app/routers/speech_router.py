from fastapi import APIRouter, File, UploadFile

from app.ai.speech.service import SpeechService

router = APIRouter()
speech_service = SpeechService()


@router.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    contents = await file.read()
    return await speech_service.transcribe_audio(contents, filename=file.filename or "audio.wav")
