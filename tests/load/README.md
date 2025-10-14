# Load Testing

This directory contains load testing scripts for FlexiNexus eBay Inventory Wrapper.

## Files

### `simple_load_test.py`
Simple load testing script with no external dependencies (uses asyncio + aiohttp).

**Features:**
- Configurable concurrent users, duration, and target RPS
- Real-time metrics collection (throughput, response times, error rates)
- Automatic performance assessment
- No external dependencies (uses built-in libraries)

**Usage:**
```bash
# Edit configuration in the file if needed
python tests/load/simple_load_test.py
```

**Configuration:**
```python
BASE_URL = "http://localhost:8000"
CONCURRENT_USERS = 10
TEST_DURATION_SECONDS = 120
TARGET_RPS = 10
```

### `load_test_ebay_wrapper.py`
Advanced Locust-based load testing script for comprehensive performance testing.

**Features:**
- Realistic user behavior simulation
- Weighted task distribution (health checks, recommendations, previews, publishing)
- Comprehensive metrics (p50, p95, p99, throughput, error rates)
- Web UI for real-time monitoring
- Distributed load testing support

**Usage:**
```bash
# Install Locust (one-time)
pip install locust

# Run with web UI (recommended)
locust -f tests/load/load_test_ebay_wrapper.py --host=http://localhost:8000

# Run headless
locust -f tests/load/load_test_ebay_wrapper.py --host=http://localhost:8000 \
       --users 100 --spawn-rate 10 --run-time 5m --headless
```

## Prerequisites

### For Simple Load Test
- Python 3.8+
- aiohttp (already in requirements.txt)
- FlexiNexus server running on http://localhost:8000

### For Advanced Load Test
- Python 3.8+
- Locust: `pip install locust`
- FlexiNexus server running on http://localhost:8000

## Quick Start

1. **Start FlexiNexus server:**
   ```bash
   python start_server.py
   ```

2. **Run simple load test:**
   ```bash
   python tests/load/simple_load_test.py
   ```

3. **Or run advanced load test:**
   ```bash
   locust -f tests/load/load_test_ebay_wrapper.py --host=http://localhost:8000
   ```

## Performance Targets

### Commercial Launch Validation
- **Target Throughput**: 100 req/s
- **Target P95 Response Time**: < 200ms
- **Target P99 Response Time**: < 500ms
- **Target Error Rate**: < 1%

### Gradual Ramp-Up Strategy

| Phase | Users | Duration | Target RPS | Expected P95 |
|-------|-------|----------|------------|--------------|
| Phase 1 | 10 | 2 min | 10 | < 100ms |
| Phase 2 | 25 | 3 min | 25 | < 150ms |
| Phase 3 | 50 | 5 min | 50 | < 200ms |
| Phase 4 | 100 | 5 min | 100 | < 200ms |

## System Requirements

### Minimum (Development/Testing)
- **RAM**: 8 GB
- **CPU**: 2 cores
- **Expected Performance**: 10-25 req/s

### Recommended (Staging)
- **RAM**: 16 GB
- **CPU**: 4 cores
- **Expected Performance**: 50-100 req/s

### Production
- **RAM**: 32 GB
- **CPU**: 8 cores
- **Database**: PostgreSQL (not SQLite)
- **Cache**: Redis
- **Expected Performance**: 100-200 req/s

## Interpreting Results

### Success Criteria
- ✅ **PASSED**: Achieved target throughput with error rate < 1%
- ⚠️ **PARTIAL**: Achieved some throughput but below target or error rate 1-5%
- ❌ **FAILED**: High error rate (> 5%) or very low throughput

### Key Metrics

**Throughput (req/s)**
- How many requests per second the server handled
- Target: 100 req/s for commercial launch

**Response Times**
- **P50 (Median)**: Typical user experience
- **P95**: 95% of requests faster than this (target: < 200ms)
- **P99**: 99% of requests faster than this (target: < 500ms)

**Error Rate**
- Percentage of failed requests
- Target: < 1%

## Troubleshooting

### High Error Rate (> 5%)
1. Check server logs for errors
2. Verify database connection
3. Check eBay API credentials
4. Reduce concurrent users
5. Ensure sufficient system resources

### Slow Response Times (P95 > 500ms)
1. Enable Redis caching
2. Optimize database queries
3. Increase server resources (RAM, CPU)
4. Check for memory leaks
5. Profile application code

### Low Throughput (< 50 RPS)
1. Check system resources (RAM, CPU usage)
2. Enable Redis caching
3. Use PostgreSQL instead of SQLite
4. Optimize database indexes
5. Consider horizontal scaling

## Documentation

For comprehensive load testing documentation, see:
- **`docs/LOAD_TESTING_GUIDE.md`** - Complete load testing guide

## Related Files

- **`start_server.py`** - Start FlexiNexus server
- **`docs/LOAD_TESTING_GUIDE.md`** - Comprehensive load testing guide
- **`tests/conftest.py`** - Pytest configuration
- **`pytest.ini`** - Pytest settings

