#!/usr/bin/env python3
"""
HDFS Manager for Phase 4 - Big Data
Handles all HDFS operations for file upload, listing, and cleanup
"""

import os
import subprocess
import json
import requests
import shlex
import time
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class HDFSManager:
    """
    Manages HDFS cluster operations and file management

    Supports:
    - File upload/download
    - Directory creation/listing
    - File deletion
    - Cluster status monitoring
    - WebHDFS API operations
    """

    def __init__(
        self,
        namenode_host: str = "hdfs-namenode-0.hdfs-namenode",
        namenode_port: int = 8020,
        webhdfs_port: int = 50075,
        namespace: str = "big-data",
        kubeconfig: Optional[str] = None
    ):
        """
        Initialize HDFS Manager

        Args:
            namenode_host: NameNode hostname/IP
            namenode_port: NameNode RPC port (default 8020)
            webhdfs_port: WebHDFS port (default 50075)
            namespace: Kubernetes namespace for HDFS
            kubeconfig: Path to kubeconfig file
        """
        self.namenode_host = namenode_host
        self.namenode_port = namenode_port
        self.webhdfs_port = webhdfs_port
        self.namespace = namespace
        self.kubeconfig = kubeconfig or os.getenv('KUBECONFIG', '/var/www/portail-unified/.kube/config')

        # HDFS paths
        self.hdfs_url = f"hdfs://{self.namenode_host}:{self.namenode_port}"
        self.webhdfs_base = f"http://{self.namenode_host}:{self.webhdfs_port}/webhdfs/v1"

        # Local kubectl command
        self.kubectl_cmd = "/usr/bin/kubectl"

        # Directory structure
        self.hdfs_dirs = {
            'uploads': '/user/uploads',
            'results': '/user/results',
            'jobs': '/jobs',
            'tmp': '/tmp',
            'spark_jobs': '/spark-jobs'
        }

        print(f"✓ HDFSManager initialized: {self.namenode_host}:{self.namenode_port}")

    def is_cluster_ready(self) -> bool:
        """
        Check if HDFS cluster is ready and accessible

        Returns:
            bool: True if cluster is accessible, False otherwise
        """
        try:
            result = self._run_hdfs_command('dfsadmin -report', timeout=10)
            return 'Live datanodes' in result
        except Exception as e:
            print(f"⚠ HDFS cluster not ready: {e}")
            return False

    def get_cluster_status(self) -> Dict:
        """
        Get HDFS cluster status information

        Returns:
            dict: Cluster status with live/dead datanodes, capacity, etc.
        """
        try:
            report = self._run_hdfs_command('dfsadmin -report')

            status = {
                'healthy': True,
                'report': report,
                'timestamp': datetime.now().isoformat()
            }

            # Parse datanodes
            if 'Live datanodes' in report:
                lines = report.split('\n')
                for i, line in enumerate(lines):
                    if 'Live datanodes' in line:
                        # Next line has the count
                        if i + 1 < len(lines):
                            status['live_datanodes'] = lines[i + 1].strip()

            return status
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def list_files(self, hdfs_path: str = '/') -> List[Dict]:
        """
        List files in HDFS directory

        Args:
            hdfs_path: HDFS path to list

        Returns:
            list: List of file/directory dictionaries
        """
        try:
            url = f"{self.webhdfs_base}{hdfs_path}?op=LISTSTATUS"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                files = data.get('FileStatuses', {}).get('FileStatus', [])

                return [
                    {
                        'path': f.get('pathSuffix'),
                        'type': f.get('type'),
                        'size': f.get('length', 0),
                        'modified': datetime.fromtimestamp(f.get('modificationTime', 0) / 1000).isoformat(),
                        'replication': f.get('replication', 0),
                        'owner': f.get('owner', 'unknown'),
                        'group': f.get('group', 'unknown'),
                        'permission': f.get('permission', 'unknown')
                    }
                    for f in files
                ]
            else:
                print(f"⚠ WebHDFS returned status {response.status_code}")
                return []

        except Exception as e:
            print(f"✗ Error listing files: {e}")
            return []

    def get_file_info(self, hdfs_path: str) -> Optional[Dict]:
        """
        Get information about a specific file

        Args:
            hdfs_path: HDFS path to file

        Returns:
            dict: File information or None if not found
        """
        try:
            url = f"{self.webhdfs_base}{hdfs_path}?op=GETFILESTATUS"
            response = requests.get(url, timeout=10)

            if response.status_code == 200:
                data = response.json()
                f = data.get('FileStatus', {})

                return {
                    'path': hdfs_path,
                    'type': f.get('type'),
                    'size': f.get('length', 0),
                    'modified': datetime.fromtimestamp(f.get('modificationTime', 0) / 1000).isoformat(),
                    'replication': f.get('replication', 0),
                    'owner': f.get('owner', 'unknown'),
                    'group': f.get('group', 'unknown'),
                    'permission': f.get('permission', 'unknown')
                }
            return None

        except Exception as e:
            print(f"✗ Error getting file info: {e}")
            return None

    def mkdir(self, hdfs_path: str, recursive: bool = True) -> bool:
        """
        Create directory in HDFS

        Args:
            hdfs_path: HDFS path to create
            recursive: Create parent directories

        Returns:
            bool: True if successful
        """
        try:
            cmd = f"dfs -mkdir"
            if recursive:
                cmd += " -p"
            cmd += f" {hdfs_path}"

            result = self._run_hdfs_command(cmd)
            print(f"✓ Created directory: {hdfs_path}")
            return True

        except Exception as e:
            print(f"✗ Error creating directory: {e}")
            return False

    def delete(self, hdfs_path: str, recursive: bool = True) -> bool:
        """
        Delete file or directory in HDFS

        Args:
            hdfs_path: HDFS path to delete
            recursive: Recursively delete directories

        Returns:
            bool: True if successful
        """
        try:
            cmd = "dfs -rm"
            if recursive:
                cmd += " -r"
            cmd += f" {hdfs_path}"

            self._run_hdfs_command(cmd)
            print(f"✓ Deleted: {hdfs_path}")
            return True

        except Exception as e:
            print(f"✗ Error deleting: {e}")
            return False

    def get_disk_usage(self, hdfs_path: str = '/') -> Dict:
        """
        Get disk usage for path

        Args:
            hdfs_path: HDFS path to check

        Returns:
            dict: Usage information
        """
        try:
            result = self._run_hdfs_command(f"dfs -du -h {hdfs_path}")
            lines = result.strip().split('\n')

            usage = []
            for line in lines:
                parts = line.split()
                if len(parts) >= 2:
                    usage.append({
                        'size': parts[0],
                        'path': parts[-1]
                    })

            return {'success': True, 'usage': usage}

        except Exception as e:
            return {'success': False, 'error': str(e)}

    def get_storage_stats(self) -> Dict:
        """
        Get HDFS storage statistics

        Returns:
            dict: Storage capacity, used, available space
        """
        try:
            report = self._run_hdfs_command('dfsadmin -report')

            # Parse report for storage info
            stats = {
                'timestamp': datetime.now().isoformat(),
                'healthy': True
            }

            # Extract key information from report
            lines = report.split('\n')
            for i, line in enumerate(lines):
                if 'Configured Capacity:' in line:
                    stats['total_capacity'] = line.split(':')[1].strip()
                elif 'Present Capacity:' in line:
                    stats['present_capacity'] = line.split(':')[1].strip()
                elif 'DFS Used:' in line:
                    stats['dfs_used'] = line.split(':')[1].strip()
                elif 'DFS Remaining:' in line:
                    stats['dfs_remaining'] = line.split(':')[1].strip()

            return stats

        except Exception as e:
            return {'healthy': False, 'error': str(e)}

    def upload_file(self, local_path: str, hdfs_path: str) -> bool:
        """
        Upload file to HDFS

        Args:
            local_path: Local file path
            hdfs_path: Destination HDFS path

        Returns:
            bool: True if successful
        """
        try:
            if not os.path.exists(local_path):
                raise FileNotFoundError(f"Local file not found: {local_path}")

            # Ensure parent directory exists in HDFS
            hdfs_dir = hdfs_path.rsplit('/', 1)[0]
            if hdfs_dir and hdfs_dir != '/':
                self.mkdir(hdfs_dir)

            # Upload file
            self._run_hdfs_command(f"dfs -put {local_path} {hdfs_path}")
            print(f"✓ Uploaded: {local_path} → {hdfs_path}")
            return True

        except Exception as e:
            print(f"✗ Error uploading file: {e}")
            return False

    def download_file(self, hdfs_path: str, local_path: str) -> bool:
        """
        Download file from HDFS

        Args:
            hdfs_path: HDFS file path
            local_path: Destination local path

        Returns:
            bool: True if successful
        """
        try:
            # Ensure local directory exists
            os.makedirs(os.path.dirname(local_path) or '.', exist_ok=True)

            # Download file
            self._run_hdfs_command(f"dfs -get {hdfs_path} {local_path}")
            print(f"✓ Downloaded: {hdfs_path} → {local_path}")
            return True

        except Exception as e:
            print(f"✗ Error downloading file: {e}")
            return False

    def cleanup_old_files(self, hdfs_path: str, ttl_seconds: int, dry_run: bool = False) -> Dict:
        """
        Delete files older than TTL in specified path

        Args:
            hdfs_path: HDFS path to scan
            ttl_seconds: Time to live in seconds
            dry_run: If True, only report, don't delete

        Returns:
            dict: Cleanup statistics
        """
        try:
            current_time = time.time()
            deleted_count = 0
            freed_space = 0
            deleted_files = []

            # Get all files recursively
            files = self._list_recursive(hdfs_path)

            for file_info in files:
                file_mtime = file_info.get('modificationTime', 0)
                file_age = current_time - (file_mtime / 1000)  # Convert ms to seconds

                if file_age > ttl_seconds:
                    deleted_files.append({
                        'path': file_info['path'],
                        'size_bytes': file_info.get('length', 0),
                        'age_seconds': file_age
                    })

                    freed_space += file_info.get('length', 0)

                    if not dry_run:
                        self.delete(file_info['path'], recursive=False)
                        deleted_count += 1

            return {
                'success': True,
                'deleted_count': deleted_count,
                'freed_space_mb': freed_space / (1024 * 1024),
                'dry_run': dry_run,
                'deleted_files': deleted_files,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _run_hdfs_command(self, hdfs_args: str, timeout: int = 30) -> str:
        """
        Execute HDFS command via kubectl exec

        Args:
            hdfs_args: Arguments to pass to hdfs command
            timeout: Command timeout in seconds

        Returns:
            str: Command output

        Raises:
            Exception: If command fails
        """
        try:
            # Build kubectl command
            cmd = (
                f"{self.kubectl_cmd} "
                f"--kubeconfig={self.kubeconfig} "
                f"exec -it hdfs-namenode-0 -n {self.namespace} -- "
                f"/opt/hadoop/bin/hdfs {hdfs_args}"
            )

            result = subprocess.run(
                shlex.split(cmd),
                capture_output=True,
                text=True,
                timeout=timeout
            )

            if result.returncode != 0:
                raise RuntimeError(f"HDFS command failed: {result.stderr}")

            return result.stdout

        except subprocess.TimeoutExpired:
            raise TimeoutError(f"HDFS command timed out after {timeout}s")
        except Exception as e:
            raise Exception(f"Error running HDFS command: {e}")

    def _list_recursive(self, hdfs_path: str) -> List[Dict]:
        """
        Recursively list all files in HDFS path

        Args:
            hdfs_path: HDFS path to scan

        Returns:
            list: List of all files (non-recursive)
        """
        files = []

        def walk(path):
            try:
                items = self.list_files(path)
                for item in items:
                    full_path = f"{path}/{item['path']}" if path != '/' else f"/{item['path']}"

                    if item['type'] == 'DIRECTORY':
                        # Recursively walk directories
                        walk(full_path)
                    else:
                        # Add file with modification time
                        file_info = self.get_file_info(full_path)
                        if file_info:
                            files.append(file_info)
            except Exception as e:
                print(f"⚠ Error walking path {path}: {e}")

        walk(hdfs_path)
        return files


class HDFSCleanupService:
    """
    Background service for HDFS file cleanup based on TTL
    """

    def __init__(self, hdfs_manager: HDFSManager):
        """
        Initialize cleanup service

        Args:
            hdfs_manager: HDFSManager instance
        """
        self.hdfs_manager = hdfs_manager

    def cleanup(self, ttl_config: Dict, dry_run: bool = False) -> Dict:
        """
        Execute cleanup based on TTL configuration

        Args:
            ttl_config: Dictionary with TTL values in seconds:
                {
                    'uploads': 86400,        # 24 hours
                    'intermediate': 43200,  # 12 hours
                    'results': 2592000,     # 30 days
                    'temp': 604800          # 7 days
                }
            dry_run: If True, only report, don't delete

        Returns:
            dict: Cleanup results
        """
        results = {
            'timestamp': datetime.now().isoformat(),
            'dry_run': dry_run,
            'cleanup_details': {},
            'total_deleted': 0,
            'total_freed_mb': 0
        }

        # Define paths and their TTLs
        cleanup_paths = {
            'uploads': (self.hdfs_manager.hdfs_dirs['uploads'], ttl_config.get('uploads', 86400)),
            'intermediate': (self.hdfs_manager.hdfs_dirs['jobs'], ttl_config.get('intermediate', 43200)),
            'temp': (self.hdfs_manager.hdfs_dirs['tmp'], ttl_config.get('temp', 604800)),
        }

        # Run cleanup for each path
        for cleanup_type, (hdfs_path, ttl_seconds) in cleanup_paths.items():
            result = self.hdfs_manager.cleanup_old_files(hdfs_path, ttl_seconds, dry_run)

            results['cleanup_details'][cleanup_type] = {
                'path': hdfs_path,
                'ttl_seconds': ttl_seconds,
                'deleted_count': result.get('deleted_count', 0),
                'freed_space_mb': result.get('freed_space_mb', 0),
                'success': result.get('success', False)
            }

            if result.get('success'):
                results['total_deleted'] += result.get('deleted_count', 0)
                results['total_freed_mb'] += result.get('freed_space_mb', 0)

        return results


# Module initialization
if __name__ == "__main__":
    # Test HDFS Manager
    manager = HDFSManager()

    if manager.is_cluster_ready():
        print("\n=== HDFS Cluster Status ===")
        status = manager.get_cluster_status()
        print(json.dumps(status, indent=2))

        print("\n=== Storage Stats ===")
        stats = manager.get_storage_stats()
        print(json.dumps(stats, indent=2))

        print("\n=== Root Directory ===")
        files = manager.list_files('/')
        print(json.dumps(files, indent=2))
    else:
        print("HDFS cluster is not ready")
