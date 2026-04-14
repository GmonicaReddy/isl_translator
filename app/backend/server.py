from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import os
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

from models.gesture_model import GestureRecognitionModel
from models.text_to_sign import TextToSignConverter
from utils.mediapipe_processor import MediaPipeProcessor

app = FastAPI(title="ISL Translator API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'isl_translator')

client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

gesture_model = GestureRecognitionModel()
text_to_sign = TextToSignConverter()
mediapipe_processor = MediaPipeProcessor()

class LandmarksInput(BaseModel):
    landmarks: List[List[Dict]]
    timestamp: Optional[float] = None

class TextInput(BaseModel):
    text: str
    language: Optional[str] = "en"

class TranslationHistory(BaseModel):
    type: str
    input_text: Optional[str] = None
    output_text: Optional[str] = None
    confidence: Optional[float] = None
    timestamp: str

@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "ISL Translator API"}

@app.get("/api/gestures")
async def get_gestures():
    """Get all available ISL gestures"""
    return {
        "gestures": gesture_model.gesture_database,
        "count": len(gesture_model.gesture_database)
    }

@app.post("/api/recognize-gesture")
async def recognize_gesture(data: LandmarksInput):
    """Recognize gesture from hand landmarks"""
    try:
        if not data.landmarks or len(data.landmarks) == 0:
            return {
                "success": False,
                "message": "No landmarks detected"
            }
        
        result, confidence = gesture_model.predict_gesture(data.landmarks)
        
        if result:
            return {
                "success": True,
                "gesture": result,
                "confidence": confidence,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        else:
            return {
                "success": False,
                "message": "No gesture recognized",
                "confidence": 0.0
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/recognize-sequence")
async def recognize_sequence(data: LandmarksInput):
    """Recognize gesture sequence for sentence formation"""
    try:
        result = gesture_model.process_sequence(data.landmarks)
        
        if result:
            return {
                "success": True,
                "gesture": result,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        else:
            return {
                "success": False,
                "message": "Building sequence...",
                "buffer_size": len(gesture_model.sequence_buffer)
            }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/text-to-sign")
async def text_to_sign_conversion(data: TextInput):
    """Convert text to ISL gesture sequence"""
    try:
        if not data.text or len(data.text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Text input is required")
        
        gesture_sequence = text_to_sign.text_to_gesture_sequence(data.text)
        animation_data = text_to_sign.get_animation_data(gesture_sequence)
        
        return {
            "success": True,
            "input_text": data.text,
            "gesture_sequence": gesture_sequence,
            "animation_data": animation_data,
            "language": data.language
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/reset-sequence")
async def reset_sequence():
    """Reset gesture sequence buffer"""
    gesture_model.reset_buffer()
    return {"success": True, "message": "Sequence buffer reset"}

@app.post("/api/history")
async def save_history(history: TranslationHistory):
    """Save translation to history"""
    try:
        history_doc = history.model_dump()
        result = await db.translation_history.insert_one(history_doc)
        
        return {
            "success": True,
            "message": "History saved"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/history")
async def get_history(limit: int = 50):
    """Get translation history"""
    try:
        cursor = db.translation_history.find(
            {},
            {"_id": 0}
        ).sort("timestamp", -1).limit(limit)
        
        history = await cursor.to_list(length=limit)
        
        return {
            "success": True,
            "history": history,
            "count": len(history)
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/history")
async def clear_history():
    """Clear all translation history"""
    try:
        result = await db.translation_history.delete_many({})
        
        return {
            "success": True,
            "message": f"Deleted {result.deleted_count} records"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8001))
    uvicorn.run(app, host="0.0.0.0", port=port)
