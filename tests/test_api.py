"""
Tests for SignSync API
"""

import pytest
import numpy as np
import cv2
import base64
from fastapi.testclient import TestClient
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from backend.api.main import app

client = TestClient(app)


def create_test_image_base64():
    """Create a test image and return as base64."""
    # Create a simple test image
    img = np.ones((480, 640, 3), dtype=np.uint8) * 255
    # Draw a simple shape to make it a valid image
    cv2.rectangle(img, (100, 100), (200, 200), (0, 0, 0), -1)
    
    # Encode to base64
    _, buffer = cv2.imencode('.jpg', img)
    img_base64 = base64.b64encode(buffer).decode('utf-8')
    return img_base64


def test_root_endpoint():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert data["message"] == "SignSync API"


def test_health_endpoint():
    """Test health check endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "model_loaded" in data


def test_predict_endpoint_no_image():
    """Test predict endpoint with invalid data."""
    response = client.post("/predict", json={})
    assert response.status_code == 422  # Validation error


def test_predict_endpoint_invalid_image():
    """Test predict endpoint with invalid image."""
    response = client.post("/predict", json={
        "image_base64": "invalid_base64",
        "hand_mode": "single"
    })
    # Should return 400 or 500 depending on error handling
    assert response.status_code in [400, 500]


def test_predict_endpoint_valid_image():
    """Test predict endpoint with valid image."""
    img_base64 = create_test_image_base64()
    response = client.post("/predict", json={
        "image_base64": img_base64,
        "hand_mode": "single"
    })
    # May return 400 if no hands detected, or 200 if model is loaded
    assert response.status_code in [200, 400, 503]


def test_predict_file_endpoint():
    """Test file upload endpoint."""
    img_base64 = create_test_image_base64()
    img_bytes = base64.b64decode(img_base64)
    
    response = client.post(
        "/predict/file",
        files={"file": ("test.jpg", img_bytes, "image/jpeg")},
        params={"hand_mode": "single"}
    )
    # May return 400 if no hands detected, or 200 if model is loaded
    assert response.status_code in [200, 400, 503]


def test_reload_model_endpoint():
    """Test model reload endpoint."""
    response = client.post("/reload-model")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data







