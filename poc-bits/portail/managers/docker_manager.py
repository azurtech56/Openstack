#!/usr/bin/env python3
"""
Docker Manager Module - Phase 2
Manages Docker container operations on standalone Docker hosts
"""

import subprocess
import json
import logging
from typing import Tuple, Dict, List

class DockerManager:
    """
    Manages Docker operations via CLI interface
    Supports both local and remote (SSH) docker operations
    """

    def __init__(self, openstack_cmd: str = '/usr/bin/openstack'):
        self.openstack_cmd = openstack_cmd
        self.logger = logging.getLogger(__name__)
        self.timeout = 30

    def run_container(self, host: str, container_name: str, image: str,
                     ports: str = None, volumes: str = None,
                     env_vars: Dict = None) -> Tuple[bool, str, str]:
        """
        Deploy a Docker container on a host (SAFE: Uses subprocess list format to prevent shell injection)

        Args:
            host: SSH host or 'local'
            container_name: Name of container
            image: Docker image name
            ports: Port mappings (e.g., "8080:80")
            volumes: Volume mappings (e.g., "/data:/app/data")
            env_vars: Environment variables dict

        Returns:
            Tuple[success, message, container_id]
        """
        try:
            import shlex

            # Build command as list (safer than string concatenation)
            docker_cmd = ['docker', 'run', '-d', '--name', container_name]

            if ports:
                for port in ports.split(','):
                    docker_cmd.extend(['-p', port.strip()])

            if volumes:
                for volume in volumes.split(','):
                    docker_cmd.extend(['-v', volume.strip()])

            if env_vars:
                for key, value in env_vars.items():
                    docker_cmd.extend(['-e', f'{key}={value}'])

            docker_cmd.append(image)

            # Execute command
            if host == 'local':
                # Run locally without shell - SAFE
                result = subprocess.run(docker_cmd, capture_output=True,
                                      text=True, timeout=self.timeout)
            else:
                # Run remotely via SSH without shell - SAFE
                ssh_cmd = ['ssh', host] + docker_cmd
                result = subprocess.run(ssh_cmd, capture_output=True,
                                      text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, ""

            container_id = result.stdout.strip()
            return True, "Container deployed successfully", container_id

        except Exception as e:
            self.logger.error(f"Container deployment error: {str(e)}")
            return False, str(e), ""

    def list_containers(self, host: str = 'local', all_containers: bool = False) -> Tuple[bool, str, List[Dict]]:
        """
        List Docker containers

        Args:
            host: SSH host or 'local'
            all_containers: Include stopped containers

        Returns:
            Tuple[success, message, containers_list]
        """
        try:
            cmd = "docker ps"
            if all_containers:
                cmd += " -a"
            cmd += " --format json"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, []

            containers = json.loads(result.stdout) if result.stdout else []
            return True, "Containers listed successfully", containers

        except Exception as e:
            self.logger.error(f"Container listing error: {str(e)}")
            return False, str(e), []

    def get_container_info(self, host: str, container_id: str) -> Tuple[bool, str, Dict]:
        """
        Get detailed container information

        Args:
            host: SSH host or 'local'
            container_id: Container ID or name

        Returns:
            Tuple[success, message, container_info]
        """
        try:
            cmd = f"docker inspect {container_id}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, {}

            info = json.loads(result.stdout)[0] if result.stdout else {}
            return True, "Container info retrieved", info

        except Exception as e:
            self.logger.error(f"Container info error: {str(e)}")
            return False, str(e), {}

    def get_logs(self, host: str, container_id: str, tail: int = 100) -> Tuple[bool, str, str]:
        """
        Get container logs

        Args:
            host: SSH host or 'local'
            container_id: Container ID or name
            tail: Number of lines to return

        Returns:
            Tuple[success, message, logs]
        """
        try:
            cmd = f"docker logs --tail {tail} {container_id}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, ""

            return True, "Logs retrieved", result.stdout

        except Exception as e:
            self.logger.error(f"Logs retrieval error: {str(e)}")
            return False, str(e), ""

    def stop_container(self, host: str, container_id: str, timeout: int = 10) -> Tuple[bool, str]:
        """
        Stop a container gracefully

        Args:
            host: SSH host or 'local'
            container_id: Container ID or name
            timeout: Seconds to wait before killing

        Returns:
            Tuple[success, message]
        """
        try:
            cmd = f"docker stop --time {timeout} {container_id}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr

            return True, "Container stopped successfully"

        except Exception as e:
            self.logger.error(f"Container stop error: {str(e)}")
            return False, str(e)

    def delete_container(self, host: str, container_id: str, force: bool = False) -> Tuple[bool, str]:
        """
        Delete a container

        Args:
            host: SSH host or 'local'
            container_id: Container ID or name
            force: Force removal

        Returns:
            Tuple[success, message]
        """
        try:
            cmd = f"docker rm"
            if force:
                cmd += " -f"
            cmd += f" {container_id}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr

            return True, "Container deleted successfully"

        except Exception as e:
            self.logger.error(f"Container deletion error: {str(e)}")
            return False, str(e)

    def restart_container(self, host: str, container_id: str) -> Tuple[bool, str]:
        """
        Restart a container

        Args:
            host: SSH host or 'local'
            container_id: Container ID or name

        Returns:
            Tuple[success, message]
        """
        try:
            cmd = f"docker restart {container_id}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr

            return True, "Container restarted successfully"

        except Exception as e:
            self.logger.error(f"Container restart error: {str(e)}")
            return False, str(e)

    def get_stats(self, host: str, container_id: str) -> Tuple[bool, str, Dict]:
        """
        Get container statistics (CPU, memory, network)

        Args:
            host: SSH host or 'local'
            container_id: Container ID or name

        Returns:
            Tuple[success, message, stats_dict]
        """
        try:
            cmd = f"docker stats --no-stream --format json {container_id}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, {}

            stats = json.loads(result.stdout) if result.stdout else {}
            return True, "Stats retrieved", stats

        except Exception as e:
            self.logger.error(f"Stats retrieval error: {str(e)}")
            return False, str(e), {}

    def pull_image(self, host: str, image: str) -> Tuple[bool, str]:
        """
        Pull a Docker image from registry

        Args:
            host: SSH host or 'local'
            image: Image name (e.g., "nginx:latest")

        Returns:
            Tuple[success, message]
        """
        try:
            cmd = f"docker pull {image}"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=300)

            if result.returncode != 0:
                return False, result.stderr

            return True, f"Image {image} pulled successfully"

        except Exception as e:
            self.logger.error(f"Image pull error: {str(e)}")
            return False, str(e)

    def list_images(self, host: str = 'local') -> Tuple[bool, str, List[Dict]]:
        """
        List available Docker images

        Args:
            host: SSH host or 'local'

        Returns:
            Tuple[success, message, images_list]
        """
        try:
            cmd = "docker images --format json"

            if host != 'local':
                cmd = f"ssh {host} '{cmd}'"

            result = subprocess.run(cmd, shell=True, capture_output=True,
                                  text=True, timeout=self.timeout)

            if result.returncode != 0:
                return False, result.stderr, []

            images = json.loads(result.stdout) if result.stdout else []
            return True, "Images listed successfully", images

        except Exception as e:
            self.logger.error(f"Images listing error: {str(e)}")
            return False, str(e), []
