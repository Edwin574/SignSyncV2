"""
Azure Blob Storage Client for SignSync

Handles uploading and downloading of videos, frames, landmarks, and models
to/from Azure Blob Storage.

Usage:
    from backend.storage.azure_client import AzureBlobClient
    
    client = AzureBlobClient(container_name="signsync-videos")
    client.upload_file("local/video.mp4", "videos/video.mp4")
    client.download_file("videos/video.mp4", "local/video.mp4")
"""

import os
from azure.storage.blob import BlobServiceClient, ContentSettings
from azure.core.exceptions import ResourceNotFoundError, ResourceExistsError
from pathlib import Path
from typing import Optional, List
import json

class AzureBlobClient:
    """Client for interacting with Azure Blob Storage containers."""
    
    def __init__(
        self,
        container_name: str,
        connection_string: str = None
    ):
        """
        Initialize Azure Blob client.
        
        Args:
            container_name: Name of the Blob container
            connection_string: Azure connection string (defaults to env var AZURE_STORAGE_CONNECTION_STRING)
        """
        self.container_name = container_name
        self.connection_string = connection_string or os.getenv('AZURE_STORAGE_CONNECTION_STRING')
        
        if not self.connection_string:
            raise ValueError(
                "Azure connection string not found. Set AZURE_STORAGE_CONNECTION_STRING "
                "environment variable."
            )
            
        try:
            self.blob_service_client = BlobServiceClient.from_connection_string(self.connection_string)
            self.container_client = self.blob_service_client.get_container_client(self.container_name)
            
            # Create container if it doesn't exist
            if not self.container_client.exists():
                self.container_client.create_container()
                print(f"Created Azure container: {container_name}")
            else:
                print(f"Connected to Azure container: {container_name}")
                
        except Exception as e:
            raise RuntimeError(f"Failed to initialize Azure Blob Client: {e}")
    
    def upload_file(
        self,
        local_path: str,
        blob_name: str,
        metadata: dict = None,
        content_type: str = None
    ) -> str:
        """
        Upload a file to Azure Blob Storage.
        
        Args:
            local_path: Path to local file
            blob_name: Name of the blob (path within container)
            metadata: Optional metadata dict to attach
            content_type: Optional content type (auto-detected if not provided)
        
        Returns:
            Blob URL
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
        
        content_settings = ContentSettings(content_type=content_type)
        
        try:
            blob_client = self.container_client.get_blob_client(blob_name)
            
            with open(local_path, "rb") as data:
                blob_client.upload_blob(
                    data, 
                    overwrite=True, 
                    content_settings=content_settings,
                    metadata=metadata
                )
            
            print(f"Uploaded: {local_path} -> {blob_client.url}")
            return blob_client.url
            
        except Exception as e:
            raise RuntimeError(f"Failed to upload file to Azure: {e}")
    
    def download_file(self, blob_name: str, local_path: str) -> str:
        """
        Download a file from Azure Blob Storage.
        
        Args:
            blob_name: Name of the blob
            local_path: Local path to save file
        
        Returns:
            Path to downloaded file
        """
        local_path = Path(local_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        
        try:
            blob_client = self.container_client.get_blob_client(blob_name)
            
            with open(local_path, "wb") as download_file:
                download_file.write(blob_client.download_blob().readall())
            
            print(f"Downloaded: {blob_name} -> {local_path}")
            return str(local_path)
            
        except ResourceNotFoundError:
            raise FileNotFoundError(f"Blob not found: {blob_name}")
        except Exception as e:
            raise RuntimeError(f"Failed to download file from Azure: {e}")
    
    def list_files(self, prefix: str = "") -> List[dict]:
        """
        List files in container with given prefix.
        
        Args:
            prefix: Name prefix to filter
        
        Returns:
            List of file info dicts
        """
        try:
            blobs = self.container_client.list_blobs(name_starts_with=prefix)
            
            files = []
            for blob in blobs:
                files.append({
                    'key': blob.name,
                    'size': blob.size,
                    'last_modified': blob.last_modified,
                    'uri': self.container_client.get_blob_client(blob.name).url
                })
            
            return files
            
        except Exception as e:
            raise RuntimeError(f"Failed to list files in Azure: {e}")
    
    def delete_file(self, blob_name: str) -> bool:
        """Delete a file from Azure Blob Storage."""
        try:
            self.container_client.delete_blob(blob_name)
            print(f"Deleted: {blob_name}")
            return True
        except ResourceNotFoundError:
            return False
        except Exception as e:
            raise RuntimeError(f"Failed to delete file from Azure: {e}")
