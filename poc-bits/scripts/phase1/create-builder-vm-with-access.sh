#!/bin/bash
# Create Docker Builder VM with SSH access configured

echo "=========================================="
echo "Creating Docker Builder VM with Access"
echo "=========================================="
echo ""

# Create a temporary cloud-init script for the builder VM
CLOUD_INIT=$(mktemp)

cat > "$CLOUD_INIT" << 'EOF'
#!/bin/bash

# Enable SSH password authentication
sed -i 's/^PasswordAuthentication no/PasswordAuthentication yes/g' /etc/ssh/sshd_config
echo "PasswordAuthentication yes" >> /etc/ssh/sshd_config
systemctl restart ssh

# Create ubuntu user with password (for easier access)
useradd -m -s /bin/bash ubuntu 2>/dev/null || true
echo "ubuntu:ubuntu123" | chpasswd
usermod -aG sudo ubuntu

echo "SSH access configured!"
EOF

echo "Step 1: Create Builder VM with Cloud-Init"
echo "=========================================="
echo ""
echo "Running command:"
echo ""
echo "openstack server create \\"
echo "  --flavor medium \\"
echo "  --image Debian-13 \\"
echo "  --nic net-id=provider \\"
echo "  --user-data $CLOUD_INIT \\"
echo "  --wait \\"
echo "  docker-builder"
echo ""

# Create the VM with cloud-init
openstack server create \
  --flavor medium \
  --image Debian-13 \
  --nic net-id=provider \
  --user-data "$CLOUD_INIT" \
  --wait \
  docker-builder

echo ""
echo "✅ VM Created"
echo ""

echo "Step 2: Get VM IP"
echo "=========================================="

VM_IP=$(openstack server show docker-builder -f json | jq -r '.addresses | to_entries[0].value[0].addr')
echo "VM IP: $VM_IP"
echo ""

echo "Step 3: Wait for SSH"
echo "=========================================="
echo "Waiting for SSH to be ready..."

for i in {1..30}; do
    if ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=2 ubuntu@"$VM_IP" "echo OK" &>/dev/null; then
        echo "✅ SSH Ready!"
        break
    fi
    echo "  Waiting... ($i/30)"
    sleep 2
done

echo ""
echo "=========================================="
echo "✅ Builder VM Ready"
echo "=========================================="
echo ""
echo "SSH into the VM:"
echo "  ssh ubuntu@$VM_IP"
echo "  Password: ubuntu123"
echo ""
echo "Then install Docker (see COMMANDES-IMAGE-DOCKER.txt)"
echo ""

# Keep the cloud-init file for reference
echo "Cloud-init script saved at: $CLOUD_INIT"
