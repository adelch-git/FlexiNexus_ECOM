#!/bin/bash
# Quick Test Commands for FlexiNexus Phase 2.1-2.3 APIs
# Run these after starting the server with: uvicorn app.main:app --reload

echo "==================================================================="
echo "🧪 FLEXINEXUS API TEST SUITE - PHASES 2.1-2.3"
echo "==================================================================="
echo ""

# Base URL
BASE_URL="http://localhost:8000"

echo "📍 Testing Cognitive Mesh API (Phase 2.1)..."
echo "-------------------------------------------------------------------"

echo "1. Health Check:"
curl -s "$BASE_URL/api/v2/mesh/health" | jq '.'
echo ""

echo "2. Discovery:"
curl -s -X POST "$BASE_URL/api/v2/mesh/discover" \
  -H "Content-Type: application/json" \
  -d '{"api_url": "https://api.github.com", "options": {"timeout": 30}}' | jq '.'
echo ""

echo "3. Stats:"
curl -s "$BASE_URL/api/v2/mesh/stats" | jq '.'
echo ""

echo "📍 Testing Universal API (Phase 2.2)..."
echo "-------------------------------------------------------------------"

echo "1. Health Check:"
curl -s "$BASE_URL/api/v2/universal/health" | jq '.'
echo ""

echo "2. Universal Discovery:"
curl -s -X POST "$BASE_URL/api/v2/universal/discover" \
  -H "Content-Type: application/json" \
  -d '{"query": "GitHub repositories", "context": {"domain": "developer_tools"}}' | jq '.'
echo ""

echo "3. List Platforms:"
curl -s "$BASE_URL/api/v2/universal/platforms" | jq '.'
echo ""

echo "4. List Domains:"
curl -s "$BASE_URL/api/v2/universal/domains" | jq '.'
echo ""

echo "5. Stats:"
curl -s "$BASE_URL/api/v2/universal/stats" | jq '.'
echo ""

echo "📍 Testing Zero-Config API (Phase 2.3)..."
echo "-------------------------------------------------------------------"

echo "1. Health Check:"
curl -s "$BASE_URL/api/v2/zero-config/health" | jq '.'
echo ""

echo "2. One-Shot Integration (Discovery + Ontology):"
curl -s -X POST "$BASE_URL/api/v2/zero-config/integrate" \
  -H "Content-Type: application/json" \
  -d '{"api_url": "https://api.github.com", "generate_ontology": true, "generate_adapter": false}' | jq '.'
echo ""

echo "3. Ontology Generation:"
curl -s -X POST "$BASE_URL/api/v2/zero-config/ontology/generate" \
  -H "Content-Type: application/json" \
  -d '{"schema": {"type": "object", "properties": {"id": {"type": "integer"}, "name": {"type": "string"}}}, "domain": "ecommerce"}' | jq '.'
echo ""

echo "4. Capabilities:"
curl -s "$BASE_URL/api/v2/zero-config/capabilities" | jq '.'
echo ""

echo "📍 Testing Prometheus Metrics..."
echo "-------------------------------------------------------------------"

echo "FlexiNexus Metrics:"
curl -s "$BASE_URL/metrics" | grep "flexinexus" | head -20
echo ""

echo "==================================================================="
echo "✅ Test Suite Complete!"
echo "==================================================================="
echo ""
echo "Next Steps:"
echo "  1. Review responses above"
echo "  2. Check for any errors"
echo "  3. Verify metrics are being collected"
echo "  4. Update MIGRATION_STATUS.md with results"
echo ""