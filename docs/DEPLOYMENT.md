# SignSync Deployment Guide

## Local Development Setup

### Prerequisites

- Python 3.9+
- Node.js 18+
- AWS Account (for S3, optional for local dev)
- Webcam (for testing)

### Step 1: Python Environment

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: AWS Setup (Optional)

```bash
# Configure AWS credentials
aws configure
# OR set environment variables:
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_REGION=us-east-1

# Setup S3 buckets
python scripts/setup_aws.py
```

### Step 3: Download and Process Videos

```bash
# Create URLs file (data/ksl_urls.txt or data/ksl_urls.json)
# Format: One URL per line, or JSON array with {url, name, label}

# Download videos
python scripts/download_ksl.py \
    --urls-file data/ksl_urls.txt \
    --output data/ksl_videos/

# Process videos (extract frames and landmarks)
python backend/preprocessing/process_videos.py \
    --input data/ksl_videos/ \
    --output data/processed/ \
    --fps 2.0
```

### Step 4: Train Model

```bash
# Initial training
python backend/training/train_model.py \
    --data data/processed/ \
    --output models/ \
    --epochs 50 \
    --batch-size 32

# Incremental training (add new data)
python backend/training/train_model.py \
    --data data/processed/ \
    --output models/ \
    --continue-from models/latest_model.h5 \
    --epochs 20
```

### Step 5: Start Backend API

```bash
cd backend/api
uvicorn main:app --reload --port 8000
```

### Step 6: Start Frontend

```bash
cd frontend
npm install
npm start
```

### Step 7: Load Chrome Extension

1. Open Chrome → `chrome://extensions/`
2. Enable "Developer mode"
3. Click "Load unpacked"
4. Select `extension/` directory
5. Configure API URL in extension popup

## Production Deployment

### Backend API (AWS EC2 / Docker)

#### Option 1: Docker

```dockerfile
# Dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["uvicorn", "backend.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```bash
docker build -t signsync-api .
docker run -p 8000:8000 \
    -e AWS_ACCESS_KEY_ID=... \
    -e AWS_SECRET_ACCESS_KEY=... \
    -e MODEL_PATH=/app/models/latest_model.h5 \
    signsync-api
```

#### Option 2: EC2

```bash
# On EC2 instance
git clone <repo>
cd SignSync
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Download model from S3
aws s3 cp s3://signsync-models/latest_model.h5 models/
aws s3 cp s3://signsync-models/labels.txt models/

# Start with systemd
sudo systemctl start signsync-api
```

### Frontend (AWS S3 / CloudFront)

```bash
cd frontend
npm run build

# Upload to S3
aws s3 sync build/ s3://signsync-frontend/
aws cloudfront create-invalidation --distribution-id <id> --paths "/*"
```

### Environment Variables

Create `.env` file:

```env
# AWS
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
AWS_REGION=us-east-1
S3_BUCKET_VIDEOS=signsync-videos
S3_BUCKET_FRAMES=signsync-frames
S3_BUCKET_LANDMARKS=signsync-landmarks
S3_BUCKET_MODELS=signsync-models

# API
API_HOST=0.0.0.0
API_PORT=8000
MODEL_PATH=models/latest_model.h5
LABELS_PATH=models/labels.txt

# Frontend
REACT_APP_API_URL=https://api.signsync.com
```

## Monitoring

### Health Checks

```bash
# Check API health
curl http://localhost:8000/health

# Expected response:
{
  "status": "healthy",
  "model_loaded": true,
  "num_classes": 37,
  "labels": [...]
}
```

### Logging

- API logs: Check uvicorn output or systemd logs
- Frontend logs: Browser console
- Extension logs: Chrome extension console

## Scaling

### Horizontal Scaling

- Deploy multiple API instances behind load balancer
- Use S3 for shared model storage
- Consider Redis for caching predictions

### Vertical Scaling

- Use GPU instances for faster inference
- Increase batch sizes for training
- Use larger EC2 instances

## Security

1. **API Security**:
   - Use HTTPS (Let's Encrypt or AWS Certificate Manager)
   - Add API key authentication
   - Rate limiting
   - CORS configuration

2. **AWS Security**:
   - IAM roles with least privilege
   - S3 bucket policies
   - Encrypted S3 buckets
   - VPC for EC2 instances

3. **Extension Security**:
   - Content Security Policy
   - Validate API URLs
   - No external data transmission

## Backup & Recovery

### Models

```bash
# Backup models to S3
aws s3 sync models/ s3://signsync-models-backup/

# Restore from S3
aws s3 sync s3://signsync-models-backup/ models/
```

### Data

- S3 versioning enabled
- Regular backups of processed data
- Database backups if using database

## Troubleshooting

### API not starting

- Check Python version (3.9+)
- Verify model files exist
- Check port availability
- Review error logs

### Extension not working

- Verify API is accessible
- Check CORS settings
- Review browser console
- Verify permissions

### Low accuracy

- Add more training data
- Fine-tune hyperparameters
- Check data quality
- Verify preprocessing

## Cost Estimation

### AWS Costs (Monthly)

- S3 Storage: ~$0.023/GB
- EC2 t3.medium: ~$30/month
- Data Transfer: ~$0.09/GB
- CloudFront: ~$0.085/GB

### Example (1000 users)

- Storage: 100GB = $2.30
- Compute: 1 instance = $30
- Transfer: 50GB = $4.50
- **Total: ~$37/month**







