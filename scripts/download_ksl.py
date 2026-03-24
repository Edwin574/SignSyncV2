"""
KSL Dictionary Video Downloader

Downloads sign language videos from a list of URLs and stores them locally
or uploads directly to AWS S3.

Usage:
    python scripts/download_ksl.py --urls-file data/ksl_urls.txt --output data/ksl_videos/
    python scripts/download_ksl.py --urls-file data/ksl_urls.txt --upload-s3 --bucket signsync-videos
"""

import argparse
import os
import sys
import requests
from pathlib import Path
from typing import List, Dict
from tqdm import tqdm
import json
from datetime import datetime

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

try:
    from backend.storage.s3_client import S3Client
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False
    print("Warning: S3 client not available. Install boto3 for S3 uploads.")


class KSLVideoDownloader:
    """Downloads KSL dictionary videos from URLs."""
    
    def __init__(self, output_dir: str, upload_to_s3: bool = False, s3_bucket: str = None):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.upload_to_s3 = upload_to_s3
        self.s3_client = None
        
        if upload_to_s3:
            if not S3_AVAILABLE:
                raise ImportError("boto3 required for S3 uploads. Install with: pip install boto3")
            if not s3_bucket:
                raise ValueError("S3 bucket name required when --upload-s3 is specified")
            self.s3_client = S3Client(bucket_name=s3_bucket)
    
    def download_video(self, url: str, video_name: str, sign_label: str = None) -> Dict:
        """
        Download a single video from URL.
        
        Args:
            url: Video URL
            video_name: Name for the saved file
            sign_label: Optional label for the sign (e.g., "Hello", "Thanks")
        
        Returns:
            Dict with download status and metadata
        """
        try:
            # Create subdirectory for sign label if provided
            if sign_label:
                sign_dir = self.output_dir / sign_label.replace(" ", "_")
                sign_dir.mkdir(exist_ok=True)
                local_path = sign_dir / f"{video_name}.mp4"
            else:
                local_path = self.output_dir / f"{video_name}.mp4"
            
            # Download with streaming for large files
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            total_size = int(response.headers.get('content-length', 0))
            
            # Download and save
            with open(local_path, 'wb') as f:
                if total_size == 0:
                    f.write(response.content)
                else:
                    downloaded = 0
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
            
            # Upload to S3 if requested
            s3_path = None
            if self.upload_to_s3:
                s3_key = f"ksl_videos/{sign_label.replace(' ', '_') if sign_label else 'unlabeled'}/{video_name}.mp4"
                s3_path = self.s3_client.upload_file(str(local_path), s3_key)
            
            return {
                "status": "success",
                "url": url,
                "local_path": str(local_path),
                "s3_path": s3_path,
                "size_bytes": local_path.stat().st_size,
                "sign_label": sign_label
            }
            
        except requests.exceptions.RequestException as e:
            return {
                "status": "error",
                "url": url,
                "error": str(e),
                "sign_label": sign_label
            }
        except Exception as e:
            return {
                "status": "error",
                "url": url,
                "error": str(e),
                "sign_label": sign_label
            }
    
    def download_from_list(self, urls: List[Dict]) -> Dict:
        """
        Download multiple videos from a list of URL dictionaries.
        
        Args:
            urls: List of dicts with 'url', 'name', and optionally 'label' keys
        
        Returns:
            Summary of downloads
        """
        results = {
            "total": len(urls),
            "successful": 0,
            "failed": 0,
            "downloads": []
        }
        
        print(f"Downloading {len(urls)} videos...")
        
        for item in tqdm(urls, desc="Downloading videos"):
            url = item.get('url')
            name = item.get('name', f"video_{datetime.now().timestamp()}")
            label = item.get('label')
            
            if not url:
                print(f"Warning: Skipping item with no URL: {item}")
                results["failed"] += 1
                continue
            
            result = self.download_video(url, name, label)
            results["downloads"].append(result)
            
            if result["status"] == "success":
                results["successful"] += 1
            else:
                results["failed"] += 1
                print(f"Failed to download {url}: {result.get('error', 'Unknown error')}")
        
        return results
    
    def download_from_file(self, urls_file: str) -> Dict:
        """
        Download videos from a JSON or text file.
        
        Expected JSON format:
        [
            {"url": "https://...", "name": "hello_1", "label": "Hello"},
            ...
        ]
        
        Or text format (one URL per line):
        https://example.com/video1.mp4
        https://example.com/video2.mp4
        """
        urls_file = Path(urls_file)
        
        if not urls_file.exists():
            raise FileNotFoundError(f"URLs file not found: {urls_file}")
        
        # Try JSON first
        if urls_file.suffix == '.json':
            with open(urls_file, 'r') as f:
                urls = json.load(f)
        else:
            # Assume text file with one URL per line
            urls = []
            with open(urls_file, 'r') as f:
                for i, line in enumerate(f):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        urls.append({
                            "url": line,
                            "name": f"video_{i+1}",
                            "label": None
                        })
        
        return self.download_from_list(urls)


def main():
    parser = argparse.ArgumentParser(description="Download KSL dictionary videos")
    parser.add_argument(
        "--urls-file",
        type=str,
        required=True,
        help="Path to file containing video URLs (JSON or text)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="data/ksl_videos",
        help="Output directory for downloaded videos"
    )
    parser.add_argument(
        "--upload-s3",
        action="store_true",
        help="Upload videos to AWS S3 after downloading"
    )
    parser.add_argument(
        "--bucket",
        type=str,
        default=None,
        help="S3 bucket name (required if --upload-s3 is set)"
    )
    parser.add_argument(
        "--save-metadata",
        type=str,
        default=None,
        help="Path to save download metadata JSON file"
    )
    
    args = parser.parse_args()
    
    # Validate S3 arguments
    if args.upload_s3 and not args.bucket:
        parser.error("--bucket is required when --upload-s3 is specified")
    
    # Create downloader
    downloader = KSLVideoDownloader(
        output_dir=args.output,
        upload_to_s3=args.upload_s3,
        s3_bucket=args.bucket
    )
    
    # Download videos
    print(f"Loading URLs from: {args.urls_file}")
    results = downloader.download_from_file(args.urls_file)
    
    # Print summary
    print("\n" + "="*50)
    print("Download Summary")
    print("="*50)
    print(f"Total videos: {results['total']}")
    print(f"Successful: {results['successful']}")
    print(f"Failed: {results['failed']}")
    print(f"Success rate: {results['successful']/results['total']*100:.1f}%")
    
    # Save metadata if requested
    if args.save_metadata:
        metadata_path = Path(args.save_metadata)
        metadata_path.parent.mkdir(parents=True, exist_ok=True)
        with open(metadata_path, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"\nMetadata saved to: {metadata_path}")
    
    # Exit with error code if any downloads failed
    if results['failed'] > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()







