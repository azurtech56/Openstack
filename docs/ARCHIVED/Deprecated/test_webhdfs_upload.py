#!/usr/bin/env python3
"""
Test script for WebHDFS upload functionality
Tests the new WebHDFS REST API integration
"""

import sys
import os
import tempfile
from pathlib import Path

# Add managers to path
sys.path.insert(0, str(Path(__file__).parent / 'portail' / 'managers'))

from hdfs_upload_proxy import HDFSUploadProxy

def test_webhdfs_upload():
    """Test WebHDFS file upload"""

    print("=" * 70)
    print("WebHDFS Upload Proxy Test")
    print("=" * 70)

    # Initialize proxy
    print("\n[1] Initializing HDFSUploadProxy...")
    proxy = HDFSUploadProxy(
        namenode_pod="hdfs-namenode-7978587576-86rmj",
        namespace="big-data",
        webhdfs_url="http://192.168.10.229:50070"
    )
    print("✓ Proxy initialized")

    # Create test file
    print("\n[2] Creating test file...")
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("name,value\n")
        f.write("test,123\n")
        f.write("sample,456\n")
        test_file = f.name
    print(f"✓ Test file created: {test_file}")

    # Test 1: Create directory
    print("\n[3] Testing directory creation...")
    test_dir = "/user/test-upload"
    success, msg = proxy.create_directory(test_dir)
    print(f"{'✓' if success else '✗'} Directory creation: {msg}")

    # Test 2: Upload file
    print("\n[4] Testing file upload...")
    hdfs_path = f"{test_dir}/test-file.csv"
    success, msg = proxy.upload_file(test_file, hdfs_path)
    print(f"{'✓' if success else '✗'} File upload: {msg}")

    # Test 3: List files
    if success:
        print("\n[5] Testing file listing...")
        success, files = proxy.list_files(test_dir)
        if success:
            print(f"✓ Files in {test_dir}:")
            for f in files:
                print(f"  - {f['name']} ({f['size']} bytes)")
        else:
            print(f"✗ Failed to list files: {files}")

    # Cleanup
    print("\n[6] Cleaning up...")
    os.unlink(test_file)
    print("✓ Test file removed")

    print("\n" + "=" * 70)
    print("Test Complete!")
    print("=" * 70)

if __name__ == '__main__':
    test_webhdfs_upload()
