"""
FastAPI Backend for SignSync Real-Time Inference

Provides REST API endpoints for sign language recognition and avatar control.

Usage:
    uvicorn backend.api.main:app --reload --port 8000
"""

import os
import cv2
import numpy as np
import base64
from pathlib import Path
from typing import Optional, List
import time

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
import uvicorn

# Import existing hand detection utilities
import sys
sys.path.append(str(Path(__file__).parent.parent))

try:
    from cvzone.HandTrackingModule import HandDetector
    from cvzone.ClassificationModule import Classifier
    CVZONE_AVAILABLE = True
except ImportError:
    CVZONE_AVAILABLE = False
    print("Warning: cvzone not available. Install with: pip install cvzone")

try:
    from backend.storage.azure_client import AzureBlobClient
    AZURE_AVAILABLE = True
except ImportError:
    AZURE_AVAILABLE = False


# Configuration
MODEL_PATH = os.getenv('MODEL_PATH', 'models/latest_model.h5')
LABELS_PATH = os.getenv('LABELS_PATH', 'models/labels.txt')
IMG_SIZE = 300
OFFSET = 20

# Initialize FastAPI app
app = FastAPI(
    title="SignSync API",
    description="Real-time sign language recognition API",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
detector = None
classifier = None
labels = []
model_loaded = False
blob_client = None


class PredictionRequest(BaseModel):
    """Request model for image prediction."""
    image_base64: str
    hand_mode: Optional[str] = "single"  # "single" or "double"


class PredictionResponse(BaseModel):
    """Response model for predictions."""
    prediction: str
    confidence: float
    all_predictions: List[dict]
    processing_time_ms: float


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    model_loaded: bool
    num_classes: int
    labels: List[str]


def load_model():
    """Load the sign language recognition model."""
    global detector, classifier, labels, model_loaded
    
    try:
        # Initialize hand detector
        detector = HandDetector(maxHands=2)
        print("Hand detector initialized")
        
        # Load classifier if model files exist
        model_path = Path(MODEL_PATH)
        labels_path = Path(LABELS_PATH)
        
        if model_path.exists() and labels_path.exists():
            # Load labels
            with open(labels_path, 'r') as f:
                labels = [line.strip() for line in f if line.strip()]
            
            try:
                print(f"Attempting to load model from {model_path}...")
                
                # Import keras locally
                import keras
                from keras.layers import DepthwiseConv2D
                import numpy as np
                
                # Fix for 'groups' argument issue in older/newer TF versions
                class FixedDepthwiseConv2D(DepthwiseConv2D):
                    def __init__(self, **kwargs):
                        if 'groups' in kwargs:
                            del kwargs['groups']
                        super().__init__(**kwargs)

                custom_objects = {'DepthwiseConv2D': FixedDepthwiseConv2D}
                
                # Load the model using keras directly
                model = keras.models.load_model(
                    str(model_path),
                    custom_objects=custom_objects,
                    compile=False
                )
                
                # Custom Classifier wrapper to match cvzone interface
                class CustomClassifier:
                    def __init__(self, model):
                        self.model = model
                        
                    def getPrediction(self, img, draw=False):
                        # Preprocess image for Teachable Machine model (224x224, normalized)
                        imgResize = cv2.resize(img, (224, 224))
                        imgNormalized = np.asarray(imgResize, dtype=np.float32)
                        imgNormalized = (imgNormalized / 127.5) - 1.0
                        imgExpanded = np.expand_dims(imgNormalized, axis=0)
                        
                        # Predict
                        prediction = self.model.predict(imgExpanded, verbose=0)
                        index = np.argmax(prediction)
                        return prediction[0], index

                classifier = CustomClassifier(model)
                model_loaded = True
                print(f"✅ Model loaded successfully: {len(labels)} classes")
                
            except Exception as model_error:
                print(f"❌ Error loading model: {model_error}")
                import traceback
                traceback.print_exc()
                model_loaded = False
        else:
            print(f"Model files not found. Model: {model_path}, Labels: {labels_path}")
            model_loaded = False
            
    except Exception as e:
        print(f"Error in load_model: {e}")
        model_loaded = False


def init_storage():
    """Initialize Azure Storage connection."""
    global blob_client
    
    if not AZURE_AVAILABLE:
        print("Azure Storage client not available (missing dependencies).")
        return

    try:
        container_name = os.getenv("AZURE_CONTAINER_NAME", "signsync-data")
        connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
        
        if connection_string:
            blob_client = AzureBlobClient(container_name, connection_string)
            print(f"✅ Azure Storage initialized. Container: {container_name}")
        else:
            print("⚠️ Azure Connection String not found. Data upload will be disabled.")
            
    except Exception as e:
        print(f"❌ Failed to initialize Azure Storage: {e}")


def process_hand_image(img: np.ndarray, hand_mode: str = "single") -> Optional[np.ndarray]:
    """
    Process image to extract hand region on white background.
    
    Returns processed image ready for classification, or None if no hands detected.
    """
    if detector is None:
        return None
    
    hands, _ = detector.findHands(img, draw=False)
    
    if not hands:
        return None
    
    # Check if we have enough hands for the mode
    if hand_mode == "single" and len(hands) < 1:
        return None
    if hand_mode == "double" and len(hands) < 2:
        return None
    
    # Create white background
    imgWhite = np.ones((IMG_SIZE, IMG_SIZE, 3), np.uint8) * 255
    
    # Get bounding box
    if hand_mode == "single":
        x, y, w, h = hands[0]['bbox']
    else:
        # Combine bounding boxes for two hands
        x1, y1, w1, h1 = hands[0]['bbox']
        x2, y2, w2, h2 = hands[1]['bbox']
        x = min(x1, x2)
        y = min(y1, y2)
        w = max(x1 + w1, x2 + w2) - x
        h = max(y1 + h1, y2 + h2) - y
    
    # Crop hand region
    imgCrop = img[
        max(0, y - OFFSET):min(img.shape[0], y + h + OFFSET),
        max(0, x - OFFSET):min(img.shape[1], x + w + OFFSET)
    ]
    
    if imgCrop.size == 0:
        return None
    
    # Resize and center on white background
    aspectRatio = h / w if w > 0 else 0
    
    if aspectRatio > 1:
        k = IMG_SIZE / h
        wCal = int(k * w)
        imgResize = cv2.resize(imgCrop, (wCal, IMG_SIZE))
        wGap = (IMG_SIZE - wCal) // 2
        imgWhite[:, wGap:wCal + wGap] = imgResize
    else:
        k = IMG_SIZE / w
        hCal = int(k * h)
        imgResize = cv2.resize(imgCrop, (IMG_SIZE, hCal))
        hGap = (IMG_SIZE - hCal) // 2
        imgWhite[hGap:hCal + hGap, :] = imgResize
    
    return imgWhite


def decode_base64_image(image_base64: str) -> np.ndarray:
    """Decode base64 image string to OpenCV image."""
    try:
        # Remove data URL prefix if present
        if ',' in image_base64:
            image_base64 = image_base64.split(',')[1]
        
        # Decode base64
        image_bytes = base64.b64decode(image_base64)
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise ValueError("Failed to decode image")
        
        return img
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Invalid image data: {str(e)}")


@app.on_event("startup")
async def startup_event():
    """Initialize model and storage on startup."""
    load_model()
    init_storage()


@app.get("/", response_model=dict)
async def root():
    """Root endpoint."""
    return {
        "message": "SignSync API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "predict": "/predict",
            "predict_file": "/predict/file",
            "docs": "/docs"
        }
    }


