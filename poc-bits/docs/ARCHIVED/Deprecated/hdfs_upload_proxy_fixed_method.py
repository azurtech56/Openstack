    def _upload_via_webhdfs(self, data: bytes, hdfs_path: str) -> Tuple[bool, str]:
        """Upload file data to HDFS using WebHDFS REST API via NameNode"""
        try:
            import requests
            import re

            webhdfs_path = f"/webhdfs/v1{hdfs_path}"
            url = f"{self.webhdfs_url}{webhdfs_path}"

            # Build URL with parameters
            params = {
                'op': 'CREATE',
                'overwrite': 'true',
                'user.name': self.webhdfs_user
            }

            query_string = '&'.join([f"{k}={v}" for k, v in params.items()])
            full_url = f"{url}?{query_string}"

            logger.debug(f"WebHDFS: Upload attempt to {hdfs_path}")

            # Create session without following redirects
            session = requests.Session()
            session.trust_env = False

            # Step 1: Send to NameNode (don't follow 307 redirect automatically)
            logger.debug(f"WebHDFS: Step 1 - Initial PUT to NameNode")
            response1 = session.put(
                full_url,
                data=data,
                headers={'Content-Type': 'application/octet-stream'},
                allow_redirects=False,
                timeout=30
            )

            logger.debug(f"WebHDFS: NameNode HTTP {response1.status_code}")

            # Step 2: Handle redirect
            if response1.status_code == 307 and 'Location' in response1.headers:
                location = response1.headers['Location']
                logger.debug(f"WebHDFS: Got 307 redirect to DataNode")

                # Transform: http://hdfs-datanode-xxxxx:9864 -> http://192.168.10.222:9864
                fixed_url = re.sub(
                    r'http://hdfs-datanode[^:]*:9864',
                    'http://192.168.10.222:9864',
                    location
                )

                logger.debug(f"WebHDFS: Step 2 - Retrying via DataNode LoadBalancer")
                response2 = session.put(
                    fixed_url,
                    data=data,
                    headers={'Content-Type': 'application/octet-stream'},
                    allow_redirects=False,
                    timeout=60
                )

                logger.debug(f"WebHDFS: DataNode HTTP {response2.status_code}")

                if response2.status_code in [200, 201, 204]:
                    logger.info(f"WebHDFS: Successfully uploaded to {hdfs_path}")
                    return True, f"Successfully uploaded to {hdfs_path}"
                else:
                    logger.error(f"WebHDFS: DataNode upload failed HTTP {response2.status_code}")
                    return False, f"WebHDFS upload failed: HTTP {response2.status_code}"

            elif response1.status_code in [200, 201, 204]:
                logger.info(f"WebHDFS: Successfully uploaded to {hdfs_path}")
                return True, f"Successfully uploaded to {hdfs_path}"
            else:
                logger.error(f"WebHDFS: NameNode upload failed HTTP {response1.status_code}")
                return False, f"WebHDFS upload failed: HTTP {response1.status_code}"

        except Exception as e:
            logger.error(f"WebHDFS upload error: {e}")
            return False, str(e)
