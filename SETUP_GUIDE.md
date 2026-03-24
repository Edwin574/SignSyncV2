# SignSync Setup Guide

## Quick Start - Step by Step

### Step 1: Create Virtual Environment (REQUIRED)

**On Windows:**
```bash
# Create venv
python -m venv venv

# Activate venv
venv\Scripts\activate

# You should see (venv) in your prompt
```

**On Mac/Linux:**
```bash
# Create venv
python3 -m venv venv

# Activate venv
source venv/bin/activate

# You should see (venv) in your prompt
```

### Step 2: Install Python Dependencies

```bash
# Make sure venv is activated (you should see (venv) in prompt)
pip install -r requirements.txt
```

### Step 3: Test Without AWS (Local Testing)

**You can test locally WITHOUT AWS!** AWS is optional and only needed for:
- Storing videos in the cloud
- Sharing data across machines
- Production deployment

For local testing, everything works with local file storage.

### Step 4: Test with Existing Model

The project already has a model in `backend/Hand sign detection/Model/`. You can use it for testing:

```bash
# Copy the existing model to the expected location
mkdir -p models
copy "backend\Hand sign detection\Model\keras_model.h5" models\latest_model.h5
copy "backend\Hand sign detection\Model\labels.txt" models\labels.txt
```

### Step 5: Start the API

```bash
# Make sure venv is activated
cd backend/api
uvicorn main:app --reload --port 8000
```

### Step 6: Test the API

Open another terminal (keep venv activated) and test:

```bash
# Health check
curl http://localhost:8000/health

# Or open in browser
# http://localhost:8000/health
```

### Step 7: Start Frontend (Optional)

```bash
# In a new terminal
cd frontend
npm install
npm start
```

## Getting KSL Videos

### Option 1: Kenya Sign Language Website

1. Go to the Kenya Sign Language dictionary website
2. Find video URLs for signs you want to train
3. Create a file `data/ksl_urls.txt` with one URL per line:

```
https://example.com/ksl/hello.mp4
https://example.com/ksl/thanks.mp4
https://example.com/ksl/yes.mp4
```

4. Or use JSON format `data/ksl_urls.json`:

```json
[
  {
    "url": "https://example.com/ksl/hello.mp4",
    "name": "hello_1",
    "label": "Hello"
  }
]
```

### Option 2: Use Your Own Videos

You can also use videos from your computer:

```bash
# Just organize them in folders by sign name
data/ksl_videos/
  Hello/
    video1.mp4
    video2.mp4
  Thanks/
    video1.mp4
```

Then skip the download step and go straight to preprocessing.

## AWS Setup (OPTIONAL - Only if you want cloud storage)

### When You Need AWS:
- Storing large datasets in the cloud
- Sharing data across multiple machines
- Production deployment
- Backup and versioning

### When You DON'T Need AWS:
- Local development and testing
- Small datasets
- Single machine use

### If You Want to Use AWS:

1. **Create AWS Account** (free tier available):
   - Go to https://aws.amazon.com/
   - Sign up (requires credit card, but free tier is generous)

2. **Get Access Keys**:
   - Go to AWS Console → IAM → Users
   - Create a user with S3 permissions
   - Generate access key and secret key

3. **Configure Credentials**:

   **Option A: Environment Variables**
   ```bash
   # Windows PowerShell
   $env:AWS_ACCESS_KEY_ID="your_key"
   $env:AWS_SECRET_ACCESS_KEY="your_secret"
   $env:AWS_REGION="us-east-1"
   
   # Windows CMD
   set AWS_ACCESS_KEY_ID=your_key
   set AWS_SECRET_ACCESS_KEY=your_secret
   set AWS_REGION=us-east-1
   
   # Mac/Linux
   export AWS_ACCESS_KEY_ID=your_key
   export AWS_SECRET_ACCESS_KEY=your_secret
   export AWS_REGION=us-east-1
   ```

   **Option B: AWS CLI** (recommended)
   ```bash
   pip install awscli
   aws configure
   # Enter your access key, secret key, and region
   ```

4. **Setup S3 Buckets**:
   ```bash
   python scripts/setup_aws.py
   ```

## Testing Checklist

### ✅ Basic Test (No AWS, No Videos)

1. [ ] Create and activate venv
2. [ ] Install dependencies: `pip install -r requirements.txt`
3. [ ] Copy existing model to `models/` directory
4. [ ] Start API: `uvicorn backend.api.main:app --reload`
5. [ ] Test health endpoint: `curl http://localhost:8000/health`
6. [ ] Open frontend: `cd frontend && npm install && npm start`
7. [ ] Test with webcam in browser

### ✅ With KSL Videos

1. [ ] Get KSL video URLs
2. [ ] Create `data/ksl_urls.txt` with URLs
3. [ ] Download: `python scripts/download_ksl.py --urls-file data/ksl_urls.txt --output data/ksl_videos/`
4. [ ] Preprocess: `python backend/preprocessing/process_videos.py --input data/ksl_videos/ --output data/processed/`
5. [ ] Train: `python backend/training/train_model.py --data data/processed/ --output models/`

### ✅ With AWS (Optional)

1. [ ] Create AWS account
2. [ ] Configure credentials
3. [ ] Run setup: `python scripts/setup_aws.py`
4. [ ] Use `--upload-s3` flags in scripts

## Common Issues

### "Module not found" errors
- Make sure venv is activated
- Reinstall: `pip install -r requirements.txt`

### "Model not found" errors
- Copy existing model: `copy "backend\Hand sign detection\Model\*.h5" models\`
- Or train a new model first

### "AWS credentials not found"
- AWS is optional! Remove `--upload-s3` flags to use local storage
- Or configure AWS credentials if you want cloud storage

### "Camera not working"
- Grant browser permissions
- Check camera is not used by another app
- Try different browser

## Next Steps After Setup

1. **Test with existing model** - Use the model in `backend/Hand sign detection/Model/`
2. **Get KSL videos** - Download from Kenya Sign Language website
3. **Train new model** - Use your videos to improve accuracy
4. **Test Chrome extension** - Load extension and test in Google Meet

## Need Help?

- Check `docs/` directory for detailed documentation
- Review error messages carefully
- Test components individually (API, then frontend, then extension)







