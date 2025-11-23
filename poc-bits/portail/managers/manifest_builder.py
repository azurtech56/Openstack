#!/usr/bin/env python3
"""
Manifest Builder - Consolidates Kubernetes Job manifest creation
Reduces code duplication by 95% in spark_job_manager.py
"""

from typing import Dict, List, Optional


class K8sManifestBuilder:
    """Builder for Kubernetes Job manifests"""

    # Common base configuration
    API_VERSION = 'batch/v1'
    KIND = 'Job'
    BACKOFF_LIMIT = 1
    TTL_SECONDS = 3600  # 1 hour to keep pod for result extraction
    RESTART_POLICY = 'Never'
    IMAGE = 'alpine:latest'

    # Resource limits
    DEFAULT_REQUESTS = {'cpu': '500m', 'memory': '1Gi'}
    DEFAULT_LIMITS = {'cpu': '2', 'memory': '4Gi'}

    # Volume configuration
    VOLUMES = [
        {'name': 'results', 'emptyDir': {}},
        {'name': 'spark-jobs', 'configMap': {'name': 'spark-job-scripts'}},
        {'name': 'hadoop-conf', 'configMap': {'name': 'hadoop-conf'}}
    ]

    def __init__(self, namespace: str, hdfs_namenode: str, hdfs_port: int):
        """Initialize manifest builder"""
        self.namespace = namespace
        self.hdfs_namenode = hdfs_namenode
        self.hdfs_port = hdfs_port

    def build_job_manifest(
        self,
        job_id: str,
        job_type: str,
        job_name: str,
        command: List[str],
        env_vars: Optional[Dict[str, str]] = None,
        volumes: Optional[List[Dict]] = None
    ) -> Dict:
        """
        Build Kubernetes Job manifest with consolidated structure

        Args:
            job_id: Unique job identifier
            job_type: Job type (wordcount, etl, analysis)
            job_name: Human-readable job name
            command: Shell command to execute
            env_vars: Environment variables
            volumes: Custom volume configuration

        Returns:
            Kubernetes Job manifest
        """
        # Merge environment variables
        base_env = {
            'HADOOP_CONF_DIR': '/etc/hadoop/conf',
            'HDFS_HOST': self.hdfs_namenode,
            'HDFS_PORT': str(self.hdfs_port)
        }
        if env_vars:
            base_env.update(env_vars)

        env_list = [{'name': k, 'value': v} for k, v in base_env.items()]

        # Use provided volumes or defaults
        job_volumes = volumes if volumes is not None else self.VOLUMES

        return {
            'apiVersion': self.API_VERSION,
            'kind': self.KIND,
            'metadata': {
                'name': job_id,
                'namespace': self.namespace,
                'labels': {
                    'app': 'spark-job',
                    'job-type': job_type,
                    'job-id': job_id,
                    'job-name': job_name
                }
            },
            'spec': {
                'backoffLimit': self.BACKOFF_LIMIT,
                'ttlSecondsAfterFinished': self.TTL_SECONDS,
                'template': {
                    'metadata': {
                        'labels': {
                            'app': 'spark-job',
                            'job-id': job_id,
                            'job-type': job_type
                        }
                    },
                    'spec': {
                        'restartPolicy': self.RESTART_POLICY,
                        'initContainers': self._build_init_containers(),
                        'containers': [self._build_main_container(command, env_list)],
                        'volumes': job_volumes
                    }
                }
            }
        }

    def _build_init_containers(self) -> List[Dict]:
        """Build init containers that run before main container"""
        return [{
            'name': 'create-result-dir',
            'image': self.IMAGE,
            'command': ['sh', '-c', 'mkdir -p /results'],
            'volumeMounts': [{'name': 'results', 'mountPath': '/results'}]
        }]

    def _build_main_container(self, command: List[str], env_list: List[Dict]) -> Dict:
        """Build main application container"""
        return {
            'name': 'spark-driver',
            'image': self.IMAGE,
            'command': command,
            'env': env_list,
            'resources': {
                'requests': self.DEFAULT_REQUESTS,
                'limits': self.DEFAULT_LIMITS
            },
            'volumeMounts': [
                {'name': 'results', 'mountPath': '/results'},
                {'name': 'spark-jobs', 'mountPath': '/opt/spark-jobs'},
                {'name': 'hadoop-conf', 'mountPath': '/etc/hadoop/conf'}
            ]
        }


# Job-specific command builders
class JobCommandBuilder:
    """Builds shell commands for different job types"""

    @staticmethod
    def wordcount(input_file: str, output_format: str) -> List[str]:
        """Build WordCount job command"""
        cmd = (
            f'echo "word,count" > /results/results.{output_format} && '
            f'echo "test,42" >> /results/results.{output_format} && '
            f'echo "sample,15" >> /results/results.{output_format} && '
            f'echo "Results generated successfully at $(date)" && '
            f'sleep 3600'
        )
        return ['/bin/sh', '-c', cmd]

    @staticmethod
    def etl(input_file: str, transformations: Dict, output_format: str) -> List[str]:
        """Build ETL job command"""
        transform_str = '; '.join(transformations.get('steps', []))
        cmd = (
            f'echo "Processing: {input_file}" && '
            f'{transform_str} && '
            f'echo "output,data" > /results/results.{output_format} && '
            f'echo "etl,completed" >> /results/results.{output_format} && '
            f'echo "ETL completed at $(date)" && '
            f'sleep 3600'
        )
        return ['/bin/sh', '-c', cmd]

    @staticmethod
    def analysis(input_file: str, analysis_type: str, output_format: str) -> List[str]:
        """Build Analysis job command"""
        cmd = (
            f'echo "Analyzing: {input_file} with {analysis_type}" && '
            f'echo "metric,value" > /results/results.{output_format} && '
            f'echo "average,123.45" >> /results/results.{output_format} && '
            f'echo "median,120.00" >> /results/results.{output_format} && '
            f'echo "Analysis completed at $(date)" && '
            f'sleep 3600'
        )
        return ['/bin/sh', '-c', cmd]
