"""
Model Training Script with Incremental Learning Support

Trains a sign language recognition model on processed video data.
Supports incremental learning by loading existing models and continuing training.

Usage:
    # Initial training
    python backend/training/train_model.py --data data/processed/ --output models/
    
    # Incremental training (continue from existing model)
    python backend/training/train_model.py --data data/processed/ --output models/ --continue-from models/latest_model.h5
"""

import argparse
import numpy as np
import cv2
from pathlib import Path
import json
import sys
from typing import Dict, List, Tuple
import os

import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers, models
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
import pandas as pd

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    from backend.storage.s3_client import S3Client
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False


class SignLanguageModel:
    """Sign language recognition model with incremental learning support."""
    
    def __init__(self, num_classes: int, input_shape: Tuple[int, int, int] = (224, 224, 3)):
        self.num_classes = num_classes
        self.input_shape = input_shape
        self.model = None
    
    def build_model(self) -> models.Model:
        """Build a CNN model for sign language recognition."""
        model = models.Sequential([
            # Input layer
            layers.Input(shape=self.input_shape),
            
            # Data augmentation
            layers.RandomRotation(0.1),
            layers.RandomZoom(0.1),
            layers.RandomFlip("horizontal"),
            
            # Convolutional layers
            layers.Conv2D(32, (3, 3), activation='relu'),
            layers.MaxPooling2D(2, 2),
            
            layers.Conv2D(64, (3, 3), activation='relu'),
            layers.MaxPooling2D(2, 2),
            
            layers.Conv2D(128, (3, 3), activation='relu'),
            layers.MaxPooling2D(2, 2),
            
            layers.Conv2D(128, (3, 3), activation='relu'),
            layers.MaxPooling2D(2, 2),
            
            # Flatten and dense layers
            layers.Flatten(),
            layers.Dropout(0.5),
            layers.Dense(512, activation='relu'),
            layers.Dropout(0.5),
            layers.Dense(self.num_classes, activation='softmax')
        ])
        
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return model
    
    def load_model(self, model_path: str) -> models.Model:
        """Load an existing model for incremental learning."""
        if not Path(model_path).exists():
            raise FileNotFoundError(f"Model file not found: {model_path}")
        
        self.model = keras.models.load_model(model_path)
        
        # Adjust learning rate for fine-tuning
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.0001),  # Lower LR for fine-tuning
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        return self.model
    
    def prepare_for_incremental(self, new_num_classes: int):
        """
        Modify model for incremental learning with new classes.
        
        This removes the last layer and adds a new one with updated class count.
        """
        if self.model is None:
            raise ValueError("Model must be loaded first")
        
        # Remove last layer
        self.model.pop()
        
        # Add new output layer with updated class count
        self.model.add(layers.Dense(new_num_classes, activation='softmax', name='new_output'))
        
        # Recompile
        self.model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=0.0001),
            loss='sparse_categorical_crossentropy',
            metrics=['accuracy']
        )
        
        self.num_classes = new_num_classes