@app.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint."""
    return HealthResponse(
        status="healthy" if model_loaded else "model_not_loaded",
        model_loaded=model_loaded,
        num_classes=len(labels),
        labels=labels
    )


@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    """
    Predict sign language gesture from base64-encoded image.
    
    Request body should contain:
    - image_base64: Base64-encoded image (with or without data URL prefix)
    - hand_mode: "single" or "double" (optional, default: "single")
    """
    if not model_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    start_time = time.time()
    
    try:
        # Decode image
        img = decode_base64_image(request.image_base64)
        
        # FIX: Rotate image 90 degrees counter-clockwise to fix phone orientation
        img = cv2.rotate(img, cv2.ROTATE_90_COUNTERCLOCKWISE)
        
        # DEBUG: Save the received image to check orientation/color
        # cv2.imwrite("debug_received.jpg", img)
        
        # Convert BGR (OpenCV default) to RGB (Model expectation)
        img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        # Process hand
        processed_img = process_hand_image(img, request.hand_mode)
        
        if processed_img is None:
            raise HTTPException(
                status_code=400,
                detail=f"No hands detected in {request.hand_mode} mode"
            )
        
        # DEBUG: Save the processed image to check what the model actually sees
        # cv2.imwrite("debug_processed.jpg", cv2.cvtColor(processed_img, cv2.COLOR_RGB2BGR))
        
        # Get prediction
        prediction_scores, index = classifier.getPrediction(processed_img, draw=False)
        
        if index < 0 or index >= len(labels):
            raise HTTPException(status_code=500, detail="Invalid prediction index")
        
        prediction_label = labels[index]
        confidence = float(prediction_scores[index])
        
        # Get all predictions sorted by confidence
        all_predictions = [
            {"label": labels[i], "confidence": float(score)}
            for i, score in enumerate(prediction_scores)
        ]
        all_predictions.sort(key=lambda x: x["confidence"], reverse=True)
        
        processing_time = (time.time() - start_time) * 1000  # Convert to ms
        
        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            all_predictions=all_predictions[:5],  # Top 5
            processing_time_ms=processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@app.post("/predict/file")
async def predict_file(
    file: UploadFile = File(...),
    hand_mode: str = "single"
):
    """
    Predict sign language gesture from uploaded image file.
    
    Accepts image files (jpg, png, etc.) via multipart/form-data.
    """
    if not model_loaded:
        raise HTTPException(status_code=503, detail="Model not loaded")
    
    if hand_mode not in ["single", "double"]:
        raise HTTPException(status_code=400, detail="hand_mode must be 'single' or 'double'")
    
    start_time = time.time()
    
    try:
        # Read file
        contents = await file.read()
        nparr = np.frombuffer(contents, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid image file")
        
        # Process hand
        processed_img = process_hand_image(img, hand_mode)
        
        if processed_img is None:
            raise HTTPException(
                status_code=400,
                detail=f"No hands detected in {hand_mode} mode"
            )
        
        # Get prediction
        prediction_scores, index = classifier.getPrediction(processed_img, draw=False)
        
        if index < 0 or index >= len(labels):
            raise HTTPException(status_code=500, detail="Invalid prediction index")
        
        prediction_label = labels[index]
        confidence = float(prediction_scores[index])
        
        # Get all predictions
        all_predictions = [
            {"label": labels[i], "confidence": float(score)}
            for i, score in enumerate(prediction_scores)
        ]
        all_predictions.sort(key=lambda x: x["confidence"], reverse=True)
        
        processing_time = (time.time() - start_time) * 1000
        
        return PredictionResponse(
            prediction=prediction_label,
            confidence=confidence,
            all_predictions=all_predictions[:5],
            processing_time_ms=processing_time
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


@app.post("/upload-data")
async def upload_data(
    file: UploadFile = File(...),
    label: str = Form(...),
    user_id: str = Form(None)
):
    """
    Upload data (video/image) to Azure Blob Storage for training.
    """
    if not blob_client:
        raise HTTPException(status_code=503, detail="Azure Storage not configured")
        
    try:
        # Create a unique filename
        timestamp = int(time.time())
        ext = Path(file.filename).suffix
        filename = f"{label}/{timestamp}_{user_id or 'anon'}{ext}"
        
        # Save to temp file
        import tempfile
        import shutil
        
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            shutil.copyfileobj(file.file, tmp)
            tmp_path = tmp.name
            
        # Upload to Azure
        try:
            blob_url = blob_client.upload_file(
                tmp_path, 
                filename, 
                metadata={"label": label, "user_id": user_id or "anonymous"}
            )
            return {"status": "success", "url": blob_url}
        finally:
            os.unlink(tmp_path)
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")


@app.post("/reload-model")
async def reload_model():
    """Reload the model (useful after training new models)."""
    load_model()
    return {"status": "success", "model_loaded": model_loaded}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=os.getenv("API_HOST", "0.0.0.0"),
        port=int(os.getenv("API_PORT", 8000)),
        reload=True
    )

