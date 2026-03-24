# Fix Model Loading Issue

## Problem

The model is not loading because of TensorFlow version compatibility. The error shows:
```
Unrecognized keyword arguments passed to DepthwiseConv2D: {'groups': 1}
```

This happens because the model was saved with TensorFlow 2.12.0, but you're using TensorFlow 2.15.0.

## Solutions (Choose One)

### Solution 1: Use Existing Flask Backend (Easiest - Recommended)

The existing Flask backend in `backend/Hand sign detection/` already works with the model:

```powershell
cd "backend\Hand sign detection"
python app.py
```

This will run on port 5000 and works with your existing model.

### Solution 2: Downgrade TensorFlow

```powershell
pip install tensorflow==2.12.0 keras==2.12.0
```

Then restart the API:
```powershell
cd backend\api
uvicorn main:app --reload --port 8000
```

### Solution 3: Train a New Model

Train a new model with the current TensorFlow version:

```powershell
# After getting KSL videos and preprocessing
python backend/training/train_model.py --data data/processed/ --output models/
```

This will create a model compatible with TensorFlow 2.15.0.

## Quick Test with Flask Backend

1. **Stop the FastAPI server** (Ctrl+C)

2. **Start Flask backend:**
   ```powershell
   cd "backend\Hand sign detection"
   python app.py
   ```

3. **Test it:**
   - Open: http://localhost:5000/status
   - The Flask backend has the same functionality and works with your existing model

## Why This Happened

- Your existing model (`backend/Hand sign detection/Model/keras_model.h5`) was trained/saved with TensorFlow 2.12.0
- The new requirements.txt specifies TensorFlow 2.15.0
- TensorFlow 2.15.0 removed the `groups` parameter from `DepthwiseConv2D`, causing the compatibility error

## Recommendation

**For now, use Solution 1** (Flask backend) to test everything. Then later, when you train new models with KSL videos, they'll be compatible with TensorFlow 2.15.0.