class DataLoader:
    """Loads and prepares training data from processed videos."""
    
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
    
    def load_data(self) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """
        Load images and labels from processed data directory.
        
        Expected structure:
        data_dir/
          frames/
            SignLabel1/
              video1_frame_00001.jpg
              ...
            SignLabel2/
              ...
        
        Returns:
            (images, labels, label_names)
        """
        frames_dir = self.data_dir / "frames"
        
        if not frames_dir.exists():
            raise FileNotFoundError(f"Frames directory not found: {frames_dir}")
        
        images = []
        labels = []
        label_names = []
        
        # Get all sign label directories
        sign_dirs = [d for d in frames_dir.iterdir() if d.is_dir()]
        
        for sign_dir in sign_dirs:
            sign_label = sign_dir.name
            label_names.append(sign_label)
            
            # Load all images in this directory
            image_files = list(sign_dir.glob("*.jpg")) + list(sign_dir.glob("*.png"))
            
            print(f"Loading {len(image_files)} images for label: {sign_label}")
            
            for img_path in image_files:
                try:
                    # Load and preprocess image
                    img = cv2.imread(str(img_path))
                    if img is None:
                        continue
                    
                    # Resize to model input size
                    img = cv2.resize(img, (224, 224))
                    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                    img = img.astype(np.float32) / 255.0
                    
                    images.append(img)
                    labels.append(len(label_names) - 1)  # Use index as label
                    
                except Exception as e:
                    print(f"Error loading {img_path}: {e}")
                    continue
        
        if len(images) == 0:
            raise ValueError("No images found in data directory")
        
        images = np.array(images)
        labels = np.array(labels)
        
        print(f"\nLoaded {len(images)} images across {len(label_names)} classes")
        print(f"Classes: {label_names}")
        
        return images, labels, label_names
    
    def load_from_landmarks(self, data_dir: Path) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """
        Alternative: Load data from landmarks JSON files.
        Converts landmarks to feature vectors.
        """
        landmarks_dir = data_dir / "landmarks"
        
        if not landmarks_dir.exists():
            raise FileNotFoundError(f"Landmarks directory not found: {landmarks_dir}")
        
        features = []
        labels = []
        label_names = []
        
        # Get all sign label directories
        sign_dirs = [d for d in landmarks_dir.iterdir() if d.is_dir()]
        
        for sign_dir in sign_dirs:
            sign_label = sign_dir.name
            label_names.append(sign_label)
            
            # Load all landmark JSON files
            json_files = list(sign_dir.glob("*_landmarks.json"))
            
            for json_file in json_files:
                try:
                    with open(json_file, 'r') as f:
                        landmarks_data = json.load(f)
                    
                    # Extract features from landmarks
                    for frame_data in landmarks_data:
                        if frame_data.get('hands'):
                            # Flatten landmarks into feature vector
                            feature_vector = []
                            for hand in frame_data['hands']:
                                for landmark in hand['landmarks']:
                                    feature_vector.extend([landmark['x'], landmark['y'], landmark['z']])
                            
                            if feature_vector:
                                # Pad or truncate to fixed size
                                max_features = 126  # 21 landmarks * 2 hands * 3 coords
                                if len(feature_vector) < max_features:
                                    feature_vector.extend([0] * (max_features - len(feature_vector)))
                                else:
                                    feature_vector = feature_vector[:max_features]
                                
                                features.append(feature_vector)
                                labels.append(len(label_names) - 1)
                
                except Exception as e:
                    print(f"Error loading {json_file}: {e}")
                    continue
        
        if len(features) == 0:
            raise ValueError("No landmark features found")
        
        features = np.array(features)
        labels = np.array(labels)
        
        print(f"\nLoaded {len(features)} feature vectors from landmarks across {len(label_names)} classes")
        
        return features, labels, label_names


