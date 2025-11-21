#!/usr/bin/env python3
"""
Deploy bigdata-dashboard.js to server via Flask endpoint
"""
import requests
import sys
from pathlib import Path

def deploy_file(local_path, target_path, api_url="http://192.168.10.25"):
    """Deploy file via Flask API"""
    try:
        # Verify local file exists
        file_path = Path(local_path)
        if not file_path.exists():
            print(f"ERROR: File not found: {local_path}")
            return False

        print(f"Deploying {file_path.name}...")
        print(f"  Source: {local_path}")
        print(f"  Target: {target_path}")

        # Read file
        with open(file_path, 'rb') as f:
            files = {'file': f}
            params = {'path': target_path}
            url = f"{api_url}/api/admin/deploy-static"

            print(f"  Endpoint: {url}")
            print(f"  Size: {file_path.stat().st_size} bytes")

            # Send request
            response = requests.post(url, files=files, params=params, timeout=30)

            if response.status_code == 200:
                result = response.json()
                print(f"\n✓ SUCCESS: {result['message']}")
                print(f"  Path: {result['path']}")
                print(f"  Size: {result['size']} bytes")
                return True
            else:
                print(f"\n✗ FAILED: HTTP {response.status_code}")
                try:
                    error = response.json()
                    print(f"  Error: {error.get('error', error)}")
                except:
                    print(f"  Response: {response.text[:200]}")
                return False

    except requests.exceptions.ConnectionError:
        print(f"ERROR: Cannot connect to {api_url}")
        print("  Check if the server is running and accessible")
        return False
    except Exception as e:
        print(f"ERROR: {e}")
        return False

if __name__ == '__main__':
    local_file = r"d:\Documents\devs\Openstack\poc-bits\portail\static\js\bigdata-dashboard.js"
    remote_path = "js/bigdata-dashboard.js"
    api_url = "http://192.168.10.25"

    print("=" * 60)
    print("BigData Dashboard Deployment")
    print("=" * 60)

    success = deploy_file(local_file, remote_path, api_url)

    print("\n" + "=" * 60)
    if success:
        print("Deployment completed successfully!")
        print("\nNext steps:")
        print("  1. Restart the Flask application (if needed)")
        print("  2. Open http://192.168.10.25/bigdata/")
        print("  3. Refresh the page (Ctrl+F5 to clear cache)")
        print("  4. Test the View Logs functionality")
        sys.exit(0)
    else:
        print("Deployment failed. Please check the errors above.")
        sys.exit(1)
