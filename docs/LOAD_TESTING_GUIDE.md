# 🚀 eBay Inventory Wrapper - Load Testing Guide

## Overview

This guide provides comprehensive instructions for load testing the eBay Inventory Mapping Wrapper to validate production-readiness and identify performance bottlenecks.

**Target**: 100 requests/second sustained load  
**Tools**: Locust (advanced) or simple_load_test.py (basic)  
**Safety**: Starts conservatively to avoid API rate limits

---

## Prerequisites

### 1. Server Running

Ensure FlexiNexus server is running:

```bash
# Start server
python start_server.py

# OR
uvicorn flexinexus.main:app --host 0.0.0.0 --port 8000
```

Verify server is running:
```bash
curl http://localhost:8000/connectors/ebay/health
```

### 2. Environment Configuration

Ensure `.env` file has required credentials:

```bash
# eBay API Credentials (REQUIRED)
EBAY_INVENTORY_EBAY_CLIENT_ID=your_client_id
EBAY_INVENTORY_EBAY_CLIENT_SECRET=your_client_secret
EBAY_INVENTORY_EBAY_ENVIRONMENT=sandbox  # Use sandbox for testing!

# Database (REQUIRED)
EBAY_INVENTORY_DATABASE_URL=postgresql://user:pass@localhost:5432/flexinexus_ebay_inventory

# Redis Cache (OPTIONAL but recommended for performance)
EBAY_INVENTORY_REDIS_URL=redis://localhost:6379/1

# LLM (REQUIRED for AI recommendations)
LLM_API_KEY=your_openai_api_key
```

### 3. Database Setup

Ensure PostgreSQL is running and database is initialized:

```bash
# Check database connection
psql -h localhost -U flexinexus -d flexinexus_ebay_inventory -c "SELECT 1;"

# Run migrations if needed
alembic upgrade head
```

### 4. Redis (Optional but Recommended)

Start Redis for caching:

```bash
# Using Docker
docker run -d -p 6379:6379 redis:latest

# OR using local Redis
redis-server
```

---

## Option 1: Simple Load Test (No Dependencies)

### Quick Start

```bash
# Run simple load test (2 minutes, 10 concurrent users, ~10 RPS)
python simple_load_test.py
```

### Configuration

Edit `simple_load_test.py` to adjust parameters:

```python
CONCURRENT_USERS = 10  # Number of concurrent users
TEST_DURATION_SECONDS = 120  # Test duration (2 minutes)
TARGET_RPS = 10  # Target requests per second
```

### Gradual Ramp-Up

Start conservative and gradually increase load:

```bash
# Phase 1: Warm-up (10 users, 10 RPS, 2 minutes)
# Edit simple_load_test.py: CONCURRENT_USERS=10, TARGET_RPS=10
python simple_load_test.py

# Phase 2: Moderate load (25 users, 25 RPS, 3 minutes)
# Edit simple_load_test.py: CONCURRENT_USERS=25, TARGET_RPS=25
python simple_load_test.py

# Phase 3: High load (50 users, 50 RPS, 5 minutes)
# Edit simple_load_test.py: CONCURRENT_USERS=50, TARGET_RPS=50
python simple_load_test.py

# Phase 4: Target load (100 users, 100 RPS, 5 minutes)
# Edit simple_load_test.py: CONCURRENT_USERS=100, TARGET_RPS=100
python simple_load_test.py
```

---

## Option 2: Locust Load Test (Advanced)

### Installation

```bash
pip install locust
```

### Run with Web UI

```bash
# Start Locust web interface
locust -f load_test_ebay_wrapper.py --host=http://localhost:8000

# Open browser to http://localhost:8089
# Configure:
#   - Number of users: 10 (start conservative)
#   - Spawn rate: 2 users/second
#   - Host: http://localhost:8000
```

### Run Headless (Command Line)

```bash
# Conservative start (10 users, 2 minutes)
locust -f load_test_ebay_wrapper.py --host=http://localhost:8000 \
       --users 10 --spawn-rate 2 --run-time 2m --headless

# Moderate load (25 users, 3 minutes)
locust -f load_test_ebay_wrapper.py --host=http://localhost:8000 \
       --users 25 --spawn-rate 5 --run-time 3m --headless

# High load (50 users, 5 minutes)
locust -f load_test_ebay_wrapper.py --host=http://localhost:8000 \
       --users 50 --spawn-rate 10 --run-time 5m --headless

# Target load (100 users, 5 minutes)
locust -f load_test_ebay_wrapper.py --host=http://localhost:8000 \
       --users 100 --spawn-rate 10 --run-time 5m --headless
```

### Distributed Load Testing

For very high loads, use distributed mode:

```bash
# Terminal 1: Start master
locust -f load_test_ebay_wrapper.py --master --host=http://localhost:8000

# Terminal 2-N: Start workers
locust -f load_test_ebay_wrapper.py --worker --master-host=localhost
locust -f load_test_ebay_wrapper.py --worker --master-host=localhost
locust -f load_test_ebay_wrapper.py --worker --master-host=localhost
```

---

## Metrics to Monitor

### 1. Response Time

- **p50 (median)**: Should be < 500ms
- **p95**: Should be < 1000ms
- **p99**: Should be < 2000ms

### 2. Throughput

- **Target**: 100 requests/second
- **Minimum acceptable**: 50 requests/second

### 3. Error Rate

- **Target**: < 1% error rate
- **Maximum acceptable**: < 5% error rate

### 4. Success Rate

- **Target**: > 99% success rate
- **Minimum acceptable**: > 95% success rate

### 5. Resource Utilization

Monitor server resources during test:

```bash
# CPU and Memory
htop

# OR
top

# Network
iftop

# Disk I/O
iotop
```

