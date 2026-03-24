"""
Video Preprocessing Pipeline

Extracts frames and hand landmarks from sign language videos for training.

Usage:
    python backend/preprocessing/process_videos.py --input data/ksl_videos/ --output data/processed/
    python backend/preprocessing/process_videos.py --input data/ksl_videos/ --output data/processed/ --upload-s3
"""

import argparse
import cv2
import mediapipe as mp
import numpy as np
from pathlib import Path
import json
import sys
from tqdm import tqdm
from typing import Dict, List, Tuple
import os

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

try:
    from backend.storage.s3_client import S3Client
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False


class VideoProcessor:
    """Processes videos to extract frames and hand landmarks."""
    
    def __init__(
        self,
        output_dir: str,
        frames_per_second: float = 2.0,
        upload_to_s3: bool = False,
        s3_bucket_frames: str = None,
        s3_bucket_landmarks: str = None
    ):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.frames_per_second = frames_per_second
        self.upload_to_s3 = upload_to_s3
        
        # Initialize MediaPipe hands
        self.mp_hands = mp.solutions.hands
        self.mp_drawing = mp.solutions.drawing_utils
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=2,
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        # S3 clients
        self.s3_frames = None
        self.s3_landmarks = None
        if upload_to_s3:
            if not S3_AVAILABLE:
                raise ImportError("boto3 required for S3 uploads")
            if s3_bucket_frames:
                self.s3_frames = S3Client(bucket_name=s3_bucket_frames)
            if s3_bucket_landmarks:
                self.s3_landmarks = S3Client(bucket_name=s3_bucket_landmarks)
    
    def extract_frames(self, video_path: Path, output_dir: Path, video_name: str) -> List[str]:
        """
        Extract frames from video at specified FPS.
        
        Returns:
            List of frame file paths
        """
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError(f"Could not open video: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_interval = int(fps / self.frames_per_second) if fps > 0 else 1
        
        frame_paths = []
        frame_count = 0
        extracted_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Extract frame at specified interval
            if frame_count % frame_interval == 0:
                frame_filename = f"{video_name}_frame_{extracted_count:05d}.jpg"
                frame_path = output_dir / frame_filename
                
                cv2.imwrite(str(frame_path), frame)
                frame_paths.append(str(frame_path))
                extracted_count += 1
            
            frame_count += 1
        
        cap.release()
        return frame_paths
    
    def extract_landmarks(self, frame_path: Path) -> Dict:
        """
        Extract hand landmarks from a frame using MediaPipe.
        
        Returns:
            Dict with landmark data
        """
        frame = cv2.imread(str(frame_path))
        if frame is None:
            return None
        
        # Convert BGR to RGB
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Process frame
        results = self.hands.process(rgb_frame)
        
        landmarks_data = {
            "frame_path": str(frame_path),
            "hands": []
        }
        
        if results.multi_hand_landmarks:
            for hand_landmarks, handedness in zip(
                results.multi_hand_landmarks,
                results.multi_handedness
            ):
                # Extract landmark coordinates
                landmarks = []
                for landmark in hand_landmarks.landmark:
                    landmarks.append({
                        "x": landmark.x,
                        "y": landmark.y,
                        "z": landmark.z
                    })
                
                landmarks_data["hands"].append({
                    "label": handedness.classification[0].label,  # Left or Right
                    "score": handedness.classification[0].score,
                    "landmarks": landmarks
                })
        
        return landmarks_data
    
    def process_video(
        self,
        video_path: Path,
        sign_label: str = None
    ) -> Dict:
        """
        Process a single video: extract frames and landmarks.
        
        Returns:
            Processing metadata
        """
        video_name = video_path.stem
        
        # Create output directories
        if sign_label:
            frames_dir = self.output_dir / "frames" / sign_label.replace(" ", "_")
            landmarks_dir = self.output_dir / "landmarks" / sign_label.replace(" ", "_")
        else:
            frames_dir = self.output_dir / "frames" / "unlabeled"
            landmarks_dir = self.output_dir / "landmarks" / "unlabeled"
        
        frames_dir.mkdir(parents=True, exist_ok=True)
        landmarks_dir.mkdir(parents=True, exist_ok=True)
        
        # Extract frames
        print(f"  Extracting frames from {video_path.name}...")
        frame_paths = self.extract_frames(video_path, frames_dir, video_name)
        
        # Extract landmarks from each frame
        print(f"  Extracting landmarks from {len(frame_paths)} frames...")
        all_landmarks = []
        
        for frame_path in tqdm(frame_paths, desc="    Processing frames", leave=False):
            landmarks = self.extract_landmarks(Path(frame_path))
            if landmarks:
                all_landmarks.append(landmarks)
        
        # Save landmarks JSON
        landmarks_file = landmarks_dir / f"{video_name}_landmarks.json"
        with open(landmarks_file, 'w') as f:
            json.dump(all_landmarks, f, indent=2)
        
        # Upload to S3 if requested
        s3_frame_paths = []
        s3_landmarks_path = None
        
        if self.upload_to_s3:
            # Upload frames
            if self.s3_frames:
                for frame_path in frame_paths:
                    s3_key = f"frames/{sign_label.replace(' ', '_') if sign_label else 'unlabeled'}/{Path(frame_path).name}"
                    s3_uri = self.s3_frames.upload_file(frame_path, s3_key)
                    s3_frame_paths.append(s3_uri)
            
            # Upload landmarks
            if self.s3_landmarks:
                s3_key = f"landmarks/{sign_label.replace(' ', '_') if sign_label else 'unlabeled'}/{landmarks_file.name}"
                s3_landmarks_path = self.s3_landmarks.upload_file(str(landmarks_file), s3_key)
        
        return {
            "video_path": str(video_path),
            "video_name": video_name,
            "sign_label": sign_label,
            "num_frames": len(frame_paths),
            "num_landmarks": len(all_landmarks),
            "frame_paths": frame_paths,
            "landmarks_file": str(landmarks_file),
            "s3_frame_paths": s3_frame_paths,
            "s3_landmarks_path": s3_landmarks_path
        }
    
    def process_directory(self, input_dir: Path) -> Dict:
        """
        Process all videos in a directory.
        
        Expected structure:
        input_dir/
          SignLabel1/
            video1.mp4
            video2.mp4
          SignLabel2/
            video1.mp4
        """
        input_dir = Path(input_dir)
        
        if not input_dir.exists():
            raise FileNotFoundError(f"Input directory not found: {input_dir}")
        
        results = {
            "total_videos": 0,
            "processed": 0,
            "failed": 0,
            "videos": []
        }
        
        # Find all video files
        video_extensions = {'.mp4', '.avi', '.mov', '.mkv', '.webm'}
        video_files = []
        
        for ext in video_extensions:
            video_files.extend(input_dir.rglob(f"*{ext}"))
        
        results["total_videos"] = len(video_files)
        
        print(f"Found {len(video_files)} videos to process")
        
        for video_path in tqdm(video_files, desc="Processing videos"):
            try:
                # Extract sign label from directory structure
                sign_label = None
                if video_path.parent != input_dir:
                    # Assume parent directory is the sign label
                    sign_label = video_path.parent.name
                
                result = self.process_video(video_path, sign_label)
                results["videos"].append(result)
                results["processed"] += 1
                
            except Exception as e:
                print(f"\nError processing {video_path}: {e}")
                results["failed"] += 1
                results["videos"].append({
                    "video_path": str(video_path),
                    "status": "error",
                    "error": str(e)
                })
        
        return results


def main():
    parser = argparse.ArgumentParser(description="Process sign language videos")
    parser.add_argument(
        "--input",
        type=str,
        required=True,
        help="Input directory containing videos"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/processed",
        help="Output directory for processed data"
    )
    parser.add_argument(
        "--fps",
        type=float,
        default=2.0,
        help="Frames per second to extract (default: 2.0)"
    )
    parser.add_argument(
        "--upload-s3",
        action="store_true",
        help="Upload processed data to S3"
    )
    parser.add_argument(
        "--s3-bucket-frames",
        type=str,
        default=None,
        help="S3 bucket for frames (default: from env or signsync-frames)"
    )
    parser.add_argument(
        "--s3-bucket-landmarks",
        type=str,
        default=None,
        help="S3 bucket for landmarks (default: from env or signsync-landmarks)"
    )
    parser.add_argument(
        "--save-metadata",
        type=str,
        default=None,
        help="Path to save processing metadata JSON"
    )
    
    args = parser.parse_args()
    
    # Get S3 bucket names from env if not provided
    if args.upload_s3:
        s3_bucket_frames = args.s3_bucket_frames or os.getenv('S3_BUCKET_FRAMES', 'signsync-frames')
        s3_bucket_landmarks = args.s3_bucket_landmarks or os.getenv('S3_BUCKET_LANDMARKS', 'signsync-landmarks')
    else:
        s3_bucket_frames = None
        s3_bucket_landmarks = None
    
    # Create processor
    processor = VideoProcessor(
        output_dir=args.output,
        frames_per_second=args.fps,
        upload_to_s3=args.upload_s3,
        s3_bucket_frames=s3_bucket_frames,
        s3_bucket_landmarks=s3_bucket_landmarks
    )
    
    # Process videos
    print(f"Processing videos from: {args.input}")
    results = processor.process_directory(Path(args.input))
    
    # Print summary
    print("\n" + "="*50)
    print("Processing Summary")
    print("="*50)
    print(f"Total videos: {results['total_videos']}")
    print(f"Processed: {results['processed']}")
    print(f"Failed: {results['failed']}")
    
    if results['processed'] > 0:
        total_frames = sum(v.get('num_frames', 0) for v in results['videos'] if 'num_frames' in v)
        total_landmarks = sum(v.get('num_landmarks', 0) for v in results['videos'] if 'num_landmarks' in v)
        print(f"Total frames extracted: {total_frames}")
        print(f"Total frames with landmarks: {total_landmarks}")
    
    # Save metadata
    if args.save_metadata:
        metadata_path = Path(args.save_metadata)
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        with open(metadata_path, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\nMetadata saved to: {metadata_path}")
    
    if results['failed'] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()







