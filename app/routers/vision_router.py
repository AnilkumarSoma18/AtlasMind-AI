from fastapi import APIRouter, UploadFile, File, HTTPException
import tempfile
import os
from app.ai.vision.service import VisionService

router = APIRouter()
vision_service = VisionService()

@router.post("/detect")
async def detect_objects(file: UploadFile = File(...)):
    contents = await file.read()
    result = await vision_service.detect_objects(contents)
    return result

@router.post("/analyze_video")
async def analyze_video(file: UploadFile = File(...)):
    temp_video_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp4") as temp_video:
            temp_video.write(await file.read())
            temp_video_path = temp_video.name
            
        result = await vision_service.analyze_video(temp_video_path)
        os.remove(temp_video_path)
        return result
    except Exception as e:
        if temp_video_path and os.path.exists(temp_video_path):
            os.remove(temp_video_path)
        raise HTTPException(status_code=500, detail=str(e))
