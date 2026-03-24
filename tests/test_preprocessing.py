"""
Tests for video preprocessing pipeline
"""

import pytest
import cv2
import numpy as np
from pathlib import Path
import tempfile
import shutil
import sys

sys.path.append(str(Path(__file__).parent.parent))

from backend.preprocessing.process_videos import VideoProcessor


def create_test_video(output_path, duration_seconds=2, fps=30):
    """Create a test video file."""
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(str(output_path), fourcc, fps, (640, 480))
    
    for i in range(fps * duration_seconds):
        # Create a frame with a moving rectangle
        frame = np.ones((480, 640, 3), dtype=np.uint8) * 255
        x = int((i / (fps * duration_seconds)) * 500) + 50
        cv2.rectangle(frame, (x, 200), (x + 100, 300), (0, 0, 0), -1)
        out.write(frame)
    
    out.release()


def test_video_processor_initialization():
    """Test VideoProcessor initialization."""
    with tempfile.TemporaryDirectory() as tmpdir:
        processor = VideoProcessor(output_dir=tmpdir, frames_per_second=2.0)
        assert processor.output_dir.exists()
        assert processor.hands is not None


def test_extract_frames():
    """Test frame extraction from video."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test video
        video_path = Path(tmpdir) / "test_video.mp4"
        create_test_video(video_path)
        
        processor = VideoProcessor(output_dir=tmpdir, frames_per_second=2.0)
        frames_dir = Path(tmpdir) / "frames" / "test"
        frames_dir.mkdir(parents=True)
        
        frame_paths = processor.extract_frames(video_path, frames_dir, "test_video")
        
        assert len(frame_paths) > 0
        for frame_path in frame_paths:
            assert Path(frame_path).exists()
            # Verify it's a valid image
            img = cv2.imread(frame_path)
            assert img is not None


def test_extract_landmarks():
    """Test landmark extraction from frame."""
    with tempfile.TemporaryDirectory() as tmpdir:
        processor = VideoProcessor(output_dir=tmpdir)
        
        # Create a test frame (simple image)
        frame_path = Path(tmpdir) / "test_frame.jpg"
        frame = np.ones((480, 640, 3), dtype=np.uint8) * 255
        cv2.imwrite(str(frame_path), frame)
        
        landmarks = processor.extract_landmarks(frame_path)
        
        # Should return a dict (may or may not have hands)
        assert isinstance(landmarks, dict)
        assert "frame_path" in landmarks
        assert "hands" in landmarks


def test_process_video():
    """Test full video processing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create test video
        video_path = Path(tmpdir) / "test_video.mp4"
        create_test_video(video_path, duration_seconds=1)
        
        output_dir = Path(tmpdir) / "output"
        processor = VideoProcessor(output_dir=str(output_dir), frames_per_second=2.0)
        
        result = processor.process_video(video_path, sign_label="test")
        
        assert result["num_frames"] > 0
        assert len(result["frame_paths"]) > 0
        assert Path(result["landmarks_file"]).exists()







