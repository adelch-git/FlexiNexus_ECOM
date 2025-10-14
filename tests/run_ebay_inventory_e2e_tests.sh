#!/bin/bash
# ═══════════════════════════════════════════════════════════════════
# eBay Inventory Mapping E2E Tests Runner
# ═══════════════════════════════════════════════════════════════════

echo "═══════════════════════════════════════════════════════════════════"
echo "eBay Inventory Mapping Wrapper - E2E Test Suite"
echo "═══════════════════════════════════════════════════════════════════"
echo ""

# Check if .env exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found!"
    echo "   Please create .env from .env.example and configure eBay credentials."
    exit 1
fi

# Load environment variables
set -a
source .env
set +a

# Check credentials
if [ -z "$EBAY_CLIENT_ID" ] || [ -z "$EBAY_CLIENT_SECRET" ]; then
    echo "❌ eBay credentials not configured!"
    echo "   Please set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET in .env"
    exit 1
fi

# Display environment
echo "Environment: ${EBAY_ENV:-sandbox} (${EBAY_CLIENT_ID:0:10}...)"
echo ""

# Safety check for production
if [ "$EBAY_ENV" = "production" ] || [ "$EBAY_ENV" = "prod" ]; then
    echo "⚠️  WARNING: Running against PRODUCTION eBay API!"
    echo "   Publish tests will be SKIPPED for safety."
    echo ""
    read -p "Continue? (yes/no): " confirm
    if [ "$confirm" != "yes" ]; then
        echo "Aborted."
        exit 0
    fi
fi

# Run tests
echo "Running E2E tests..."
echo ""

# Enable network tests
export E2E_NETWORK=1

# Run pytest with nice output
pytest tests/test_ebay_inventory_mapping_e2e.py \
    -v \
    -s \
    --tb=short \
    --color=yes \
    -m "e2e" \
    "$@"

exit_code=$?

echo ""
echo "═══════════════════════════════════════════════════════════════════"
if [ $exit_code -eq 0 ]; then
    echo "✅ ALL TESTS PASSED"
else
    echo "❌ SOME TESTS FAILED"
fi
echo "═══════════════════════════════════════════════════════════════════"

exit $exit_code
