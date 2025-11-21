#!/usr/bin/env python3
"""
Spark Jobs API - Phase 4.2
REST API endpoints for Spark job submission, monitoring, and result retrieval
"""

from flask import Blueprint, request, jsonify, send_file
import os
import logging
import io
from typing import Dict, Optional
from pathlib import Path
from datetime import datetime

# Import managers
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'managers'))

from spark_job_manager import SparkJobManager
from hdfs_upload_proxy import HDFSUploadProxy, HDFSUploadAPI
from result_download_manager import ResultDownloadManager

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Blueprint
spark_api = Blueprint('spark_api', __name__, url_prefix='/api/v1/spark')

# Initialize managers
KUBECONFIG = os.getenv('KUBECONFIG', '/var/www/portail-unified/.kube/config')
NAMESPACE = os.getenv('SPARK_NAMESPACE', 'big-data')
HDFS_NAMENODE = os.getenv('HDFS_NAMENODE', 'hdfs-namenode')
HDFS_PORT = int(os.getenv('HDFS_PORT', '8020'))

spark_manager = SparkJobManager(
    namespace=NAMESPACE,
    hdfs_namenode=HDFS_NAMENODE,
    hdfs_port=HDFS_PORT,
    kubeconfig=KUBECONFIG
)

# Get the actual NameNode pod name
def get_namenode_pod():
    """Get current NameNode pod name"""
    try:
        import subprocess
        env = os.environ.copy()
        env['KUBECONFIG'] = KUBECONFIG

        cmd = f"/usr/bin/kubectl get pods -n {NAMESPACE} -l app=hdfs-namenode -o jsonpath='{{.items[0].metadata.name}}'"
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, env=env, timeout=10)

        if result.returncode == 0:
            return result.stdout.strip().strip("'")
    except Exception as e:
        logger.error(f"Failed to get NameNode pod: {e}")

    return None

namenode_pod = get_namenode_pod()
hdfs_proxy = HDFSUploadProxy(
    namenode_pod=namenode_pod or "hdfs-namenode",
    namespace=NAMESPACE,
    kubeconfig=KUBECONFIG
)
hdfs_api = HDFSUploadAPI(hdfs_proxy)

# Initialize ResultDownloadManager
result_download_manager = ResultDownloadManager(
    namenode_pod=namenode_pod or "hdfs-namenode",
    namespace=NAMESPACE,
    kubeconfig=KUBECONFIG
)


# ============================================
# Health Check Endpoints
# ============================================

@spark_api.route('/health', methods=['GET'])
def health_check():
    """
    Check API and cluster health

    Returns:
        JSON: Health status
    """
    try:
        # Check if managers are initialized
        spark_ready = spark_manager is not None
        hdfs_ready = hdfs_proxy is not None

        return jsonify({
            'status': 'healthy' if (spark_ready and hdfs_ready) else 'degraded',
            'spark': 'ready' if spark_ready else 'not ready',
            'hdfs': 'ready' if hdfs_ready else 'not ready',
            'namespace': NAMESPACE
        }), 200
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# ============================================
# File Upload Endpoints
# ============================================

