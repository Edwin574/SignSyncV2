# SignSync Quick Start - 5 Minutes

## Minimal Setup (No AWS, No Videos Needed)

### 1. Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux  
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Use Existing Model

```bash
# Windows
mkdir models
copy "backend\Hand sign detection\Model\keras_model.h5" models\latest_model.h5
copy "backend\Hand sign detection\Model\labels.txt" models\labels.txt

# Mac/Linux
mkdir -p models
cp "backend/Hand sign detection/Model/keras_model.h5" models/latest_model.h5
cp "backend/Hand sign detection/Model/labels.txt" models/labels.txt
```

### 4. Start API

```bash
cd backend/api
uvicorn main:app --reload --port 8000
```

### 5. Test It!

Open browser: http://localhost:8000/health

You should see:
```json
{
  "status": "healthy",
  "model_loaded": true,
  ...
}
```

### 6. Start Frontend (Optional)

```bash
# New terminal (keep venv activated)
cd frontend
npm install
npm start
```

Open: http://localhost:3000

## That's It! 🎉

You can now:
- Test the API at http://localhost:8000/docs
- Use the web app at http://localhost:3000
- Test predictions with your webcam

## Want to Add KSL Videos?

1. Get video URLs from Kenya Sign Language website
2. Create `data/ksl_urls.txt`:
   ```
   https://example.com/ksl/hello.mp4
   https://example.com/ksl/thanks.mp4
   ```
3. Download: `python scripts/download_ksl.py --urls-file data/ksl_urls.txt --output data/ksl_videos/`
4. Process: `python backend/preprocessing/process_videos.py --input data/ksl_videos/ --output data/processed/`
5. Train: `python backend/training/train_model.py --data data/processed/ --output models/`

## AWS? Not Needed!

AWS is **completely optional**. Only use it if you want:
- Cloud storage for large datasets
- Sharing data across machines
- Production deployment

For local testing, everything works without AWS!







