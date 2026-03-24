# SignSync - Full-Featured Sign Language Interpreter MVP

SignSync is a comprehensive sign language interpretation system that translates sign language gestures into text in real-time and provides avatar-based sign animation for bidirectional communication.

## 🎯 Project Overview

SignSync provides:
- **Real-time Sign-to-Text Translation**: Uses computer vision and ML to translate sign language gestures into text
- **Text-to-Sign Avatar Animation**: Animated avatars that display sign language from speech/text input
- **Chrome/Google Meet Extension**: Live captions and optional avatars during online meetings
- **KSL Dictionary Integration**: Downloads and processes Kenyan Sign Language (KSL) dictionary videos
- **Cloud Storage**: AWS S3 integration for videos, frames, and processed data
- **Incremental Learning**: Continuous model improvement with new video datasets

## 📁 Project Structure

```
SignSync/
├── backend/                    # Backend services
│   ├── api/                    # FastAPI inference server
│   ├── training/               # Model training scripts
│   ├── preprocessing/          # Video preprocessing pipeline
│   └── storage/                # AWS S3 integration
├── frontend/                   # React web application
├── extension/                  # Chrome/Google Meet extension
├── avatars/                    # Avatar animation system
├── scripts/                    # Utility scripts
│   ├── download_ksl.py        # KSL video downloader
│   └── setup_aws.py           # AWS configuration
├── data/                       # Local data storage (gitignored)
├── models/                     # Trained models (gitignored)
└── docs/                       # Documentation

```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Node.js 18+
- AWS Account (for S3 storage)
- Chrome browser (for extension)

### Installation

1. **Create and activate virtual environment (REQUIRED):**
```bash
cd SignSync

# Windows
python -m venv venv
venv\Scripts\activate

# Mac/Linux
python3 -m venv venv
source venv/bin/activate

# You should see (venv) in your prompt
```

2. **Install Python dependencies:**
```bash
pip install -r requirements.txt
```

3. **Quick setup (optional - copies existing model):**
```bash
python setup_local.py
```

2. **Setup AWS S3:**
```bash
python scripts/setup_aws.py
# Follow prompts to configure AWS credentials and create S3 buckets
```

3. **Download KSL videos:**
```bash
python scripts/download_ksl.py --urls-file data/ksl_urls.txt --output data/ksl_videos/
```

4. **Preprocess videos:**
```bash
python backend/preprocessing/process_videos.py --input data/ksl_videos/ --output data/processed/
```

5. **Train initial model:**
```bash
python backend/training/train_model.py --data data/processed/ --output models/
```

6. **Start backend API:**
```bash
cd backend/api
uvicorn main:app --reload --port 8000
```

7. **Start frontend:**
```bash
cd frontend
npm install
npm start
```

8. **Load Chrome extension:**
- Open Chrome and go to `chrome://extensions/`
- Enable "Developer mode"
- Click "Load unpacked" and select the `extension/` directory

## 📚 Detailed Documentation

See [docs/README.md](docs/README.md) for comprehensive documentation on:
- System architecture
- API endpoints
- Training procedures
- Extension setup
- Deployment guide

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# AWS Configuration
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_VIDEOS=signsync-videos
S3_BUCKET_FRAMES=signsync-frames
S3_BUCKET_LANDMARKS=signsync-landmarks
S3_BUCKET_MODELS=signsync-models

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
MODEL_PATH=models/latest_model.h5

# Frontend Configuration
REACT_APP_API_URL=http://localhost:8000
```

## 🧪 Testing

```bash
# Run backend tests
pytest backend/tests/

# Run frontend tests
cd frontend && npm test

# Run integration tests
pytest tests/integration/
```

## 🔒 Privacy & Security

- All video uploads are encrypted in transit and at rest
- User data is stored securely in AWS S3 with access controls
- Extension only processes video locally or with explicit user consent
- No data is shared with third parties without explicit permission

## ♿ Accessibility

- Low-latency predictions (<100ms)
- High-contrast caption display
- Adjustable caption size and position
- Keyboard shortcuts for extension controls
- Screen reader compatible

## 📈 Roadmap

- [x] Core video processing pipeline
- [x] Model training infrastructure
- [x] Real-time inference API
- [x] Frontend web application
- [x] Chrome extension prototype
- [x] AWS S3 integration
- [ ] Production model optimization
- [ ] Multi-language support
- [ ] Advanced avatar animations
- [ ] Mobile app support

## 🤝 Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines.

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

