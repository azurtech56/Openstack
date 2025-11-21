#!/usr/bin/env python3
"""
WebHDFS Uploader - Replacement module for hdfs_upload_proxy
Uses Python requests library instead of complex shell scripts
"""

import requests
import re
from typing import Tuple
import logging

logger = logging.getLogger(__name__)

def upload_file_webhdfs(
    file_path: str,
    hdfs_destination: str,
    webhdfs_url: str = 'http://192.168.10.229:50070',
    datanode_lb_ip: str = '192.168.10.222:9864',
    webhdfs_user: str = 'hadoop'
) -> Tuple[bool, str]:
    """
    Upload file to HDFS using WebHDFS with proper redirect handling

    Args:
        file_path: Local file path
        hdfs_destination: HDFS destination path
        webhdfs_url: WebHDFS NameNode URL
        datanode_lb_ip: DataNode LoadBalancer IP:port
        webhdfs_user: HDFS user

    Returns:
        (success: bool, message: str)
    """
    try:
        # Read file
        with open(file_path, 'rb') as f:
            data = f.read()

        # Build URL
        webhdfs_path = f"/webhdfs/v1{hdfs_destination}"
        url = f"{webhdfs_url}{webhdfs_path}"
        params = {
            'op': 'CREATE',
            'overwrite': 'true',
            'user.name': webhdfs_user
        }
        query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
        full_url = f"{url}?{query_string}"

        logger.info(f"WebHDFS: Uploading {file_path} to {hdfs_destination}")

        # Step 1: Send to NameNode (get 307 redirect)
        session = requests.Session()
        session.trust_env = False

        response1 = session.put(
            full_url,
            data=data,
            headers={'Content-Type': 'application/octet-stream'},
            allow_redirects=False,
            timeout=30
        )

        logger.info(f"WebHDFS: NameNode response HTTP {response1.status_code}")

        # Step 2: Handle redirect
        if response1.status_code == 307 and 'Location' in response1.headers:
            location = response1.headers['Location']
            logger.info(f"WebHDFS: Got 307 redirect to DataNode")

            # Transform pod hostname to LoadBalancer IP
            fixed_url = re.sub(
                r'http://hdfs-datanode[^:]*:9864',
                f'http://{datanode_lb_ip}',
                location
            )

            logger.info(f"WebHDFS: Retrying via DataNode LoadBalancer")
            response2 = session.put(
                fixed_url,
                data=data,
                headers={'Content-Type': 'application/octet-stream'},
                allow_redirects=False,
                timeout=60
            )

            logger.info(f"WebHDFS: DataNode response HTTP {response2.status_code}")

            if response2.status_code in [200, 201, 204]:
                return True, f"Successfully uploaded to {hdfs_destination}"
            else:
                return False, f"DataNode upload failed: HTTP {response2.status_code}"

        elif response1.status_code in [200, 201, 204]:
            return True, f"Successfully uploaded to {hdfs_destination}"
        else:
            return False, f"NameNode upload failed: HTTP {response1.status_code}"

    except Exception as e:
        logger.error(f"WebHDFS upload error: {e}")
        return False, str(e)


if __name__ == '__main__':
    import sys
    if len(sys.argv) < 3:
        print("Usage: python3 webhdfs_uploader.py <local_file> <hdfs_path>")
        sys.exit(1)

    success, msg = upload_file_webhdfs(sys.argv[1], sys.argv[2])
    print(f"{'✓' if success else '✗'} {msg}")
    sys.exit(0 if success else 1)
