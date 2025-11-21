#!/bin/bash
# Test script for SSH configuration in cloud-init
# This tests the SSH PasswordAuthentication fix

echo "=== Testing SSH Configuration Fix ==="
echo ""
echo "This script tests the improved SSH configuration method"
echo ""

# Create a temporary directory for testing
TEST_DIR=$(mktemp -d)
echo "Test directory: $TEST_DIR"
echo ""

# Create a test sshd_config
cat > "$TEST_DIR/sshd_config.test1" << 'EOF'
# This is a test sshd_config
# Some comments
Port 22
PasswordAuthentication no
PubkeyAuthentication yes
PermitRootLogin no
EOF

echo "Test 1: Config with 'PasswordAuthentication no'"
echo "---"
cp "$TEST_DIR/sshd_config.test1" "$TEST_DIR/sshd_config.test1.backup"
TEST_FILE="$TEST_DIR/sshd_config.test1"

# Apply our fix
if ! grep -q "^PasswordAuthentication yes" "$TEST_FILE"; then
    sed -i 's/^PasswordAuthentication no/#PasswordAuthentication no/g' "$TEST_FILE"
    echo "PasswordAuthentication yes" >> "$TEST_FILE"
fi

echo "Result:"
cat "$TEST_FILE"
echo ""

# Verify the fix
if grep -q "^PasswordAuthentication yes" "$TEST_FILE"; then
    echo "✅ Test 1 PASSED: PasswordAuthentication yes is present"
else
    echo "❌ Test 1 FAILED: PasswordAuthentication yes not found"
fi

echo ""
echo "---"
echo ""

# Test 2: Config already has correct setting
cat > "$TEST_DIR/sshd_config.test2" << 'EOF'
Port 22
PasswordAuthentication yes
PubkeyAuthentication yes
EOF

echo "Test 2: Config already has 'PasswordAuthentication yes'"
echo "---"
TEST_FILE="$TEST_DIR/sshd_config.test2"

# Apply our fix (should not change anything)
if ! grep -q "^PasswordAuthentication yes" "$TEST_FILE"; then
    sed -i 's/^PasswordAuthentication no/#PasswordAuthentication no/g' "$TEST_FILE"
    echo "PasswordAuthentication yes" >> "$TEST_FILE"
    echo "Modified (wasn't expected)"
else
    echo "No modification needed (already correct)"
fi

echo "Result:"
cat "$TEST_FILE"
echo ""

if grep -q "^PasswordAuthentication yes" "$TEST_FILE"; then
    echo "✅ Test 2 PASSED: PasswordAuthentication yes is present"
else
    echo "❌ Test 2 FAILED: PasswordAuthentication yes not found"
fi

echo ""
echo "---"
echo ""

# Test 3: Config with commented PasswordAuthentication
cat > "$TEST_DIR/sshd_config.test3" << 'EOF'
Port 22
#PasswordAuthentication no
PubkeyAuthentication yes
EOF

echo "Test 3: Config with '#PasswordAuthentication no' (commented)"
echo "---"
TEST_FILE="$TEST_DIR/sshd_config.test3"

# Apply our fix
if ! grep -q "^PasswordAuthentication yes" "$TEST_FILE"; then
    sed -i 's/^PasswordAuthentication no/#PasswordAuthentication no/g' "$TEST_FILE"
    echo "PasswordAuthentication yes" >> "$TEST_FILE"
fi

echo "Result:"
cat "$TEST_FILE"
echo ""

if grep -q "^PasswordAuthentication yes" "$TEST_FILE"; then
    echo "✅ Test 3 PASSED: PasswordAuthentication yes is present"
else
    echo "❌ Test 3 FAILED: PasswordAuthentication yes not found"
fi

echo ""
echo "==============================================="
echo "Summary of SSH Configuration Fix Testing"
echo "==============================================="
echo ""
echo "The fix method used in cloud-init:"
echo ""
echo "if ! grep -q \"^PasswordAuthentication yes\" /etc/ssh/sshd_config; then"
echo "    sed -i 's/^PasswordAuthentication no/#PasswordAuthentication no/g' /etc/ssh/sshd_config"
echo "    echo \"PasswordAuthentication yes\" >> /etc/ssh/sshd_config"
echo "fi"
echo ""
echo "This approach:"
echo "  ✅ Checks if already correct before making changes"
echo "  ✅ Comments out old 'PasswordAuthentication no'"
echo "  ✅ Appends the correct setting"
echo "  ✅ Works with various sshd_config formats"
echo ""
echo "All tests completed!"
echo ""

# Cleanup
rm -rf "$TEST_DIR"
