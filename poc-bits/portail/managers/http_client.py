#!/usr/bin/env python3
"""
Optimized HTTP Client with Connection Pooling and Retry Logic
Replaces redundant requests throughout the codebase
"""

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)


class OptimizedHTTPClient:
    """
    HTTP client with:
    - Connection pooling
    - Automatic retry with exponential backoff
    - Timeout management
    - Error handling
    """

    def __init__(
        self,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
        pool_connections: int = 10,
        pool_maxsize: int = 10
    ):
        """Initialize HTTP client with pooling and retry strategy"""
        self.timeout = timeout
        self.session = requests.Session()

        # Configure retry strategy
        retry_strategy = Retry(
            total=max_retries,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=['GET', 'POST', 'PUT', 'DELETE', 'HEAD', 'OPTIONS'],
            backoff_factor=backoff_factor
        )

        # Mount adapter with pooling and retry
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=pool_connections,
            pool_maxsize=pool_maxsize
        )
        self.session.mount('http://', adapter)
        self.session.mount('https://', adapter)

    def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> requests.Response:
        """GET request with timeout"""
        kwargs.setdefault('timeout', self.timeout)
        try:
            response = self.session.get(url, params=params, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"GET {url} failed: {e}")
            raise

    def post(
        self,
        url: str,
        data: Optional[Dict] = None,
        json: Optional[Dict] = None,
        **kwargs
    ) -> requests.Response:
        """POST request with timeout"""
        kwargs.setdefault('timeout', self.timeout)
        try:
            response = self.session.post(url, data=data, json=json, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"POST {url} failed: {e}")
            raise

    def put(
        self,
        url: str,
        data: Optional[Dict] = None,
        **kwargs
    ) -> requests.Response:
        """PUT request with timeout"""
        kwargs.setdefault('timeout', self.timeout)
        try:
            response = self.session.put(url, data=data, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"PUT {url} failed: {e}")
            raise

    def delete(self, url: str, **kwargs) -> requests.Response:
        """DELETE request with timeout"""
        kwargs.setdefault('timeout', self.timeout)
        try:
            response = self.session.delete(url, **kwargs)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"DELETE {url} failed: {e}")
            raise

    def close(self):
        """Close session and release connections"""
        self.session.close()

    def __enter__(self):
        """Context manager entry"""
        return self

    def __exit__(self, *args):
        """Context manager exit"""
        self.close()


class HTTPClientPool:
    """Pool of HTTP clients for different services"""

    _instances = {}

    @classmethod
    def get_client(cls, name: str = 'default', **kwargs) -> OptimizedHTTPClient:
        """Get or create named HTTP client"""
        if name not in cls._instances:
            cls._instances[name] = OptimizedHTTPClient(**kwargs)
        return cls._instances[name]

    @classmethod
    def close_all(cls):
        """Close all client connections"""
        for client in cls._instances.values():
            client.close()
        cls._instances.clear()
