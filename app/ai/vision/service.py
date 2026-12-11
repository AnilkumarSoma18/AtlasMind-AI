import cv2
import numpy as np
from ultralytics import YOLO

class VisionService:
    def __init__(self):
        # Load the nano model for low GB memory footprint
        # Model is loaded lazily or small enough to not crash local PC
        self.model = None

    def _get_model(self):
        if self.model is None:
            # Download/load YOLOv8n only on first use
            self.model = YOLO('yolov8n.pt') 
        return self.model

    async def detect_objects(self, image_bytes: bytes):
        model = self._get_model()
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        results = model(img)
        detections = []
        for r in results:
            for box in r.boxes:
                detections.append({
                    "class": int(box.cls[0]),
                    "name": model.names[int(box.cls[0])],
                    "confidence": float(box.conf[0]),
                    "bbox": box.xyxy[0].tolist()
                })
        
        return {"status": "success", "objects": detections}

    async def analyze_video(self, video_path: str):
        model = self._get_model()
        cap = cv2.VideoCapture(video_path)
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps == 0 or fps is None:
            fps = 30  # fallback
            
        frame_interval = int(fps) # Process 1 frame per second
        
        frame_count = 0
        all_detections = []
        object_counts = {}
        
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
                
            if frame_count % frame_interval == 0:
                results = model(frame, verbose=False)
                for r in results:
                    for box in r.boxes:
                        name = model.names[int(box.cls[0])]
                        object_counts[name] = object_counts.get(name, 0) + 1
                        all_detections.append({
                            "timestamp_sec": frame_count // fps,
                            "name": name,
                            "confidence": float(box.conf[0])
                        })
            frame_count += 1
            
        cap.release()
        return {
            "status": "success", 
            "summary": object_counts,
            "total_detections": len(all_detections)
        }
