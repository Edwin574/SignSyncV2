# SignSync Architecture

## System Overview

SignSync is a full-featured sign language interpretation system with the following components:

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Layer                          │
├─────────────────────────────────────────────────────────────┤
│  React Web App  │  Chrome Extension  │  Avatar System       │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                     API Layer                               │
├─────────────────────────────────────────────────────────────┤
│              FastAPI Backend (Real-time Inference)          │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  ML Pipeline                                │
├─────────────────────────────────────────────────────────────┤
│  Video Download → Preprocessing → Training → Inference       │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  Storage Layer                              │
├─────────────────────────────────────────────────────────────┤
│              AWS S3 (Videos, Frames, Models)                 │
└─────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Video Download & Processing

**Script**: `scripts/download_ksl.py`
- Downloads KSL dictionary videos from URLs
- Supports batch downloading
- Optional S3 upload

**Pipeline**: `backend/preprocessing/process_videos.py`
- Extracts frames from videos at configurable FPS
- Uses MediaPipe to extract hand landmarks
- Stores frames and landmarks locally or in S3

### 2. Model Training

**Script**: `backend/training/train_model.py`
- Builds CNN model for sign recognition
- Supports incremental learning
- Can continue training from existing models
- Handles new classes dynamically

**Model Architecture**:
- Input: 224x224x3 RGB images or landmark features
- Convolutional layers for feature extraction
- Dense layers for classification
- Softmax output for class probabilities

### 3. Real-Time Inference API

**Service**: `backend/api/main.py`
- FastAPI-based REST API
- Accepts base64 images or file uploads
- Returns predictions with confidence scores
- Low-latency processing (<100ms target)

**Endpoints**:
- `GET /health` - Health check
- `POST /predict` - Predict from base64 image
- `POST /predict/file` - Predict from uploaded file
- `POST /reload-model` - Reload model

### 4. Frontend Web Application

**Location**: `frontend/`
- React-based single-page application
- Real-time camera feed
- Live prediction display
- Sentence building
- Accessible UI with high contrast support

### 5. Chrome Extension

**Location**: `extension/`
- Content script injects into Google Meet
- Captures video frames
- Sends to API for prediction
- Overlays captions on screen
- Optional avatar display

### 6. Avatar System

**Location**: `avatars/`
- 2D canvas-based avatar
- Animates sign language gestures
- Text-to-sign conversion
- Extensible for 3D models

### 7. AWS S3 Integration

**Module**: `backend/storage/s3_client.py`
- Handles all S3 operations
- Upload/download videos, frames, landmarks, models
- Presigned URLs for temporary access
- Metadata support

## Data Flow

### Training Pipeline

```
KSL Videos → Download → Preprocess → Extract Frames → Extract Landmarks
                                                           ↓
                                                    Train Model
                                                           ↓
                                                    Save to S3
```

### Inference Pipeline

```
Camera/Video → Frame Capture → Hand Detection → Image Preprocessing
                                                           ↓
                                                    Model Inference
                                                           ↓
                                                    Prediction + Confidence
                                                           ↓
                                                    Display Caption/Avatar
```

## Incremental Learning

The system supports incremental learning:

1. New videos are downloaded and preprocessed
2. Existing model is loaded
3. Model is fine-tuned on new data
4. Output layer is adjusted if new classes are added
5. Model is saved and can be deployed

## Privacy & Security

- All video processing can be done locally
- API supports local deployment
- Extension only sends data to user-configured API
- No third-party data sharing
- Encrypted S3 storage

## Accessibility

- High contrast mode support
- Adjustable caption sizes
- Screen reader compatible
- Keyboard shortcuts
- Reduced motion support

## Scalability

- S3 storage for large datasets
- Model versioning
- Batch processing support
- API can be deployed on cloud infrastructure
- Extension works across multiple tabs

## Future Enhancements

- 3D avatar models
- Multi-language support
- Mobile app
- Edge device deployment
- Real-time video streaming
- Collaborative learning







