# SignSync API Documentation

## Base URL

- Local: `http://localhost:8000`
- Production: `https://api.signsync.com`

## Authentication

Currently no authentication required. In production, add API keys.

## Endpoints

### GET /

Root endpoint with API information.

**Response**:
```json
{
  "message": "SignSync API",
  "version": "1.0.0",
  "endpoints": {
    "health": "/health",
    "predict": "/predict",
    "predict_file": "/predict/file",
    "docs": "/docs"
  }
}
```

### GET /health

Health check endpoint.

**Response**:
```json
{
  "status": "healthy",
  "model_loaded": true,
  "num_classes": 37,
  "labels": ["Hello", "Thanks", "Yes", ...]
}
```

**Status Codes**:
- `200`: API is healthy
- `503`: Model not loaded

### POST /predict

Predict sign language gesture from base64-encoded image.

**Request Body**:
```json
{
  "image_base64": "base64_encoded_image_string",
  "hand_mode": "single"  // or "double"
}
```

**Response**:
```json
{
  "prediction": "Hello",
  "confidence": 0.95,
  "all_predictions": [
    {"label": "Hello", "confidence": 0.95},
    {"label": "Thanks", "confidence": 0.03},
    ...
  ],
  "processing_time_ms": 45.2
}
```

**Status Codes**:
- `200`: Success
- `400`: No hands detected or invalid image
- `422`: Validation error
- `500`: Server error
- `503`: Model not loaded

### POST /predict/file

Predict from uploaded image file.

**Request**:
- Method: `POST`
- Content-Type: `multipart/form-data`
- Body: File upload with key `file`
- Query params: `hand_mode` (optional, default: "single")

**Response**: Same as `/predict`

**Status Codes**: Same as `/predict`

### POST /reload-model

Reload the model (useful after training).

**Response**:
```json
{
  "status": "success",
  "model_loaded": true
}
```

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message"
}
```

## Rate Limiting

Currently no rate limiting. In production, implement:
- 100 requests/minute per IP
- 1000 requests/hour per API key

## Example Usage

### Python

```python
import requests
import base64

# Read image
with open("image.jpg", "rb") as f:
    image_data = base64.b64encode(f.read()).decode()

# Predict
response = requests.post(
    "http://localhost:8000/predict",
    json={
        "image_base64": image_data,
        "hand_mode": "single"
    }
)

result = response.json()
print(f"Prediction: {result['prediction']}")
print(f"Confidence: {result['confidence']}")
```

### JavaScript

```javascript
// Capture frame from video
const canvas = document.createElement('canvas');
canvas.width = video.videoWidth;
canvas.height = video.videoHeight;
const ctx = canvas.getContext('2d');
ctx.drawImage(video, 0, 0);
const imageData = canvas.toDataURL('image/jpeg');

// Predict
const response = await fetch('http://localhost:8000/predict', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json',
    },
    body: JSON.stringify({
        image_base64: imageData.split(',')[1],
        hand_mode: 'single'
    })
});

const result = await response.json();
console.log('Prediction:', result.prediction);
```

### cURL

```bash
# Encode image
IMAGE_B64=$(base64 -i image.jpg)

# Predict
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d "{\"image_base64\": \"$IMAGE_B64\", \"hand_mode\": \"single\"}"
```

## WebSocket Support (Future)

For real-time streaming, WebSocket support may be added:

```
ws://localhost:8000/ws
```

Send frames continuously, receive predictions in real-time.