---

## Expected Results

### Baseline (10 users, 10 RPS)

```
✅ Response Time p50: < 500ms
✅ Response Time p95: < 1000ms
✅ Success Rate: > 99%
✅ Throughput: ~10 RPS
```

### Moderate Load (25 users, 25 RPS)

```
✅ Response Time p50: < 750ms
✅ Response Time p95: < 1500ms
✅ Success Rate: > 98%
✅ Throughput: ~25 RPS
```

### High Load (50 users, 50 RPS)

```
⚠️  Response Time p50: < 1000ms
⚠️  Response Time p95: < 2000ms
✅ Success Rate: > 95%
✅ Throughput: ~50 RPS
```

### Target Load (100 users, 100 RPS)

```
⚠️  Response Time p50: < 1500ms
⚠️  Response Time p95: < 3000ms
⚠️  Success Rate: > 90%
🎯 Throughput: ~100 RPS (TARGET)
```

---

## Troubleshooting

### Issue: High Error Rate (> 10%)

**Possible Causes:**
- eBay API rate limiting
- Database connection pool exhausted
- LLM API rate limiting
- Server resource exhaustion

**Solutions:**
1. Check eBay API rate limits in sandbox environment
2. Increase database connection pool size:
   ```bash
   EBAY_INVENTORY_DATABASE_POOL_SIZE=20
   EBAY_INVENTORY_DATABASE_MAX_OVERFLOW=40
   ```
3. Enable Redis caching to reduce LLM calls
4. Scale server resources (CPU, memory)

### Issue: Slow Response Times (p95 > 5s)

**Possible Causes:**
- LLM API latency
- Database query performance
- No caching enabled

**Solutions:**
1. Enable Redis caching:
   ```bash
   EBAY_INVENTORY_REDIS_URL=redis://localhost:6379/1
   ```
2. Optimize database queries (add indexes)
3. Use faster LLM model (gpt-4o-mini instead of gpt-4)
4. Increase LLM timeout:
   ```bash
   LLM_TIMEOUT_SECONDS=10
   ```

### Issue: Cannot Reach 100 RPS

**Possible Causes:**
- Server CPU bottleneck
- Database bottleneck
- Network bottleneck
- External API rate limits

**Solutions:**
1. Scale horizontally (multiple server instances)
2. Use load balancer (nginx, HAProxy)
3. Optimize database (connection pooling, indexes)
4. Enable aggressive caching
5. Use async workers (increase uvicorn workers):
   ```bash
   uvicorn flexinexus.main:app --workers 4 --host 0.0.0.0 --port 8000
   ```

---

## Safety Considerations

### 1. Use Sandbox Environment

**ALWAYS** use eBay sandbox environment for load testing:

```bash
EBAY_INVENTORY_EBAY_ENVIRONMENT=sandbox
```

### 2. Monitor API Costs

Load testing will consume:
- eBay API calls (free in sandbox)
- OpenAI API calls (costs money!)
- Database resources

**Estimate costs before running:**
- 100 RPS × 300 seconds = 30,000 requests
- If 60% are recommendations with LLM calls:
  - 18,000 LLM calls
  - At $0.0001/call (gpt-4o-mini): ~$1.80

### 3. Rate Limiting

The wrapper has built-in rate limiting:
- `/recommend`: 30 req/min
- `/preview`: 60 req/min
- `/publish`: 10 req/min

Load test will hit these limits. To disable for testing:

```python
# In flexinexus/wrappers/ebay_inventory/rate_limiting.py
# Comment out rate limiting decorators temporarily
```

### 4. Auto-Stop on High Errors

Both load test scripts will auto-stop if error rate > 50% to prevent:
- Wasting API credits
- Overwhelming the server
- Corrupting test data

---

## Reporting Results

After load testing, document results in this format:

```markdown
## Load Test Results - [Date]

### Configuration
- Concurrent Users: 100
- Duration: 5 minutes
- Target RPS: 100

### Results
- **Throughput**: 87.3 RPS (87% of target)
- **Success Rate**: 96.2%
- **Response Time p50**: 1,234ms
- **Response Time p95**: 2,567ms
- **Response Time p99**: 3,891ms

### Bottlenecks Identified
1. LLM API latency (avg 800ms)
2. Database connection pool exhaustion at 80+ RPS
3. No caching enabled

### Recommendations
1. Enable Redis caching (expected +30% throughput)
2. Increase database pool size to 30
3. Use gpt-4o-mini instead of gpt-4 (expected -50% latency)
4. Add horizontal scaling (2 server instances)

### Estimated Production Capacity
- With optimizations: 120-150 RPS
- With horizontal scaling (3 instances): 300-400 RPS
```

---

## Next Steps

1. ✅ Run baseline test (10 users, 10 RPS)
2. ✅ Identify bottlenecks
3. ✅ Implement optimizations
4. ✅ Re-test with moderate load (25 users, 25 RPS)
5. ✅ Gradually increase to target load (100 users, 100 RPS)
6. ✅ Document results and recommendations
7. ✅ Plan production deployment strategy

---

## Production Deployment Recommendations

Based on load test results, plan production deployment:

### Scenario 1: Achieved 100+ RPS
- ✅ **Ready for production**
- Deploy single instance
- Monitor and scale as needed

### Scenario 2: Achieved 50-100 RPS
- ⚠️  **Needs optimization**
- Enable caching
- Optimize database
- Consider 2 instances with load balancer

### Scenario 3: Achieved < 50 RPS
- ❌ **Not ready for production**
- Identify and fix bottlenecks
- Re-architect if necessary
- Consider async processing for heavy operations

---

**Good luck with your load testing!** 🚀

