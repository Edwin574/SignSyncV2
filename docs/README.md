# SignSync Documentation

Welcome to the SignSync documentation. This directory contains comprehensive guides for using, developing, and deploying SignSync.

## Documentation Index

### Getting Started
- [Main README](../README.md) - Project overview and quick start
- [Architecture Guide](ARCHITECTURE.md) - System design and components
- [Deployment Guide](DEPLOYMENT.md) - Production deployment instructions

### API & Development
- [API Documentation](API.md) - REST API reference
- [Contributing Guide](../CONTRIBUTING.md) - How to contribute

### User Guides
- [Extension README](../extension/README.md) - Chrome extension setup
- [Avatar Demo](../avatars/avatar_demo.html) - Avatar system demo

## Quick Links

### For Users
1. Install the Chrome extension: See [extension/README.md](../extension/README.md)
2. Use the web app: See [Main README](../README.md)
3. Try the avatar: Open [avatars/avatar_demo.html](../avatars/avatar_demo.html) in a browser

### For Developers
1. Setup development environment: See [Deployment Guide](DEPLOYMENT.md#local-development-setup)
2. Understand the architecture: See [Architecture Guide](ARCHITECTURE.md)
3. API integration: See [API Documentation](API.md)

### For DevOps
1. Production deployment: See [Deployment Guide](DEPLOYMENT.md#production-deployment)
2. Monitoring: See [Deployment Guide](DEPLOYMENT.md#monitoring)
3. Scaling: See [Deployment Guide](DEPLOYMENT.md#scaling)

## System Components

### Backend
- **API Server**: FastAPI-based REST API (`backend/api/`)
- **Training**: Model training scripts (`backend/training/`)
- **Preprocessing**: Video processing pipeline (`backend/preprocessing/`)
- **Storage**: AWS S3 integration (`backend/storage/`)

### Frontend
- **Web App**: React application (`frontend/`)
- **Extension**: Chrome extension (`extension/`)
- **Avatar**: Animation system (`avatars/`)

### Scripts
- **Download**: KSL video downloader (`scripts/download_ksl.py`)
- **Setup**: AWS configuration (`scripts/setup_aws.py`)

## Workflow

### Training a New Model

1. **Download Videos**
   ```bash
   python scripts/download_ksl.py --urls-file data/ksl_urls.txt --output data/ksl_videos/
   ```

2. **Preprocess Videos**
   ```bash
   python backend/preprocessing/process_videos.py --input data/ksl_videos/ --output data/processed/
   ```

3. **Train Model**
   ```bash
   python backend/training/train_model.py --data data/processed/ --output models/
   ```

4. **Deploy Model**
   - Copy model files to API directory
   - Restart API server
   - Or use `/reload-model` endpoint

### Adding New Signs

1. Collect videos for new signs
2. Download and preprocess
3. Use incremental learning:
   ```bash
   python backend/training/train_model.py \
       --data data/processed/ \
       --output models/ \
       --continue-from models/latest_model.h5
   ```

## Troubleshooting

### Common Issues

**API not starting**
- Check Python version (3.9+)
- Verify model files exist
- Check port availability

**Extension not working**
- Verify API is accessible
- Check CORS settings
- Review browser console

**Low accuracy**
- Add more training data
- Check data quality
- Verify preprocessing

### Getting Help

- Check existing documentation
- Review error logs
- Open an issue on GitHub

## Contributing

See [CONTRIBUTING.md](../CONTRIBUTING.md) for contribution guidelines.

## License

MIT License - see [LICENSE](../LICENSE) for details.







