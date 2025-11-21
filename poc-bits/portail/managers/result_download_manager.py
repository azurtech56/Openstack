#!/usr/bin/env python3
"""
Result Download Manager - Phase 4.2
Handles retrieval and download of Spark job results from HDFS
"""

import os
import subprocess
import tempfile
import logging
from pathlib import Path
from typing import Tuple, Optional, Dict
from datetime import datetime
import json
import csv

logger = logging.getLogger(__name__)


class ResultDownloadManager:
    """
    Manages result retrieval and formatting from HDFS

    Supports:
    - Format conversion (CSV, JSON, Parquet)
    - Streaming downloads
    - Result metadata extraction
    - Compression
    """

    def __init__(
        self,
        namenode_pod: str,
        namespace: str = "big-data",
        kubeconfig: Optional[str] = None,
        temp_dir: str = "/tmp/spark-results"
    ):
        """
        Initialize Result Download Manager

        Args:
            namenode_pod: Name of HDFS NameNode pod
            namespace: Kubernetes namespace
            kubeconfig: Path to kubeconfig file
            temp_dir: Temporary directory for staging
        """
        self.namenode_pod = namenode_pod
        self.namespace = namespace
        self.kubeconfig = kubeconfig or os.getenv('KUBECONFIG', '/var/www/portail-unified/.kube/config')
        self.temp_dir = Path(temp_dir)
        self.temp_dir.mkdir(exist_ok=True, parents=True)

        self.kubectl_cmd = "/usr/bin/kubectl"

        logger.info(f"✓ ResultDownloadManager initialized for pod: {namenode_pod}")

    def get_result(
        self,
        job_id: str,
        hdfs_results_path: str = "/user/results",
        target_format: Optional[str] = None
    ) -> Tuple[Optional[bytes], str, Dict]:
        """
        Get result from local storage or HDFS and optionally convert format

        Args:
            job_id: Spark job identifier
            hdfs_results_path: Base HDFS path for results
            target_format: Target format (csv, json, parquet)

        Returns:
            tuple: (data: bytes, format: str, metadata: dict)
        """
        try:
            # First, check for results in local temporary directory
            local_results_dir = Path("/tmp/spark-results") / job_id
            if local_results_dir.exists():
                result_files = list(local_results_dir.glob('results.*'))
                if result_files:
                    result_file = result_files[0]
                    source_format = self._detect_format(str(result_file))

                    # Read local file
                    with open(result_file, 'rb') as f:
                        data = f.read()

                    logger.info(f"Retrieved results for job {job_id} from local storage: {result_file}")

                    # Convert format if needed
                    if target_format and target_format != source_format:
                        try:
                            data = self._convert_format(data, source_format, target_format)
                            source_format = target_format
                        except Exception as e:
                            logger.warning(f"Format conversion failed: {e}")

                    metadata = {
                        'job_id': job_id,
                        'source_path': str(result_file),
                        'source_format': source_format,
                        'size_bytes': len(data) if data else 0,
                        'retrieved_at': datetime.now().isoformat(),
                        'source': 'local'
                    }

                    return data, source_format, metadata

            # Fall back to HDFS
            results_dir = f"{hdfs_results_path}/{job_id}"

            # List files in result directory
            files = self._list_hdfs_files(results_dir)

            if not files:
                # Last fallback: try to fetch from pod directly
                logger.info(f"No results in HDFS, attempting to fetch from pod for job {job_id}")
                pod_result = self._fetch_results_from_pod(job_id)
                if pod_result[0] is not None:
                    return pod_result
                return None, "", {'error': f'No results found for job {job_id}'}

            # Find the main result file
            result_file = None
            source_format = None

            for file_info in files:
                filepath = file_info['path']
                filename = Path(filepath).name

                # Skip directories and metadata files
                if filename.startswith('_') or filename.startswith('.'):
                    continue

                result_file = filepath
                source_format = self._detect_format(filepath)
                break

            if not result_file:
                return None, "", {'error': 'No valid result files found'}

            # Download result file
            data = self._download_hdfs_file(result_file)

            if data is None:
                return None, "", {'error': f'Failed to download {result_file}'}

            # Convert format if needed
            if target_format and target_format != source_format:
                try:
                    data = self._convert_format(data, source_format, target_format)
                    source_format = target_format
                except Exception as e:
                    logger.warning(f"Format conversion failed: {e}")

            metadata = {
                'job_id': job_id,
                'source_path': result_file,
                'source_format': source_format,
                'size_bytes': len(data) if data else 0,
                'retrieved_at': datetime.now().isoformat(),
                'source': 'hdfs'
            }

            return data, source_format, metadata

        except Exception as e:
            logger.error(f"Get result failed: {e}")
            return None, "", {'error': str(e)}

    def _fetch_results_from_pod(self, job_id: str, target_format: Optional[str] = 'csv') -> Tuple[Optional[bytes], str, Dict]:
        """
        Fetch results from Spark job pod using kubectl cp
        
        Args:
            job_id: Spark job identifier
            target_format: Target format (csv, json, parquet)
            
        Returns:
            tuple: (data: bytes, format: str, metadata: dict) or (None, "", error_dict)
        """
        try:
            import subprocess
            import tempfile
            import os
            from pathlib import Path
            
            # Find the job pod
            env = os.environ.copy()
            env['KUBECONFIG'] = self.kubeconfig
            
            # List pods matching job_id
            cmd = [
                self.kubectl_cmd,
                'get', 'pods',
                '-n', self.namespace,
                '-o', 'jsonpath={.items[*].metadata.name}'
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=10)
            pod_names = result.stdout.strip().split()
            
            job_pod = None
            for pod_name in pod_names:
                if job_id in pod_name:
                    job_pod = pod_name
                    break
            
            if not job_pod:
                logger.warning(f"Could not find pod for job {job_id}")
                return None, "", {'error': f'Pod not found for job {job_id}'}
            
            # Check pod status
            cmd = [self.kubectl_cmd, 'get', 'pod', '-n', self.namespace, job_pod, '-o', 'jsonpath={.status.phase}']
            result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=10)
            pod_status = result.stdout.strip()
            
            if pod_status not in ['Running', 'Succeeded']:
                logger.info(f"Pod {job_pod} status is {pod_status}, skipping pod fetch")
                return None, "", {'error': f'Pod status is {pod_status}'}
            
            # Copy result file from pod
            with tempfile.NamedTemporaryFile(suffix=f'.{target_format}', delete=False) as tmp:
                tmp_path = tmp.name
            
            try:
                source_file = f"{self.namespace}/{job_pod}:/results/results.{target_format}"
                cmd = [self.kubectl_cmd, 'cp', source_file, tmp_path]
                
                result = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=60)
                
                if result.returncode != 0:
                    logger.warning(f"kubectl cp failed: {result.stderr}")
                    return None, "", {'error': 'Failed to copy results from pod'}
                
                # Read the file
                with open(tmp_path, 'rb') as f:
                    data = f.read()
                
                # Cache locally
                try:
                    local_cache_dir = Path('/tmp/spark-results') / job_id
                    local_cache_dir.mkdir(parents=True, exist_ok=True)
                    local_cache_file = local_cache_dir / f'results.{target_format}'
                    with open(local_cache_file, 'wb') as f:
                        f.write(data)
                    logger.info(f"Cached results locally at {local_cache_file}")
                except Exception as e:
                    logger.warning(f"Failed to cache results locally: {e}")
                
                metadata = {
                    'job_id': job_id,
                    'source_path': source_file,
                    'source_format': target_format,
                    'size_bytes': len(data) if data else 0,
                    'retrieved_at': datetime.now().isoformat(),
                    'source': 'pod'
                }
                
                logger.info(f"Retrieved results for job {job_id} from pod {job_pod}")
                return data, target_format, metadata
                
            finally:
                try:
                    os.unlink(tmp_path)
                except:
                    pass
        
        except Exception as e:
            logger.error(f"Fetch from pod failed: {e}")
            return None, "", {'error': str(e)}


    def get_result_info(
        self,
        job_id: str,
        hdfs_results_path: str = "/user/results"
    ) -> Dict:
        """
        Get metadata about job results without downloading

        Args:
            job_id: Spark job identifier
            hdfs_results_path: Base HDFS path for results

        Returns:
            dict: Result metadata and file info
        """
        try:
            results_dir = f"{hdfs_results_path}/{job_id}"

            files = self._list_hdfs_files(results_dir)

            return {
                'status': 'success',
                'job_id': job_id,
                'results_path': results_dir,
                'files': files,
                'file_count': len(files),
                'total_size': sum(int(f.get('size', 0)) for f in files)
            }

        except Exception as e:
            logger.error(f"Get result info failed: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }

    def stream_result(
        self,
        job_id: str,
        hdfs_results_path: str = "/user/results",
        chunk_size: int = 8192
    ):
        """
        Stream result file in chunks (generator)

        Args:
            job_id: Spark job identifier
            hdfs_results_path: Base HDFS path for results
            chunk_size: Size of chunks to yield

        Yields:
            bytes: File chunks
        """
        try:
            results_dir = f"{hdfs_results_path}/{job_id}"
            files = self._list_hdfs_files(results_dir)

            if not files:
                return

            result_file = files[0]['path']

            # Stream from HDFS
            for chunk in self._stream_hdfs_file(result_file, chunk_size):
                yield chunk

        except Exception as e:
            logger.error(f"Stream result failed: {e}")

    def delete_results(self, job_id: str, hdfs_results_path: str = "/user/results") -> Tuple[bool, str]:
        """
        Delete results from HDFS

        Args:
            job_id: Spark job identifier
            hdfs_results_path: Base HDFS path for results

        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            results_dir = f"{hdfs_results_path}/{job_id}"

            cmd = f"hadoop fs -rm -r {results_dir}"
            success, output = self._exec_in_pod(cmd)

            if success:
                logger.info(f"Deleted results for job {job_id}")
                return True, f"Deleted {results_dir}"
            else:
                return False, f"Delete failed: {output}"

        except Exception as e:
            logger.error(f"Delete results failed: {e}")
            return False, str(e)

    # Private helper methods

    def _detect_format(self, filepath: str) -> str:
        """Detect file format from extension"""
        ext = Path(filepath).suffix.lower()

        format_map = {
            '.csv': 'csv',
            '.json': 'json',
            '.parquet': 'parquet',
            '.txt': 'text',
            '.tsv': 'tsv'
        }

        return format_map.get(ext, 'unknown')

    def _list_hdfs_files(self, hdfs_path: str) -> list:
        """List files in HDFS directory"""
        try:
            cmd = f"hadoop fs -ls {hdfs_path}"
            success, output = self._exec_in_pod(cmd)

            if not success:
                return []

            files = []
            for line in output.strip().split('\n')[1:]:  # Skip header
                if line.strip():
                    parts = line.split()
                    if len(parts) >= 8:
                        filepath = parts[-1]
                        size = parts[-4]
                        mod_time = f"{parts[-3]} {parts[-2]}"

                        files.append({
                            'path': filepath,
                            'name': Path(filepath).name,
                            'size': size,
                            'modified': mod_time
                        })

            return files

        except Exception as e:
            logger.error(f"List HDFS files failed: {e}")
            return []

    def _download_hdfs_file(self, hdfs_path: str) -> Optional[bytes]:
        """Download file from HDFS"""
        try:
            temp_file = self.temp_dir / Path(hdfs_path).name

            cmd = f"hadoop fs -get {hdfs_path} {temp_file}"
            success, output = self._exec_in_pod(cmd)

            if not success:
                logger.error(f"HDFS download failed: {output}")
                return None

            # Copy from container to local
            success, msg = self._copy_from_container(f"{temp_file}", str(temp_file))

            if success and Path(temp_file).exists():
                with open(temp_file, 'rb') as f:
                    data = f.read()
                Path(temp_file).unlink()  # Clean up
                return data

            return None

        except Exception as e:
            logger.error(f"Download failed: {e}")
            return None

    def _stream_hdfs_file(self, hdfs_path: str, chunk_size: int = 8192):
        """Stream file from HDFS"""
        try:
            # Simple approach: download entire file then stream
            data = self._download_hdfs_file(hdfs_path)

            if data:
                for i in range(0, len(data), chunk_size):
                    yield data[i:i+chunk_size]

        except Exception as e:
            logger.error(f"Stream failed: {e}")

    def _convert_format(self, data: bytes, source_format: str, target_format: str) -> bytes:
        """
        Convert between formats

        Supports:
        - CSV <-> JSON
        - CSV <-> TSV
        """
        try:
            if source_format == target_format:
                return data

            # Decode source
            if source_format in ['csv', 'tsv', 'text']:
                text = data.decode('utf-8')
            elif source_format == 'json':
                text = data.decode('utf-8')
            else:
                return data  # Cannot convert

            # Convert
            if source_format == 'csv' and target_format == 'json':
                return self._csv_to_json(text).encode('utf-8')
            elif source_format == 'json' and target_format == 'csv':
                return self._json_to_csv(text).encode('utf-8')
            elif source_format == 'csv' and target_format == 'tsv':
                return self._csv_to_tsv(text).encode('utf-8')
            elif source_format == 'tsv' and target_format == 'csv':
                return self._tsv_to_csv(text).encode('utf-8')
            else:
                return data

        except Exception as e:
            logger.error(f"Format conversion failed: {e}")
            raise

    def _csv_to_json(self, csv_text: str) -> str:
        """Convert CSV to JSON"""
        import io
        import csv as csv_module

        reader = csv_module.DictReader(io.StringIO(csv_text))
        records = list(reader)

        return json.dumps(records, indent=2)

    def _json_to_csv(self, json_text: str) -> str:
        """Convert JSON to CSV"""
        import io
        import csv as csv_module

        records = json.loads(json_text)

        if not records:
            return ""

        output = io.StringIO()
        writer = csv_module.DictWriter(output, fieldnames=records[0].keys())

        writer.writeheader()
        writer.writerows(records)

        return output.getvalue()

    def _csv_to_tsv(self, csv_text: str) -> str:
        """Convert CSV to TSV"""
        import io
        import csv as csv_module

        reader = csv_module.reader(io.StringIO(csv_text))
        output = io.StringIO()
        writer = csv_module.writer(output, delimiter='\t')

        writer.writerows(reader)

        return output.getvalue()

    def _tsv_to_csv(self, tsv_text: str) -> str:
        """Convert TSV to CSV"""
        import io
        import csv as csv_module

        reader = csv_module.reader(io.StringIO(tsv_text), delimiter='\t')
        output = io.StringIO()
        writer = csv_module.writer(output)

        writer.writerows(reader)

        return output.getvalue()

    def _copy_from_container(self, container_path: str, local_path: str) -> Tuple[bool, str]:
        """Copy file from container to local"""
        try:
            env = os.environ.copy()
            env['KUBECONFIG'] = self.kubeconfig

            cmd = [
                self.kubectl_cmd,
                'cp',
                f"{self.namespace}/{self.namenode_pod}:{container_path}",
                local_path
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

            return True, ""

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

            return success, output

        except Exception as e:
            logger.error(f"Execution failed: {e}")
            return False, str(e)

    def cleanup_temp_files(self) -> int:
        """Clean up temporary files"""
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
