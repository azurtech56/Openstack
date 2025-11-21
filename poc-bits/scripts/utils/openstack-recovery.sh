#!/bin/bash

# OpenStack Service Recovery Script
# This script will attempt to restore all OpenStack services
# Run this on the controller node (192.168.10.20) with root privileges

set -e

echo "========================================="
echo "OpenStack Service Recovery"
echo "========================================="
echo ""
echo "This script will:"
echo "1. Check and restart database (MariaDB)"
echo "2. Check and restart message broker (RabbitMQ)"
echo "3. Restart all OpenStack services"
echo "4. Restart web server (Apache2)"
echo "5. Verify all services are running"
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo "ERROR: This script must be run as root (use sudo)"
    exit 1
fi

echo "Starting recovery process..."
echo ""

# Step 1: Restart Database
echo "==============================================="
echo "Step 1: Checking MariaDB Database"
echo "==============================================="

if ! systemctl is-active --quiet mysql; then
    echo "⚠️  MariaDB is not running. Starting..."
    systemctl start mysql
    sleep 5
    echo "✅ MariaDB started"
else
    echo "✅ MariaDB is running"
fi

# Test database connectivity
if mysql -u root -pXazerty1 -e "SELECT 1;" &>/dev/null; then
    echo "✅ Database connectivity verified"
else
    echo "⚠️  Database connectivity failed, attempting repair..."
    systemctl restart mysql
    sleep 5
    echo "✅ Database restarted"
fi

echo ""

# Step 2: Restart Message Broker
echo "==============================================="
echo "Step 2: Checking RabbitMQ Message Broker"
echo "==============================================="

if ! systemctl is-active --quiet rabbitmq-server; then
    echo "⚠️  RabbitMQ is not running. Starting..."
    systemctl start rabbitmq-server
    sleep 5
    echo "✅ RabbitMQ started"
else
    echo "✅ RabbitMQ is running"
fi

echo ""

# Step 3: Restart OpenStack Services
echo "==============================================="
echo "Step 3: Restarting OpenStack Services"
echo "==============================================="

# List of OpenStack services to restart (in recommended order)
SERVICES=(
    "openstack-nova-api"
    "openstack-nova-conductor"
    "openstack-nova-compute"
    "openstack-nova-scheduler"
    "openstack-nova-novncproxy"
    "openstack-glance-api"
    "openstack-glance-registry"
    "openstack-neutron-server"
    "openstack-neutron-l3-agent"
    "openstack-neutron-dhcp-agent"
    "openstack-neutron-metadata-agent"
    "openstack-keystone"
    "openstack-placement-api"
)

for service in "${SERVICES[@]}"; do
    if systemctl list-unit-files | grep -q "^$service"; then
        if systemctl is-active --quiet "$service"; then
            echo "✅ $service is running"
        else
            echo "⚠️  Restarting $service..."
            systemctl restart "$service"
            echo "✅ $service restarted"
        fi
    fi
done

sleep 5

echo ""

# Step 4: Restart Web Server
echo "==============================================="
echo "Step 4: Restarting Apache2 Web Server"
echo "==============================================="

systemctl restart apache2
sleep 5

if systemctl is-active --quiet apache2; then
    echo "✅ Apache2 is running"
else
    echo "⚠️  Apache2 failed to start, checking logs..."
    systemctl status apache2 || true
fi

echo ""

# Step 5: Verify Status
echo "==============================================="
echo "Step 5: Service Status Verification"
echo "==============================================="
echo ""

echo "Critical Services Status:"
echo "────────────────────────"

for service in mysql rabbitmq-server apache2 openstack-nova-api openstack-glance-api openstack-neutron-server; do
    if systemctl is-active --quiet "$service" 2>/dev/null; then
        echo "✅ $service"
    else
        echo "❌ $service - NOT RUNNING"
    fi
done

echo ""

# Step 6: Try to verify OpenStack CLI
echo "==============================================="
echo "Step 6: OpenStack Connectivity Test"
echo "==============================================="
echo ""

if [ -f /home/max/admin-openrc ]; then
    echo "Sourcing OpenStack admin credentials..."
    source /home/max/admin-openrc

    if openstack service list &>/dev/null; then
        echo "✅ OpenStack API is responding"
        echo ""
        echo "Available services:"
        openstack service list
    else
        echo "⚠️  OpenStack API is not responding yet"
        echo "Please wait a few moments and try again"
    fi
else
    echo "ℹ️  OpenStack admin credentials not found at /home/max/admin-openrc"
    echo "   This is normal if your setup is different"
fi

echo ""

# Step 7: Verify Web Interface
echo "==============================================="
echo "Step 7: Web Interface Check"
echo "==============================================="
echo ""

if curl -s -m 5 http://localhost/ &>/dev/null; then
    echo "✅ Web interface is responding on http://192.168.10.20"

    # Try to get the page title
    TITLE=$(curl -s http://localhost/ | grep -oP '<title>\K[^<]*' | head -1)
    if [ -n "$TITLE" ]; then
        echo "   Title: $TITLE"
    fi
else
    echo "⚠️  Web interface not responding"
    echo "   Check Apache logs: tail /var/log/apache2/error.log"
fi

echo ""

# Final Summary
echo "========================================="
echo "Recovery Process Complete"
echo "========================================="
echo ""
echo "Next steps:"
echo "1. If OpenStack is still not accessible, check logs:"
echo "   tail -f /var/log/nova/nova-api.log"
echo "   tail -f /var/log/glance/glance-api.log"
echo ""
echo "2. For web dashboard access:"
echo "   http://192.168.10.20"
echo ""
echo "3. For OpenStack CLI commands:"
echo "   source /home/max/admin-openrc"
echo "   openstack server list"
echo ""
echo "========================================="
