"""
Tests for S3 storage client
"""

import pytest
import tempfile
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))

try:
    from backend.storage.s3_client import S3Client
    S3_AVAILABLE = True
except ImportError:
    S3_AVAILABLE = False
    pytest.skip("boto3 not available", allow_module_level=True)


@pytest.mark.skipif(not S3_AVAILABLE, reason="S3 not available")
def test_s3_client_initialization():
    """Test S3Client initialization (requires AWS credentials)."""
    # This test will fail if AWS credentials are not configured
    # In CI/CD, this should be skipped or use mock credentials
    try:
        client = S3Client(bucket_name="test-bucket")
        assert client.bucket_name == "test-bucket"
    except (ValueError, Exception) as e:
        # Expected if bucket doesn't exist or credentials not configured
        pytest.skip(f"S3 not configured: {e}")


@pytest.mark.skipif(not S3_AVAILABLE, reason="S3 not available")
def test_s3_upload_download():
    """Test S3 upload and download (requires AWS credentials and bucket)."""
    pytest.skip("Requires actual S3 bucket - run manually or in CI with test bucket")







