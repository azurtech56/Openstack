#!/usr/bin/env python3
"""
HDFS Upload Proxy Service
Handles file uploads to HDFS via WebHDFS REST API
Supports both kubectl-based and direct WebHDFS uploads
"""

import os
import subprocess
import tempfile
import logging
import requests
from pathlib import Path
from typing import Tuple, Optional
from datetime import datetime
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class HDFSUploadProxy:
    """
    Proxy service for uploading files to HDFS

    Handles:
    - Direct file uploads via HTTP/REST
    - Temporary file management
    - HDFS directory structure maintenance
    - Error handling and validation
    """

    def __init__(
        self,
        namenode_pod: Optional[str] = None,
        namespace: str = "big-data",
        kubeconfig: Optional[str] = None,
        temp_dir: str = "/tmp/hdfs-uploads",
        webhdfs_url: Optional[str] = None
    ):
        """
        Initialize HDFS Upload Proxy

        Args:
            namenode_pod: Name of the HDFS NameNode pod (auto-discovered if not provided)
            namespace: Kubernetes namespace
            kubeconfig: Path to kubeconfig file
            temp_dir: Temporary directory for staged files
            webhdfs_url: WebHDFS endpoint URL (from env var WEBHDFS_URL)
        """
        self.namespace = namespace
        self.kubeconfig = kubeconfig or os.getenv('KUBECONFIG', '/var/www/portail-unified/.kube/config')
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(exist_ok=True, parents=True)

        self.kubectl_cmd = "/usr/bin/kubectl"

        # Auto-discover namenode pod if not provided
        if namenode_pod:
            self.namenode_pod = namenode_pod
        else:
            self.namenode_pod = self._discover_namenode_pod()

        # WebHDFS configuration (from environment variables)
        self.webhdfs_url = webhdfs_url or os.getenv('WEBHDFS_URL')
        if not self.webhdfs_url:
            raise ValueError("WEBHDFS_URL environment variable must be set (e.g., http://192.168.10.229:50070)")
        self.webhdfs_user = os.getenv('WEBHDFS_USER', 'hadoop')

        logger.info(f"✓ HDFSUploadProxy initialized for pod: {self.namenode_pod}")
        logger.info(f"✓ WebHDFS URL: {self.webhdfs_url}")

    def _discover_namenode_pod(self) -> str:
        """
        Auto-discover HDFS NameNode pod from Kubernetes cluster

        Returns:
            str: NameNode pod name
        """
        try:
            cmd = [
                self.kubectl_cmd,
                "get", "pods",
                "-n", self.namespace,
                "-l", "app=hdfs-namenode",
                "-o", "jsonpath={.items[0].metadata.name}"
            ]
            if self.kubeconfig:
                cmd.extend(["--kubeconfig", self.kubeconfig])

            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            if result.returncode == 0 and result.stdout.strip():
                pod_name = result.stdout.strip()
                logger.info(f"✓ Auto-discovered NameNode pod: {pod_name}")
                return pod_name
            else:
                logger.error(f"Failed to discover NameNode pod: {result.stderr}")
                raise RuntimeError("Could not auto-discover HDFS NameNode pod")
        except Exception as e:
            logger.error(f"Pod discovery failed: {e}")
            raise

    def upload_file(
        self,
        local_file_path: str,
        hdfs_destination: str,
        create_dirs: bool = True
    ) -> Tuple[bool, str]:
        """
        Upload a file to HDFS using WebHDFS

        Args:
            local_file_path: Path to local file
            hdfs_destination: Destination path in HDFS
            create_dirs: Whether to create parent directories

        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            local_path = Path(local_file_path)

            if not local_path.exists():
                return False, f"Local file not found: {local_file_path}"

            if not local_path.is_file():
                return False, f"Not a file: {local_file_path}"

            # Create parent directories if needed
            if create_dirs:
                hdfs_dir = str(Path(hdfs_destination).parent)
                success, msg = self._create_hdfs_directory(hdfs_dir)
                if not success:
                    logger.warning(f"Failed to create HDFS directory: {msg}")

            # Read file data
            with open(local_path, 'rb') as f:
                data = f.read()

            # Upload via WebHDFS
            success, msg = self._upload_via_webhdfs(data, hdfs_destination)
            if success:
                logger.info(f"Uploaded {local_file_path} → {hdfs_destination} (WebHDFS)")
                return True, msg
            else:
                logger.error(f"WebHDFS upload failed: {msg}")
                return False, msg

        except Exception as e:
            logger.error(f"Upload failed: {e}")
            return False, str(e)

    def upload_data(
        self,
        data: bytes,
        hdfs_destination: str,
        create_dirs: bool = True
    ) -> Tuple[bool, str]:
        """
        Upload data (bytes) directly to HDFS

        Args:
            data: File data as bytes
            hdfs_destination: Destination path in HDFS
            create_dirs: Whether to create parent directories

        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            # Create parent directories
            if create_dirs:
                hdfs_dir = str(Path(hdfs_destination).parent)
                self._create_hdfs_directory(hdfs_dir)

            # Write to temporary file
            filename = Path(hdfs_destination).name
            temp_file = self.temp_dir / filename

            with open(temp_file, 'wb') as f:
                f.write(data)

            # Upload using file method
            return self.upload_file(str(temp_file), hdfs_destination, create_dirs=False)

        except Exception as e:
            logger.error(f"Data upload failed: {e}")
            return False, str(e)

    def create_directory(self, hdfs_path: str) -> Tuple[bool, str]:
        """
        Create a directory in HDFS

        Args:
            hdfs_path: HDFS directory path

        Returns:
            tuple: (success: bool, message: str)
        """
        return self._create_hdfs_directory(hdfs_path)

    def list_files(self, hdfs_path: str) -> Tuple[bool, list]:
        """
        List files in HDFS directory

        Args:
            hdfs_path: HDFS directory path

        Returns:
            tuple: (success: bool, files: list)
        """
        try:
            cmd = f"hadoop fs -ls {hdfs_path}"
            success, output = self._exec_in_pod(cmd)

            if not success:
                return False, []

            files = []
            for line in output.strip().split('\n')[1:]:  # Skip header
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 8:
                        filename = parts[-1]
                        size = parts[-4]
                        files.append({
                            'name': filename,
                            'size': size
                        })

            return True, files

        except Exception as e:
            logger.error(f"List failed: {e}")
            return False, []

    def delete_file(self, hdfs_path: str) -> Tuple[bool, str]:
        """
        Delete a file from HDFS

        Args:
            hdfs_path: HDFS file path

        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            cmd = f"hadoop fs -rm {hdfs_path}"
            success, output = self._exec_in_pod(cmd)

            if not success:
                return False, f"Delete failed: {output}"

            logger.info(f"Deleted {hdfs_path}")
            return True, f"Successfully deleted {hdfs_path}"

        except Exception as e:
            logger.error(f"Delete failed: {e}")
            return False, str(e)

    # Private helper methods

    def _upload_via_webhdfs(
        self,
        data: bytes,
        hdfs_path: str
    ) -> Tuple[bool, str]:
        """Upload file to HDFS using WebHDFS REST API with proper redirect handling"""
        try:
            import re
            
            # Build WebHDFS URL
            webhdfs_path = f"/webhdfs/v1{hdfs_path}"
            url = f"{self.webhdfs_url}{webhdfs_path}"
            params = {
                'op': 'CREATE',
                'overwrite': 'true',
                'user.name': self.webhdfs_user
            }
            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            full_url = f"{url}?{query_string}"
            
            logger.info(f"WebHDFS: Uploading {len(data)} bytes to {hdfs_path}")
            
            # Send PUT to NameNode (no auto-redirect)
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
            
            # Handle 307 redirect
            if response1.status_code == 307 and 'Location' in response1.headers:
                location = response1.headers['Location']
                logger.info(f"WebHDFS: Got 307 redirect")
                
                # Transform pod hostname to LoadBalancer IP
                # Get DataNode LoadBalancer IP from environment or extract from location header
                datanode_lb_ip = os.getenv('HDFS_DATANODE_LB_IP', 'hdfs-datanode')
                if datanode_lb_ip.startswith('hdfs-datanode'):
                    # Keep the original URL if no LoadBalancer IP configured
                    fixed_url = location
                else:
                    fixed_url = re.sub(
                        r'http://hdfs-datanode[^:]*:9864',
                        f'http://{datanode_lb_ip}:9864',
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
                    return True, f"Successfully uploaded to {hdfs_path}"
                else:
                    return False, f"WebHDFS DataNode upload failed: HTTP {response2.status_code}"
            
            elif response1.status_code in [200, 201, 204]:
                return True, f"Successfully uploaded to {hdfs_path}"
            else:
                return False, f"WebHDFS NameNode upload failed: HTTP {response1.status_code}"
        
        except Exception as e:
            logger.error(f"WebHDFS upload error: {str(e)}")
            return False, f"WebHDFS upload error: {str(e)}"

    def _create_hdfs_directory_webhdfs(self, hdfs_path: str) -> Tuple[bool, str]:
        """
        Create directory in HDFS using WebHDFS REST API

        Args:
            hdfs_path: HDFS directory path

        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            # WebHDFS MKDIRS operation endpoint
            webhdfs_path = f"/webhdfs/v1{hdfs_path}"
            url = f"{self.webhdfs_url}{webhdfs_path}"

            params = {
                'op': 'MKDIRS',
                'user.name': self.webhdfs_user
            }

            logger.debug(f"WebHDFS: Creating directory {hdfs_path}")
            response = requests.put(
                url,
                params=params,
                timeout=60
            )

            if response.status_code in [200, 201]:
                logger.info(f"WebHDFS: Directory created/exists: {hdfs_path}")
                return True, f"Directory ready: {hdfs_path}"
            else:
                error_msg = f"WebHDFS returned {response.status_code}: {response.text}"
                logger.warning(f"WebHDFS mkdir failed: {error_msg}")
                return False, error_msg

        except Exception as e:
            msg = f"WebHDFS mkdir error: {e}"
            logger.error(msg)
            return False, msg

    def _create_hdfs_directory(self, hdfs_path: str) -> Tuple[bool, str]:
        """Create directory in HDFS using WebHDFS"""
        try:
            # Use WebHDFS MKDIRS
            success, msg = self._create_hdfs_directory_webhdfs(hdfs_path)
            if success:
                logger.info(f"Directory created/exists: {hdfs_path} (WebHDFS)")
                return True, msg
            else:
                logger.warning(f"Failed to create directory: {msg}")
                return False, msg

        except Exception as e:
            logger.error(f"Directory creation failed: {e}")
            return False, str(e)

    def _copy_to_container(self, local_path: str, container_path: str) -> Tuple[bool, str]:
        """Copy file from local to container"""
        try:
            env = os.environ.copy()
            env['KUBECONFIG'] = self.kubeconfig

            cmd = [
                self.kubectl_cmd,
                'cp',
                local_path,
                f"{self.namespace}/{self.namenode_pod}:{container_path}"
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=env,
                timeout=60
            )

            if result.returncode != 0:
                return False, result.stderr

            logger.debug(f"Copied to container: {local_path} → {container_path}")
            return True, ""

        except subprocess.TimeoutExpired:
            return False, "Copy operation timed out"
        except Exception as e:
            logger.error(f"Copy failed: {e}")
            return False, str(e)

    def _exec_in_pod(self, command: str) -> Tuple[bool, str]:
        """Execute command in NameNode pod"""
        try:
            env = os.environ.copy()
            env['KUBECONFIG'] = self.kubeconfig

            cmd = [
                self.kubectl_cmd,
                'exec',
                '-n', self.namespace,
                self.namenode_pod,
                '--',
                'bash', '-c',
                command
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                env=env,
                timeout=60
            )

            success = result.returncode == 0
            output = result.stdout if success else result.stderr

            if not success:
                logger.warning(f"Command failed: {command}")
                logger.warning(f"Error: {output}")

            return success, output

        except subprocess.TimeoutExpired:
            return False, "Command execution timed out"
        except Exception as e:
            logger.error(f"Execution failed: {e}")
            return False, str(e)

    def get_cluster_stats(self) -> dict:
        """
        Get HDFS cluster statistics (capacity, usage, DataNode count)

        Returns:
            dict: Cluster statistics with total_capacity, used_storage, available_storage, datanode_count
        """
        try:
            # Query WebHDFS for cluster statistics
            stats_url = f"{self.webhdfs_url}/jmx?qry=Hadoop:service=NameNode,name=FSNamesystemState"

            response = requests.get(stats_url, timeout=10)
            response.raise_for_status()

            data = response.json()
            beans = data.get('beans', [])

            if not beans:
                logger.warning("No JMX beans returned from NameNode")
                return self._get_default_stats()

            fsstate = beans[0]

            # Extract statistics from Hadoop JMX (keys are CapacityTotal, CapacityUsed, etc.)
            total_capacity_bytes = int(fsstate.get('CapacityTotal', 0))
            used_storage_bytes = int(fsstate.get('CapacityUsed', 0))
            available_bytes = int(fsstate.get('CapacityRemaining', 0))
            datanode_count = int(fsstate.get('NumLiveDataNodes', 0))

            # Convert bytes to GB
            total_capacity_gb = total_capacity_bytes / (1024 ** 3)
            used_storage_gb = used_storage_bytes / (1024 ** 3)
            available_gb = available_bytes / (1024 ** 3)

            logger.info(f"Cluster stats: {total_capacity_gb:.2f}GB total, {used_storage_gb:.2f}GB used, {datanode_count} DataNodes")

            return {
                'total_capacity': round(total_capacity_gb, 2),
                'used_storage': round(used_storage_gb, 2),
                'available_storage': round(available_gb, 2),
                'datanode_count': datanode_count,
                'status': 'healthy'
            }

        except Exception as e:
            logger.error(f"Failed to get cluster stats: {e}")
            return self._get_default_stats()

    def _get_default_stats(self) -> dict:
        """
        Return default statistics when WebHDFS is unavailable

        Returns:
            dict: Default cluster statistics
        """
        return {
            'total_capacity': 117.5,
            'used_storage': 0,
            'available_storage': 117.5,
            'datanode_count': 4,
            'status': 'degraded'
        }

    def cleanup_temp_files(self) -> int:
        """
        Clean up temporary files

        Returns:
            int: Number of files deleted
        """
        try:
            count = 0
            for file in self.temp_dir.iterdir():
                if file.is_file():
                    file.unlink()
                    count += 1

            logger.info(f"Cleaned up {count} temporary files")
            return count

        except Exception as e:
            logger.error(f"Cleanup failed: {e}")
            return 0