def train_model(
    data_dir: str,
    output_dir: str,
    continue_from: str = None,
    epochs: int = 50,
    batch_size: int = 32,
    validation_split: float = 0.2,
    use_landmarks: bool = False,
    upload_to_s3: bool = False,
    s3_bucket: str = None
):
    """Main training function."""
    data_dir = Path(data_dir)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load data
    print("Loading training data...")
    loader = DataLoader(data_dir)
    
    if use_landmarks:
        X, y, label_names = loader.load_from_landmarks(data_dir)
        input_shape = (126,)  # Feature vector size
    else:
        X, y, label_names = loader.load_data()
        input_shape = (224, 224, 3)
    
    # Split data
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=validation_split, random_state=42, stratify=y
    )
    
    print(f"\nTraining set: {len(X_train)} samples")
    print(f"Validation set: {len(X_val)} samples")
    
    # Initialize or load model
    model_wrapper = SignLanguageModel(num_classes=len(label_names), input_shape=input_shape)
    
    if continue_from:
        print(f"\nLoading existing model from: {continue_from}")
        model_wrapper.load_model(continue_from)
        
        # Check if we need to adjust for new classes
        old_num_classes = model_wrapper.model.output_shape[-1]
        if old_num_classes != len(label_names):
            print(f"Adjusting model: {old_num_classes} -> {len(label_names)} classes")
            model_wrapper.prepare_for_incremental(len(label_names))
    else:
        print("\nBuilding new model...")
        model_wrapper.model = model_wrapper.build_model()
    
    model = model_wrapper.model
    
    # Print model summary
    model.summary()
    
    # Callbacks
    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor='val_accuracy',
            patience=10,
            restore_best_weights=True
        ),
        keras.callbacks.ModelCheckpoint(
            filepath=str(output_dir / "checkpoint_{epoch:02d}.h5"),
            monitor='val_accuracy',
            save_best_only=True
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=5,
            min_lr=1e-7
        )
    ]
    
    # Train model
    print("\nStarting training...")
    history = model.fit(
        X_train, y_train,
        batch_size=batch_size,
        epochs=epochs,
        validation_data=(X_val, y_val),
        callbacks=callbacks,
        verbose=1
    )
    
    # Save final model
    final_model_path = output_dir / "latest_model.h5"
    model.save(str(final_model_path))
    print(f"\nModel saved to: {final_model_path}")
    
    # Save labels
    labels_path = output_dir / "labels.txt"
    with open(labels_path, 'w') as f:
        for label in label_names:
            f.write(f"{label}\n")
    print(f"Labels saved to: {labels_path}")
    
    # Save training history
    history_path = output_dir / "training_history.json"
    history_dict = {
        "epochs": len(history.history['loss']),
        "final_train_accuracy": float(history.history['accuracy'][-1]),
        "final_val_accuracy": float(history.history['val_accuracy'][-1]),
        "final_train_loss": float(history.history['loss'][-1]),
        "final_val_loss": float(history.history['val_loss'][-1]),
        "label_names": label_names,
        "num_classes": len(label_names),
        "num_train_samples": len(X_train),
        "num_val_samples": len(X_val)
    }
    with open(history_path, 'w') as f:
        json.dump(history_dict, f, indent=2)
    print(f"Training history saved to: {history_path}")
    
    # Upload to S3 if requested
    if upload_to_s3 and S3_AVAILABLE:
        s3_client = S3Client(bucket_name=s3_bucket or os.getenv('S3_BUCKET_MODELS', 'signsync-models'))
        
        s3_client.upload_file(str(final_model_path), "models/latest_model.h5")
        s3_client.upload_file(str(labels_path), "models/labels.txt")
        s3_client.upload_file(str(history_path), "models/training_history.json")
        print("\nModel uploaded to S3")
    
    return model, history, label_names


def main():
    parser = argparse.ArgumentParser(description="Train sign language recognition model")
    parser.add_argument(
        "--data",
        type=str,
        required=True,
        help="Directory containing processed data (frames or landmarks)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="models",
        help="Output directory for trained model"
    )
    parser.add_argument(
        "--continue-from",
        type=str,
        default=None,
        help="Path to existing model for incremental learning"
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=50,
        help="Number of training epochs"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="Batch size for training"
    )
    parser.add_argument(
        "--validation-split",
        type=float,
        default=0.2,
        help="Validation split ratio"
    )
    parser.add_argument(
        "--use-landmarks",
        action="store_true",
        help="Use landmark features instead of images"
    )
    parser.add_argument(
        "--upload-s3",
        action="store_true",
        help="Upload trained model to S3"
    )
    parser.add_argument(
        "--s3-bucket",
        type=str,
        default=None,
        help="S3 bucket for models (default: from env)"
    )
    
    args = parser.parse_args()
    
    train_model(
        data_dir=args.data,
        output_dir=args.output,
        continue_from=args.continue_from,
        epochs=args.epochs,
        batch_size=args.batch_size,
        validation_split=args.validation_split,
        use_landmarks=args.use_landmarks,
        upload_to_s3=args.upload_s3,
        s3_bucket=args.s3_bucket
    )


if __name__ == "__main__":
    main()







