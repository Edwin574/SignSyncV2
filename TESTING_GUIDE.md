# SignSync Testing Guide

## API is Running! ✅

Your API is successfully running on `http://localhost:8000`

## Quick Tests

### 1. Check API Health

Open in browser: **http://localhost:8000/health**

You should see:
```json
{
  "status": "healthy" or "model_not_loaded",
  "model_loaded": true or false,
  "num_classes": 37,
  "labels": ["Hello", "Thanks", ...]
}
```

**If model_not_loaded:**
- Copy existing model: `copy "backend\Hand sign detection\Model\*.h5" models\latest_model.h5`
- Copy labels: `copy "backend\Hand sign detection\Model\labels.txt" models\labels.txt`
- Restart API or call: `POST http://localhost:8000/reload-model`

### 2. Interactive API Documentation

Open in browser: **http://localhost:8000/docs**

This gives you:
- All available endpoints
- Try it out functionality
- Test predictions directly in browser

### 3. Start Frontend Web App

**In a NEW terminal** (keep API running):

```bash
# Make sure you're in the project root
cd C:\Projects\SignSync

# Navigate to frontend
cd frontend

# Install dependencies (first time only)
npm install

# Start frontend
npm start
```

This will:
- Open browser at `http://localhost:3000`
- Show live camera feed
- Make predictions in real-time

### 4. Test with Existing Model

If you have the model loaded, you can test predictions:

**Option A: Using /docs interface**
1. Go to http://localhost:8000/docs
2. Click on `/predict` endpoint
3. Click "Try it out"
4. Upload an image file with hands
5. Click "Execute"

**Option B: Using curl (PowerShell)**
```powershell
# First, encode an image to base64
$imageBytes = [System.IO.File]::ReadAllBytes("path\to\your\image.jpg")
$base64 = [System.Convert]::ToBase64String($imageBytes)

# Then send request
$body = @{
    image_base64 = $base64
    hand_mode = "single"
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/predict" -Method Post -Body $body -ContentType "application/json"
```

## Troubleshooting

### Model Not Loading?

1. **Check if model files exist:**
   ```powershell
   dir models\
   ```
   Should show: `latest_model.h5` and `labels.txt`

2. **Copy existing model:**
   ```powershell
   mkdir models
   copy "backend\Hand sign detection\Model\keras_model.h5" models\latest_model.h5
   copy "backend\Hand sign detection\Model\labels.txt" models\labels.txt
   ```

3. **Reload model:**
   - Visit: http://localhost:8000/reload-model
   - Or restart the API

### Frontend Not Connecting?

1. **Check API is running** on port 8000
2. **Check frontend .env** has correct API URL:
   ```
   REACT_APP_API_URL=http://localhost:8000
   ```
3. **Check browser console** for errors

### No Predictions?

1. **Make sure hands are visible** in the image
2. **Check hand_mode** matches your image (single vs double hands)
3. **Check model is loaded** via /health endpoint
4. **Try different images** with clear hand gestures

## Next Steps

1. ✅ API is running
2. ✅ Test /health endpoint
3. ✅ View /docs for API documentation
4. ⏭️ Start frontend: `cd frontend && npm start`
5. ⏭️ Test with webcam in browser
6. ⏭️ Get KSL videos and train new model
7. ⏭️ Load Chrome extension

## Quick Command Reference

```bash
# Start API (from backend/api)
uvicorn main:app --reload --port 8000

# Start Frontend (from frontend/)
npm start

# Check health
curl http://localhost:8000/health

# View docs
# Open: http://localhost:8000/docs
```



