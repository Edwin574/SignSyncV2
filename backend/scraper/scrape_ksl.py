"""
KSL Dictionary Scraper

Automatically downloads videos from ksldictionary.com and uploads them to Azure Blob Storage.
Run this to collect training data for the KSL model.

Usage:
    python scrape_ksl.py --start 1 --end 100
"""

import os
import sys
import requests
import re
import time
import argparse
from pathlib import Path
from tqdm import tqdm
import tempfile
from dotenv import load_dotenv

# Load environment variables from .env file
env_path = Path(__file__).parent.parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent))

try:
    from storage.azure_client import AzureBlobClient
except ImportError:
    print("Error: Could not import AzureBlobClient. Make sure azure-storage-blob is installed.")
    sys.exit(1)


class KSLScraper:
    """Scraper for KSL Dictionary videos."""
    
    def __init__(self, azure_client: AzureBlobClient):
        self.base_url = "https://www.ksldictionary.com"
        self.azure_client = azure_client
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def scrape_page(self, sign_id: int) -> dict:
        """
        Scrape a single dictionary page.
        
        Returns:
            dict with 'label', 'video_url', 'sign_id', or None if failed
        """
        url = f"{self.base_url}/dictionary/sign/{sign_id}"
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            # Extract label from <h1> tag
            h1_match = re.search(r'<h1[^>]*>(.*?)</h1>', response.text)
            if not h1_match:
                print(f"⚠️  No label found for sign {sign_id}")
                return None
            
            label = h1_match.group(1).strip()
            
            # Extract video URL from mp4 link
            video_match = re.search(r'["\'](/videos/\d+\.mp4)["\']', response.text)
            if not video_match:
                print(f"⚠️  No video found for '{label}' (sign {sign_id})")
                return None
            
            video_path = video_match.group(1)
            video_url = f"{self.base_url}{video_path}"
            
            return {
                'label': label,
                'video_url': video_url,
                'sign_id': sign_id
            }
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Error fetching sign {sign_id}: {e}")
            return None
    
    def download_video(self, video_url: str, temp_path: str) -> bool:
        """Download video to temporary file."""
        try:
            response = self.session.get(video_url, timeout=30, stream=True)
            response.raise_for_status()
            
            with open(temp_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            return True
            
        except Exception as e:
            print(f"❌ Download failed: {e}")
            return False
    
    def process_sign(self, sign_id: int) -> bool:
        """
        Scrape, download, and upload a single sign.
        
        Returns:
            True if successful, False otherwise
        """
        # Scrape metadata
        data = self.scrape_page(sign_id)
        if not data:
            return False
        
        label = data['label']
        video_url = data['video_url']
        
        # Create temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tmp:
            temp_path = tmp.name
        
        try:
            # Download video
            print(f"📥 Downloading '{label}' from {video_url}...")
            if not self.download_video(video_url, temp_path):
                return False
            
            # Upload to Azure
            blob_name = f"ksl_raw/{sign_id:04d}_{label.replace(' ', '_').replace('/', '-')}.mp4"
            print(f"☁️  Uploading to Azure: {blob_name}")
            
            self.azure_client.upload_file(
                temp_path,
                blob_name,
                metadata={
                    'label': label,
                    'sign_id': str(sign_id),
                    'source': 'ksldictionary.com'
                }
            )
            
            print(f"✅ Successfully processed '{label}' (sign {sign_id})\n")
            return True
            
        except Exception as e:
            print(f"❌ Error processing sign {sign_id}: {e}\n")
            return False
            
        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def scrape_range(self, start: int = 1, end: int = 100, delay: float = 0.5):
        """
        Scrape a range of sign IDs.
        
        Args:
            start: Starting sign ID
            end: Ending sign ID (inclusive)
            delay: Delay between requests in seconds (be respectful!)
        """
        print(f"🚀 Starting KSL Scraper: signs {start} to {end}\n")
        
        success_count = 0
        fail_count = 0
        
        for sign_id in tqdm(range(start, end + 1), desc="Scraping"):
            if self.process_sign(sign_id):
                success_count += 1
            else:
                fail_count += 1
            
            # Be respectful - don't hammer the server
            time.sleep(delay)
        
        print(f"\n{'='*60}")
        print(f"✅ Successfully processed: {success_count}")
        print(f"❌ Failed: {fail_count}")
        print(f"{'='*60}")


def main():
    parser = argparse.ArgumentParser(description='Scrape KSL Dictionary videos')
    parser.add_argument('--start', type=int, default=1, help='Starting sign ID')
    parser.add_argument('--end', type=int, default=100, help='Ending sign ID')
    parser.add_argument('--delay', type=float, default=0.5, help='Delay between requests (seconds)')
    
    args = parser.parse_args()
    
    # Initialize Azure client
    connection_string = os.getenv('AZURE_STORAGE_CONNECTION_STRING')
    container_name = os.getenv('AZURE_CONTAINER_NAME', 'signsync-data')
    
    if not connection_string:
        print("❌ Error: AZURE_STORAGE_CONNECTION_STRING not set in environment")
        print("Set it in your .env file or as an environment variable")
        sys.exit(1)
    
    try:
        azure_client = AzureBlobClient(container_name, connection_string)
        print(f"✅ Connected to Azure container: {container_name}\n")
    except Exception as e:
        print(f"❌ Failed to connect to Azure: {e}")
        sys.exit(1)
    
    # Run scraper
    scraper = KSLScraper(azure_client)
    scraper.scrape_range(args.start, args.end, args.delay)


if __name__ == "__main__":
    main()