class HDFSUploadAPI:
    """
    REST API wrapper for HDFS uploads
    Can be integrated with Flask/FastAPI
    """

    def __init__(self, hdfs_proxy: HDFSUploadProxy):
        """
        Initialize API wrapper

        Args:
            hdfs_proxy: HDFSUploadProxy instance
        """
        self.proxy = hdfs_proxy

    def handle_file_upload(
        self,
        file_obj,
        hdfs_path: str,
        job_id: Optional[str] = None
    ) -> dict:
        """
        Handle file upload request

        Args:
            file_obj: File object from HTTP request
            hdfs_path: Base HDFS path for upload
            job_id: Optional job identifier

        Returns:
            dict: Upload response
        """
        try:
            # Generate destination path
            filename = file_obj.filename or "upload"
            if job_id:
                destination = f"{hdfs_path}/{job_id}/{filename}"
            else:
                destination = f"{hdfs_path}/{filename}"

            # Read file data
            data = file_obj.read()

            # Upload
            success, message = self.proxy.upload_data(data, destination)

            return {
                'status': 'success' if success else 'error',
                'destination': destination,
                'filename': filename,
                'size': len(data),
                'message': message,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Upload request failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def handle_directory_list(self, hdfs_path: str) -> dict:
        """
        Handle directory listing request

        Returns:
            dict: File list response
        """
        try:
            success, files = self.proxy.list_files(hdfs_path)

            return {
                'status': 'success' if success else 'error',
                'path': hdfs_path,
                'files': files,
                'count': len(files),
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"List request failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def handle_delete(self, hdfs_path: str) -> dict:
        """
        Handle file deletion request

        Returns:
            dict: Delete response
        """
        try:
            success, message = self.proxy.delete_file(hdfs_path)

            return {
                'status': 'success' if success else 'error',
                'path': hdfs_path,
                'message': message,
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"Delete request failed: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
