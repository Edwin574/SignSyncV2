"""
AWS S3 Client for SignSync

Handles uploading and downloading of videos, frames, landmarks, and models
to/from AWS S3 buckets.

Usage:
    from backend.storage.s3_client import S3Client
    
    client = S3Client(bucket_name="signsync-videos")
    client.upload_file("local/video.mp4", "videos/video.mp4")
    client.download_file("videos/video.mp4", "local/video.mp4")
"""

import os
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from pathlib import Path
from typing import Optional, List
import json
from datetime import datetime


class S3Client:
    """Client for interacting with AWS S3 buckets."""
    
    def __init__(
        self,
        bucket_name: str,
        region_name: str = None,
        access_key_id: str = None,
        secret_access_key: str = None
    ):
        """
        Initialize S3 client.
        
        Args:
            bucket_name: Name of the S3 bucket
            region_name: AWS region (defaults to env var or us-east-1)
            access_key_id: AWS access key (defaults to env var)
            secret_access_key: AWS secret key (defaults to env var)
        """
        self.bucket_name = bucket_name
        
        # Get credentials from args, env vars, or AWS credentials file
        self.region_name = region_name or os.getenv('AWS_REGION', 'us-east-1')
        self.access_key_id = access_key_id or os.getenv('AWS_ACCESS_KEY_ID')
        self.secret_access_key = secret_access_key or os.getenv('AWS_SECRET_ACCESS_KEY')
        
        # Initialize S3 client
        try:
            if self.access_key_id and self.secret_access_key:
                self.s3_client = boto3.client(
                    's3',
                    region_name=self.region_name,
                    aws_access_key_id=self.access_key_id,
                    aws_secret_access_key=self.secret_access_key
                )
            else:
                # Use default credentials (from ~/.aws/credentials or IAM role)
                self.s3_client = boto3.client('s3', region_name=self.region_name)
            
            # Verify bucket exists and is accessible
            self.s3_client.head_bucket(Bucket=bucket_name)
            print(f"Connected to S3 bucket: {bucket_name}")
            
        except NoCredentialsError:
            raise ValueError(
                "AWS credentials not found. Set AWS_ACCESS_KEY_ID and "
                "AWS_SECRET_ACCESS_KEY environment variables or configure AWS CLI."
            )
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                raise ValueError(f"S3 bucket '{bucket_name}' not found. Create it first.")
            elif error_code == '403':
                raise ValueError(f"Access denied to S3 bucket '{bucket_name}'. Check permissions.")
            else:
                raise
    
    def upload_file(
        self,
        local_path: str,
        s3_key: str,
        metadata: dict = None,
        content_type: str = None
    ) -> str:
        """
        Upload a file to S3.
        
        Args:
            local_path: Path to local file
            s3_key: S3 object key (path within bucket)
            metadata: Optional metadata dict to attach
            content_type: Optional content type (auto-detected if not provided)
        
        Returns:
            S3 URI (s3://bucket/key)
        """
        local_path = Path(local_path)
        
        if not local_path.exists():
            raise FileNotFoundError(f"Local file not found: {local_path}")
        
        # Auto-detect content type
        if not content_type:
            ext = local_path.suffix.lower()
            content_types = {
                '.mp4': 'video/mp4',
                '.avi': 'video/x-msvideo',
                '.mov': 'video/quicktime',
                '.jpg': 'image/jpeg',
                '.jpeg': 'image/jpeg',
                '.png': 'image/png',
                '.json': 'application/json',
                '.h5': 'application/octet-stream',
                '.pkl': 'application/octet-stream',
                '.npy': 'application/octet-stream'
            }
            content_type = content_types.get(ext, 'application/octet-stream')
        
        # Prepare extra args
        extra_args = {'ContentType': content_type}
        if metadata:
            # S3 metadata keys must start with 'x-amz-meta-'
            extra_args['Metadata'] = {
                f"x-amz-meta-{k}": str(v) for k, v in metadata.items()
            }
        
        try:
            self.s3_client.upload_file(
                str(local_path),
                self.bucket_name,
                s3_key,
                ExtraArgs=extra_args
            )
            
            s3_uri = f"s3://{self.bucket_name}/{s3_key}"
            print(f"Uploaded: {local_path} -> {s3_uri}")
            return s3_uri
            
        except ClientError as e:
            raise RuntimeError(f"Failed to upload file to S3: {e}")
    
    def download_file(self, s3_key: str, local_path: str) -> str:
        """
        Download a file from S3.
        
        Args:
            s3_key: S3 object key
            local_path: Local path to save file
        
        Returns:
            Path to downloaded file
        """
        local_path = Path(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            self.s3_client.download_file(
                self.bucket_name,
                s3_key,
                str(local_path)
            )
            
            print(f"Downloaded: s3://{self.bucket_name}/{s3_key} -> {local_path}")
            return str(local_path)
            
        except ClientError as e:
            if e.response['Error']['Code'] == '404':
                raise FileNotFoundError(f"File not found in S3: {s3_key}")
            raise RuntimeError(f"Failed to download file from S3: {e}")
    
    def list_files(self, prefix: str = "", max_keys: int = 1000) -> List[dict]:
        """
        List files in S3 bucket with given prefix.
        
        Args:
            prefix: Key prefix to filter
            max_keys: Maximum number of keys to return
        
        Returns:
            List of file info dicts with 'key', 'size', 'last_modified'
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=prefix,
                MaxKeys=max_keys
            )
            
            files = []
            if 'Contents' in response:
                for obj in response['Contents']:
                    files.append({
                        'key': obj['Key'],
                        'size': obj['Size'],
                        'last_modified': obj['LastModified'],
                        'uri': f"s3://{self.bucket_name}/{obj['Key']}"
                    })
            
            return files
            
        except ClientError as e:
            raise RuntimeError(f"Failed to list files in S3: {e}")
    
    def delete_file(self, s3_key: str) -> bool:
        """
        Delete a file from S3.
        
        Args:
            s3_key: S3 object key
        
        Returns:
            True if deleted successfully
        """
        try:
            self.s3_client.delete_object(Bucket=self.bucket_name, Key=s3_key)
            print(f"Deleted: s3://{self.bucket_name}/{s3_key}")
            return True
        except ClientError as e:
            raise RuntimeError(f"Failed to delete file from S3: {e}")
    
    def upload_json(self, data: dict, s3_key: str) -> str:
        """Upload a JSON object to S3."""
        import tempfile
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(data, f, indent=2)
            temp_path = f.name
        
        try:
            return self.upload_file(temp_path, s3_key, content_type='application/json')
        finally:
            os.unlink(temp_path)
    
    def download_json(self, s3_key: str) -> dict:
        """Download and parse a JSON file from S3."""
        import tempfile
        
        with tempfile.NamedTemporaryFile(mode='r', suffix='.json', delete=False) as f:
            temp_path = f.name
        
        try:
            self.download_file(s3_key, temp_path)
            with open(temp_path, 'r') as f:
                return json.load(f)
        finally:
            os.unlink(temp_path)
    
    def get_presigned_url(self, s3_key: str, expiration: int = 3600) -> str:
        """
        Generate a presigned URL for temporary access.
        
        Args:
            s3_key: S3 object key
            expiration: URL expiration time in seconds (default 1 hour)
        
        Returns:
            Presigned URL
        """
        try:
            url = self.s3_client.generate_presigned_url(
                'get_object',
                Params={'Bucket': self.bucket_name, 'Key': s3_key},
                ExpiresIn=expiration
            )
            return url
        except ClientError as e:
            raise RuntimeError(f"Failed to generate presigned URL: {e}")







