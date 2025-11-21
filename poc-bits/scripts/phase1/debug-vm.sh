#!/bin/bash
# Debug script to check Docker VM deployment issues
# Usage: ./debug-vm.sh <vm_ip>

VM_IP="${1:-192.168.30.176}"
USERNAME="${2:-ubuntu}"
PASSWORD="${3:-}"

echo "=========================================="
echo "Docker VM Deployment Debug Script"
echo "=========================================="
echo "VM IP: $VM_IP"
echo "Username: $USERNAME"
echo ""

# Function to try SSH with password (requires sshpass)
try_ssh_with_password() {
    local ip=$1
    local user=$2
    local pass=$3

    if command -v sshpass &> /dev/null; then
        echo "Attempting SSH with password..."
        sshpass -p "$pass" ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null "${user}@${ip}" "
        echo '=== Cloud-Init Logs ==='
        tail -100 /var/log/cloud-init-output.log
        echo ''
        echo '=== Hostname ==='
        hostname
        echo ''
        echo '=== User Account ==='
        id
        echo ''
        echo '=== Docker Status ==='
        docker --version 2>/dev/null || echo 'Docker not installed'
        echo ''
        echo '=== Running Containers ==='
        docker ps 2>/dev/null || echo 'Cannot list containers'
        "
    else
        echo "sshpass not installed. Cannot test password auth."
        echo "Install with: sudo apt-get install sshpass"
    fi
}

# Try to SSH to the VM
echo "Step 1: Checking SSH connectivity..."
echo ""

# Try with public key
echo "Trying public key authentication..."
ssh -o StrictHostKeyChecking=no \
    -o UserKnownHostsFile=/dev/null \
    -o ConnectTimeout=5 \
    "${USERNAME}@${VM_IP}" "

echo '=== VM Information ==='
echo 'Hostname:' \$(hostname)
echo 'Kernel:' \$(uname -r)
echo ''

echo '=== Cloud-Init Status ==='
cloud-init status 2>/dev/null || echo 'Cloud-init command not available'
echo ''

echo '=== Cloud-Init Logs (Last 50 lines) ==='
tail -50 /var/log/cloud-init-output.log 2>/dev/null || echo 'No cloud-init output log'
echo ''

echo '=== SSH Configuration ==='
grep 'PasswordAuthentication' /etc/ssh/sshd_config 2>/dev/null || echo 'SSH config not found'
echo ''

echo '=== User Account ==='
id 2>/dev/null || echo 'User not found'
echo ''

echo '=== Docker Installation ==='
docker --version 2>/dev/null || echo 'Docker not installed'
echo ''

echo '=== Docker Containers ==='
docker ps 2>/dev/null || echo 'Cannot access docker'
" 2>&1

if [ $? -eq 0 ]; then
    echo "✅ Public key auth successful"
else
    echo "❌ Public key auth failed"
    echo ""
    if [ -n "$PASSWORD" ]; then
        try_ssh_with_password "$VM_IP" "$USERNAME" "$PASSWORD"
    else
        echo "To test password auth, provide password as 3rd argument:"
        echo "  ./debug-vm.sh $VM_IP $USERNAME 'YourPassword'"
    fi
fi

echo ""
echo "=========================================="
echo "Debug Complete"
echo "=========================================="