@spark_api.route('/upload', methods=['POST'])
def upload_file():
    """
    Upload a file to HDFS

    Query Parameters:
        job_id: Optional job identifier for organizing uploads
        destination: Optional custom HDFS path (default: /user/uploads)

    Returns:
        JSON: Upload response with HDFS path
    """
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'status': 'error', 'error': 'Empty filename'}), 400

        # Get parameters
        job_id = request.args.get('job_id')
        destination = request.args.get('destination', '/user/uploads')

        # Upload using API
        response = hdfs_api.handle_file_upload(file, destination, job_id)

        return jsonify(response), 200 if response['status'] == 'success' else 400

    except Exception as e:
        logger.error(f"File upload failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/files', methods=['GET'])
def list_files():
    """
    List files in HDFS directory

    Query Parameters:
        path: HDFS directory path (default: /user/uploads)

    Returns:
        JSON: List of files with metadata
    """
    try:
        path = request.args.get('path', '/user/uploads')

        response = hdfs_api.handle_directory_list(path)

        return jsonify(response), 200 if response['status'] == 'success' else 400

    except Exception as e:
        logger.error(f"List files failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/delete', methods=['DELETE'])
def delete_file():
    """
    Delete a file from HDFS

    Query Parameters:
        path: HDFS file path to delete

    Returns:
        JSON: Deletion status
    """
    try:
        path = request.args.get('path')

        if not path:
            return jsonify({'status': 'error', 'error': 'path parameter required'}), 400

        response = hdfs_api.handle_delete(path)

        return jsonify(response), 200 if response['status'] == 'success' else 400

    except Exception as e:
        logger.error(f"Delete failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# ============================================
# Job Submission Endpoints
# ============================================

@spark_api.route('/jobs/wordcount', methods=['POST'])
def submit_wordcount_job():
    """
    Submit a WordCount Spark job

    Request JSON:
        {
            "input_file": "/user/uploads/input.txt",
            "job_name": "My WordCount Job",
            "output_format": "csv"  // csv, json, parquet
        }

    Returns:
        JSON: Job submission response with job_id
    """
    try:
        data = request.get_json()

        if not data or 'input_file' not in data:
            return jsonify({'status': 'error', 'error': 'input_file required'}), 400

        input_file = data['input_file']
        job_name = data.get('job_name')
        output_format = data.get('output_format', 'csv')

        response = spark_manager.submit_wordcount_job(
            input_file=input_file,
            job_name=job_name,
            output_format=output_format
        )

        status_code = 200 if response['status'] == 'success' else 400
        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"WordCount submission failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/jobs/etl', methods=['POST'])
def submit_etl_job():
    """
    Submit an ETL Spark job

    Request JSON:
        {
            "input_file": "/user/uploads/input.csv",
            "transformations": {
                "filter": {"column": "age", "operator": ">", "value": 18},
                "select": ["id", "name", "email"],
                "rename": {"old_col": "new_col"}
            },
            "job_name": "My ETL Job",
            "output_format": "parquet"
        }

    Returns:
        JSON: Job submission response with job_id
    """
    try:
        data = request.get_json()

        if not data or 'input_file' not in data:
            return jsonify({'status': 'error', 'error': 'input_file required'}), 400

        input_file = data['input_file']
        transformations = data.get('transformations', {})
        job_name = data.get('job_name')
        output_format = data.get('output_format', 'parquet')

        response = spark_manager.submit_etl_job(
            input_file=input_file,
            transformations=transformations,
            job_name=job_name,
            output_format=output_format
        )

        status_code = 200 if response['status'] == 'success' else 400
        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"ETL submission failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/jobs/analysis', methods=['POST'])
def submit_analysis_job():
    """
    Submit a Data Analysis Spark job

    Request JSON:
        {
            "input_file": "/user/uploads/data.csv",
            "analysis_type": "descriptive",  // descriptive, correlation, clustering
            "parameters": {
                "columns": ["age", "income", "score"],
                "percentiles": [25, 50, 75]
            },
            "job_name": "My Analysis Job",
            "output_format": "json"
        }

    Returns:
        JSON: Job submission response with job_id
    """
    try:
        data = request.get_json()

        if not data or 'input_file' not in data or 'analysis_type' not in data:
            return jsonify({'status': 'error', 'error': 'input_file and analysis_type required'}), 400

        input_file = data['input_file']
        analysis_type = data['analysis_type']
        parameters = data.get('parameters', {})
        job_name = data.get('job_name')
        output_format = data.get('output_format', 'json')

        response = spark_manager.submit_analysis_job(
            input_file=input_file,
            analysis_type=analysis_type,
            parameters=parameters,
            job_name=job_name,
            output_format=output_format
        )

        status_code = 200 if response['status'] == 'success' else 400
        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"Analysis submission failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# ============================================
# Job Monitoring Endpoints
# ============================================

@spark_api.route('/jobs/<job_id>', methods=['GET'])
def get_job_status(job_id):
    """
    Get status of a Spark job

    Path Parameters:
        job_id: Unique job identifier

    Returns:
        JSON: Job status information
    """
    try:
        response = spark_manager.get_job_status(job_id)

        status_code = 200 if response.get('status') != 'unknown' else 404
        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"Get job status failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/jobs/<job_id>/logs', methods=['GET'])
def get_job_logs(job_id):
    """
    Get logs from a Spark job

    Path Parameters:
        job_id: Unique job identifier

    Query Parameters:
        tail: Number of log lines (default: 100)

    Returns:
        Plain text: Job logs
    """
    try:
        tail = request.args.get('tail', 100, type=int)

        logs = spark_manager.get_job_logs(job_id, tail_lines=tail)

        return logs, 200

    except Exception as e:
        logger.error(f"Get logs failed: {e}")
        return f"Error retrieving logs: {e}", 500


@spark_api.route('/jobs', methods=['GET'])
def list_jobs():
    """
    List all Spark jobs

    Query Parameters:
        status: Filter by status (optional)

    Returns:
        JSON: List of jobs
    """
    try:
        status = request.args.get('status')

        jobs = spark_manager.list_jobs(status=status)

        return jsonify({
            'status': 'success',
            'jobs': jobs,
            'count': len(jobs)
        }), 200

    except Exception as e:
        logger.error(f"List jobs failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/jobs/<job_id>', methods=['DELETE'])
def cancel_job(job_id):
    """
    Cancel a running Spark job

    Path Parameters:
        job_id: Unique job identifier

    Returns:
        JSON: Cancellation status
    """
    try:
        response = spark_manager.cancel_job(job_id)

        status_code = 200 if response['status'] == 'success' else 400
        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"Cancel job failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# ============================================
# Results Endpoints
# ============================================

@spark_api.route('/results/<job_id>', methods=['GET'])
def get_job_results(job_id):
    """
    Get results from a completed Spark job

    Path Parameters:
        job_id: Unique job identifier

    Query Parameters:
        format: Output format (csv, json, parquet) - auto-detected if not specified
        download: Download as file if true

    Returns:
        JSON or file: Job results
    """
    try:
        output_format = request.args.get('format')
        download = request.args.get('download', 'false').lower() == 'true'

        # First, try to extract results from pod if they haven't been extracted yet
        local_results_dir = Path("/tmp/spark-results") / job_id
        if not local_results_dir.exists() or not list(local_results_dir.glob('results.*')):
            # Attempt to extract from pod
            spark_manager.extract_and_store_results(job_id)

        # Try to get from local storage using ResultDownloadManager
        data, detected_format, metadata = result_download_manager.get_result(
            job_id,
            target_format=output_format
        )

        if data is None:
            return jsonify({
                'status': 'error',
                'error': metadata.get('error', f'No results found for job {job_id}')
            }), 404

        # Return data
        if download:
            filename = f"{job_id}_results.{detected_format}"
            return send_file(
                io.BytesIO(data),
                mimetype=f'text/{detected_format}' if detected_format in ['csv', 'json'] else 'application/octet-stream',
                as_attachment=True,
                download_name=filename
            )
        else:
            # Return as JSON response
            return jsonify({
                'status': 'success',
                'job_id': job_id,
                'format': detected_format,
                'metadata': metadata,
                'size_bytes': len(data),
                'preview': data.decode('utf-8', errors='replace')[:1000] if data else ''
            })

    except Exception as e:
        logger.error(f"Get results failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/results/<job_id>/store-hdfs', methods=['POST'])
def store_results_to_hdfs(job_id):
    """
    Store job results to HDFS for persistent retrieval

    Path Parameters:
        job_id: Unique job identifier

    Returns:
        JSON: Storage status
    """
    try:
        # First extract results from pod if not already extracted
        logger.info(f"Storing results for job {job_id} to HDFS...")
        local_results_dir = Path(f"/tmp/spark-results/{job_id}")

        if not local_results_dir.exists() or not list(local_results_dir.glob('results.*')) and not list(local_results_dir.glob('*/results.*')):
            logger.info(f"Extracting results from pod for job {job_id}...")
            spark_manager.extract_and_store_results(job_id)

        # Now store to HDFS
        response = spark_manager.store_results_to_hdfs(job_id)

        status_code = 200 if response['status'] == 'success' else 400
        return jsonify(response), status_code

    except Exception as e:
        logger.error(f"Store results to HDFS failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/results/<job_id>/hdfs-list', methods=['GET'])
def list_results_in_hdfs(job_id):
    """
    List results stored in HDFS for a job

    Path Parameters:
        job_id: Unique job identifier

    Returns:
        JSON: List of files in HDFS results directory
    """
    try:
        import requests

        # Query WebHDFS to list results directory
        hdfs_path = f"/user/results/{job_id}"
        # Use WebHDFS namenode - either from env var or default IP
        webhdfs_namenode = os.getenv('WEBHDFS_NAMENODE', '192.168.10.229')
        webhdfs_url = f"http://{webhdfs_namenode}:50070/webhdfs/v1{hdfs_path}?op=LISTSTATUS&user.name=hadoop"

        response = requests.get(webhdfs_url, timeout=10)

        if response.status_code == 200:
            data = response.json()
            file_statuses = data.get('FileStatuses', {}).get('FileStatus', [])

            return jsonify({
                'status': 'success',
                'job_id': job_id,
                'hdfs_path': hdfs_path,
                'file_count': len(file_statuses),
                'files': [
                    {
                        'name': f['pathSuffix'],
                        'size': f['length'],
                        'type': f['type'],
                        'modified': f['modificationTime']
                    }
                    for f in file_statuses
                ]
            }), 200
        elif response.status_code == 404:
            return jsonify({
                'status': 'not_found',
                'job_id': job_id,
                'hdfs_path': hdfs_path,
                'message': f'No results found in HDFS for job {job_id}'
            }), 404
        else:
            return jsonify({
                'status': 'error',
                'error': f'WebHDFS request failed with status {response.status_code}'
            }), 500

    except Exception as e:
        logger.error(f"List HDFS results failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# ============================================
# Cleanup and Maintenance Endpoints
# ============================================

@spark_api.route('/cleanup', methods=['POST'])
def cleanup_expired_jobs():
    """
    Trigger cleanup of expired jobs

    Returns:
        JSON: Cleanup statistics
    """
    try:
        response = spark_manager.cleanup_expired_jobs()

        return jsonify(response), 200

    except Exception as e:
        logger.error(f"Cleanup failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


@spark_api.route('/cluster/status', methods=['GET'])
def cluster_status():
    """
    Get cluster status information

    Returns:
        JSON: Cluster status (HDFS, Spark, capacity, usage, etc.)
    """
    try:
        # Get real cluster statistics from HDFS
        cluster_stats = hdfs_proxy.get_cluster_stats()

        return jsonify({
            'status': cluster_stats.get('status', 'healthy'),
            'hdfs': 'operational' if cluster_stats.get('status') == 'healthy' else 'degraded',
            'namespace': NAMESPACE,
            'hdfs_namenode': HDFS_NAMENODE,
            'hdfs_port': HDFS_PORT,
            'total_capacity': cluster_stats.get('total_capacity', 0),
            'used_storage': cluster_stats.get('used_storage', 0),
            'available_storage': cluster_stats.get('available_storage', 0),
            'datanode_count': cluster_stats.get('datanode_count', 0)
        }), 200

    except Exception as e:
        logger.error(f"Cluster status check failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# ============================================
# Static File Deployment
# ============================================

@spark_api.route('/deploy/static', methods=['POST'])
def deploy_static():
    """
    Deploy static files (dashboards, scripts, etc.)

    Query Parameters:
        path: Target path relative to static/ directory

    Returns:
        JSON: Deployment status with file info
    """
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'status': 'error', 'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({'status': 'error', 'error': 'Empty filename'}), 400

        # Get target path
        target_path = request.args.get('path', '')
        if not target_path:
            return jsonify({'status': 'error', 'error': 'path parameter required'}), 400

        # Security: prevent directory traversal
        if '..' in target_path or target_path.startswith('/'):
            return jsonify({'status': 'error', 'error': 'Invalid path'}), 400

        # Determine static directory
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        static_dir = os.path.join(base_dir, 'static')

        # Construct full path
        full_path = os.path.join(static_dir, target_path)

        # Create directories if needed
        os.makedirs(os.path.dirname(full_path), exist_ok=True)

        # Save file
        file.save(full_path)

        file_size = os.path.getsize(full_path)

        logger.info(f"Deployed static file: {target_path} ({file_size} bytes)")

        return jsonify({
            'status': 'success',
            'message': f'File deployed successfully',
            'path': target_path,
            'full_path': full_path,
            'size': file_size,
            'timestamp': datetime.now().isoformat()
        }), 200

    except Exception as e:
        logger.error(f"Static file deployment failed: {e}")
        return jsonify({'status': 'error', 'error': str(e)}), 500


# Export blueprint
__all__ = ['spark_api']
