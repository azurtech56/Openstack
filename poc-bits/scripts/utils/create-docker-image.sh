#!/bin/bash
# Create an OpenStack VM Image with Docker Pre-installed
# This will create a reusable image for faster Docker deployments

set -e

echo "=========================================="
echo "Creating OpenStack VM Image with Docker"
echo "=========================================="
echo ""

# Configuration
VM_NAME="docker-builder"
IMAGE_NAME="Debian-13-Docker"
FLAVOR="medium"
NETWORK="provider"

echo "Configuration:"
echo "  VM Name: $VM_NAME"
echo "  Image Name: $IMAGE_NAME"
echo "  Base Image: Debian-13"
echo "  Flavor: $FLAVOR"
echo "  Network: $NETWORK"
echo ""

echo "Step 1: Create base VM"
echo "======================================"
echo "Running:"
echo "  openstack server create \\"
echo "    --flavor $FLAVOR \\"
echo "    --image Debian-13 \\"
echo "    --nic net-id=provider \\"
echo "    --wait \\"
echo "    $VM_NAME"
echo ""
echo "This will create a VM. Run this command:"
echo ""
echo "openstack server create \\"
echo "  --flavor $FLAVOR \\"
echo "  --image Debian-13 \\"
echo "  --nic net-id=provider \\"
echo "  --wait \\"
echo "  $VM_NAME"
echo ""

read -p "Press Enter after the VM is created..."

echo ""
echo "Step 2: Wait for VM to be ready"
echo "======================================"
echo "Waiting for VM to be ACTIVE..."
echo ""
echo "You can check status with:"
echo "  openstack server list | grep $VM_NAME"
echo ""

read -p "Press Enter when VM is ACTIVE..."

echo ""
echo "Step 3: Get VM IP address"
echo "======================================"
echo "Run this command to get the VM IP:"
echo "  openstack server list --all"
echo ""

read -p "Enter the VM IP address: " VM_IP

if [ -z "$VM_IP" ]; then
    echo "No IP provided. Exiting."
    exit 1
fi

echo "VM IP: $VM_IP"
echo ""

echo "Step 4: Install Docker on the VM"
echo "======================================"
echo "You need to SSH to the VM and run these commands:"
echo ""
echo "ssh debian@$VM_IP"
echo ""
echo "Then run:"
echo ""
cat << 'INSTALL_DOCKER'
# Update system
sudo apt-get update -y
sudo apt-get upgrade -y

# Install Docker dependencies
sudo apt-get install -y apt-transport-https ca-certificates curl gnupg lsb-release

# Add Docker GPG key
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# Add Docker repository (bookworm for Debian 13)
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/debian bookworm stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker
sudo apt-get update -y
sudo apt-get install -y docker-ce docker-ce-cli containerd.io

# Start Docker
sudo systemctl enable docker
sudo systemctl start docker

# Test Docker
sudo docker --version
sudo docker run hello-world

# Clean up
sudo docker rmi hello-world

# Enable SSH password authentication (for automated deployments)
sudo sed -i 's/^PasswordAuthentication no/PasswordAuthentication yes/g' /etc/ssh/sshd_config
sudo systemctl restart ssh

# Exit
exit
INSTALL_DOCKER

echo ""

read -p "Press Enter after Docker is installed and tested on the VM..."

echo ""
echo "Step 5: Create Image Snapshot"
echo "======================================"
echo "Run this command to create a snapshot:"
echo ""
echo "openstack server image create \\"
echo "  --name $IMAGE_NAME \\"
echo "  --wait \\"
echo "  $VM_NAME"
echo ""

read -p "Press Enter after the image snapshot is created..."

echo ""
echo "Step 6: Verify Image was Created"
echo "======================================"
echo "Check if the image exists:"
echo "  openstack image list | grep $IMAGE_NAME"
echo ""

read -p "Press Enter to continue..."

echo ""
echo "Step 7: Update app.py to use new image"
echo "======================================"
echo "Edit app.py and change the image from 'Debian-13' to '$IMAGE_NAME'"
echo ""
echo "Search for: --image Debian-13"
echo "Replace with: --image $IMAGE_NAME"
echo ""
echo "Locations to change:"
echo "  Line ~247: --image Debian-13 \\"
echo "  Line ~591: --image Debian-13 \\"
echo ""

read -p "Press Enter after updating app.py..."

echo ""
echo "Step 8: Cleanup (Optional)"
echo "======================================"
echo "After verifying the image works, you can delete the builder VM:"
echo ""
echo "openstack server delete $VM_NAME"
echo ""

echo ""
echo "=========================================="
echo "✅ Image Creation Process Complete"
echo "=========================================="
echo ""
echo "Summary:"
echo "  Created VM: $VM_NAME"
echo "  With Docker: Installed & Running"
echo "  New Image: $IMAGE_NAME"
echo "  Next: Update app.py to use $IMAGE_NAME"
echo ""
