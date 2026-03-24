"""
Quick Setup Script for SignSync Local Development

This script sets up SignSync for local testing without AWS.
"""

import os
import shutil
from pathlib import Path
import sys

def setup_local():
    """Setup SignSync for local development."""
    
    print("="*60)
    print("SignSync Local Setup")
    print("="*60)
    
    # Check if we're in a venv
    in_venv = hasattr(sys, 'real_prefix') or (
        hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix
    )
    
    if not in_venv:
        print("\n⚠️  WARNING: You're not in a virtual environment!")
        print("   Please create and activate a venv first:")
        print("   Windows: python -m venv venv && venv\\Scripts\\activate")
        print("   Mac/Linux: python3 -m venv venv && source venv/bin/activate")
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            print("Exiting. Please activate venv first.")
            return
    
    # Create models directory
    models_dir = Path("models")
    models_dir.mkdir(exist_ok=True)
    print(f"\n✓ Created {models_dir} directory")
    
    # Check for existing model
    existing_model = Path("backend/Hand sign detection/Model/keras_model.h5")
    existing_labels = Path("backend/Hand sign detection/Model/labels.txt")
    
    if existing_model.exists() and existing_labels.exists():
        print("\n📦 Found existing model, copying to models/...")
        
        # Copy model
        target_model = models_dir / "latest_model.h5"
        shutil.copy(existing_model, target_model)
        print(f"  ✓ Copied model to {target_model}")
        
        # Copy labels
        target_labels = models_dir / "labels.txt"
        shutil.copy(existing_labels, target_labels)
        print(f"  ✓ Copied labels to {target_labels}")
        
        print("\n✅ Model is ready! You can now start the API:")
        print("   cd backend/api")
        print("   uvicorn main:app --reload --port 8000")
    else:
        print("\n⚠️  No existing model found.")
        print("   You'll need to train a model first:")
        print("   1. Get KSL videos")
        print("   2. Download: python scripts/download_ksl.py ...")
        print("   3. Preprocess: python backend/preprocessing/process_videos.py ...")
        print("   4. Train: python backend/training/train_model.py ...")
    
    # Create data directories
    data_dirs = ["data/ksl_videos", "data/processed/frames", "data/processed/landmarks"]
    for dir_path in data_dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    print(f"\n✓ Created data directories")
    
    # Create .env file if it doesn't exist
    env_file = Path(".env")
    if not env_file.exists():
        print("\n📝 Creating .env file...")
        with open(env_file, 'w') as f:
            f.write("# SignSync Configuration\n")
            f.write("# AWS Configuration (optional - leave blank for local only)\n")
            f.write("AWS_ACCESS_KEY_ID=\n")
            f.write("AWS_SECRET_ACCESS_KEY=\n")
            f.write("AWS_REGION=us-east-1\n")
            f.write("\n# API Configuration\n")
            f.write("API_HOST=0.0.0.0\n")
            f.write("API_PORT=8000\n")
            f.write("MODEL_PATH=models/latest_model.h5\n")
            f.write("LABELS_PATH=models/labels.txt\n")
            f.write("\n# Frontend Configuration\n")
            f.write("REACT_APP_API_URL=http://localhost:8000\n")
        print(f"  ✓ Created {env_file}")
        print("  ℹ️  Edit .env to configure AWS (optional)")
    else:
        print(f"\n✓ .env file already exists")
    
    print("\n" + "="*60)
    print("Setup Complete!")
    print("="*60)
    print("\nNext steps:")
    print("1. Test API: cd backend/api && uvicorn main:app --reload")
    print("2. Test frontend: cd frontend && npm install && npm start")
    print("3. Get KSL videos and train model (see SETUP_GUIDE.md)")
    print("\nAWS is OPTIONAL - everything works locally without it!")
    print("="*60)


if __name__ == "__main__":
    try:
        setup_local()
    except KeyboardInterrupt:
        print("\n\nSetup cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error during setup: {e}")
        sys.exit(1)







