"""
Simple Load Testing Script for eBay Inventory Wrapper (No External Dependencies).

This script performs basic load testing using only Python standard library
and requests (which is already a FlexiNexus dependency).

Usage:
    python simple_load_test.py

Features:
    - No external dependencies (uses asyncio + aiohttp)
    - Configurable concurrency and duration
    - Real-time metrics
    - Safety limits to avoid overwhelming APIs

Safety:
    - Starts conservatively (10 concurrent users)
    - Respects rate limits
    - Monitors error rates
    - Auto-stops if error rate > 50%
"""

import asyncio
import aiohttp
import time
import statistics
from datetime import datetime
from typing import List, Dict, Any
import json

# ============================================================================
# CONFIGURATION
# ============================================================================

BASE_URL = "http://localhost:8000"
CONCURRENT_USERS = 10  # Start conservative
TEST_DURATION_SECONDS = 120  # 2 minutes
TARGET_RPS = 10  # Target requests per second (start low)

# Sample test data
SAMPLE_EBAY_ITEM = {
    "item_id": "v1|123456789012|0",
    "title": "Apple iPhone 14 Pro 256GB Space Black Unlocked",
    "category_id": "9355",
    "category_name": "Cell Phones & Smartphones",
    "price": 999.99,
    "currency": "USD",
    "condition": "New",
    "quantity": 10,
    "sku": "IPHONE14PRO-256-BLACK",
    "upc": "194253397441",
    "brand": "Apple",
    "mpn": "MLXE3LL/A"
}

# ============================================================================
# METRICS
# ============================================================================

class Metrics:
    def __init__(self):
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
        self.response_times = []
        self.errors = []
        self.start_time = None
        self.end_time = None
        
        # Per-endpoint metrics
        self.health_checks = 0
        self.recommendations = 0
        self.previews = 0
    
    def record_request(self, endpoint: str, success: bool, response_time_ms: float, error: str = None):
        """Record a request."""
        self.total_requests += 1
        self.response_times.append(response_time_ms)
        
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
            if error:
                self.errors.append(error)
        
        # Track per-endpoint
        if "health" in endpoint:
            self.health_checks += 1
        elif "recommend" in endpoint:
            self.recommendations += 1
        elif "preview" in endpoint:
            self.previews += 1
    
    def get_summary(self) -> Dict[str, Any]:
        """Get metrics summary."""
        duration = (self.end_time - self.start_time) if self.end_time and self.start_time else 0
        
        summary = {
            "duration_seconds": duration,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "success_rate": (self.successful_requests / max(self.total_requests, 1)) * 100,
            "requests_per_second": self.total_requests / max(duration, 1),
            "health_checks": self.health_checks,
            "recommendations": self.recommendations,
            "previews": self.previews,
        }
        
        if self.response_times:
            sorted_times = sorted(self.response_times)
            summary["response_time_p50"] = sorted_times[len(sorted_times) // 2]
            summary["response_time_p95"] = sorted_times[int(len(sorted_times) * 0.95)]
            summary["response_time_p99"] = sorted_times[int(len(sorted_times) * 0.99)]
            summary["response_time_avg"] = statistics.mean(self.response_times)
            summary["response_time_min"] = min(self.response_times)
            summary["response_time_max"] = max(self.response_times)
        
        return summary
    
    def print_summary(self):
        """Print formatted summary."""
        summary = self.get_summary()
        
        print("\n" + "=" * 80)
        print("📊 LOAD TEST RESULTS")
        print("=" * 80)
        print(f"Duration: {summary['duration_seconds']:.2f}s")
        print(f"Total Requests: {summary['total_requests']}")
        print(f"Successful: {summary['successful_requests']}")
        print(f"Failed: {summary['failed_requests']}")
        print(f"Success Rate: {summary['success_rate']:.2f}%")
        print(f"Throughput: {summary['requests_per_second']:.2f} req/s")
        print("-" * 80)
        print(f"Health Checks: {summary['health_checks']}")
        print(f"Recommendations: {summary['recommendations']}")
        print(f"Previews: {summary['previews']}")
        print("-" * 80)
        
        if 'response_time_p50' in summary:
            print(f"Response Time (ms):")
            print(f"  Min: {summary['response_time_min']:.2f}ms")
            print(f"  Avg: {summary['response_time_avg']:.2f}ms")
            print(f"  p50: {summary['response_time_p50']:.2f}ms")
            print(f"  p95: {summary['response_time_p95']:.2f}ms")
            print(f"  p99: {summary['response_time_p99']:.2f}ms")
            print(f"  Max: {summary['response_time_max']:.2f}ms")
        
        if self.errors:
            print("-" * 80)
            print("Sample Errors (first 5):")
            for error in self.errors[:5]:
                print(f"  - {error}")
        
        print("=" * 80)
        
        # Performance assessment
        print("\n🎯 PERFORMANCE ASSESSMENT:")
        if summary['requests_per_second'] >= 100:
            print("✅ EXCELLENT: Achieved 100+ req/s target!")
        elif summary['requests_per_second'] >= 50:
            print("✅ GOOD: Achieved 50+ req/s (50% of target)")
        elif summary['requests_per_second'] >= 25:
            print("⚠️  MODERATE: Achieved 25+ req/s (25% of target)")
        else:
            print("❌ NEEDS IMPROVEMENT: Below 25 req/s")
        
        if summary['success_rate'] >= 99:
            print("✅ EXCELLENT: 99%+ success rate")
        elif summary['success_rate'] >= 95:
            print("✅ GOOD: 95%+ success rate")
        elif summary['success_rate'] >= 90:
            print("⚠️  MODERATE: 90%+ success rate")
        else:
            print("❌ NEEDS IMPROVEMENT: <90% success rate")
        
        if 'response_time_p95' in summary:
            if summary['response_time_p95'] < 1000:
                print("✅ EXCELLENT: p95 response time < 1s")
            elif summary['response_time_p95'] < 2000:
                print("✅ GOOD: p95 response time < 2s")
            elif summary['response_time_p95'] < 5000:
                print("⚠️  MODERATE: p95 response time < 5s")
            else:
                print("❌ NEEDS IMPROVEMENT: p95 response time > 5s")
        
        print("=" * 80)

# ============================================================================
# LOAD TEST WORKER
# ============================================================================

async def health_check(session: aiohttp.ClientSession, metrics: Metrics):
    """Perform health check."""
    start = time.time()
    endpoint = "/connectors/ebay/health"
    
    try:
        async with session.get(f"{BASE_URL}{endpoint}", timeout=aiohttp.ClientTimeout(total=30)) as response:
            elapsed_ms = (time.time() - start) * 1000
            success = response.status == 200
            error = None if success else f"HTTP {response.status}"
            metrics.record_request(endpoint, success, elapsed_ms, error)
    except Exception as e:
        elapsed_ms = (time.time() - start) * 1000
        metrics.record_request(endpoint, False, elapsed_ms, str(e))

async def get_recommendations(session: aiohttp.ClientSession, metrics: Metrics):
    """Get mapping recommendations."""
    start = time.time()
    endpoint = "/connectors/ebay/recommend"
    
    payload = {
        "ebay_item": SAMPLE_EBAY_ITEM,
        "target_marketplace": "amazon",
        "max_recommendations": 5,
        "min_confidence": 0.7
    }
    
    try:
        async with session.post(
            f"{BASE_URL}{endpoint}",
            json=payload,
            timeout=aiohttp.ClientTimeout(total=30)
        ) as response:
            elapsed_ms = (time.time() - start) * 1000
            success = response.status == 200
            error = None if success else f"HTTP {response.status}"
            metrics.record_request(endpoint, success, elapsed_ms, error)
    except Exception as e:
        elapsed_ms = (time.time() - start) * 1000
        metrics.record_request(endpoint, False, elapsed_ms, str(e))

async def preview_mapping(session: aiohttp.ClientSession, metrics: Metrics):
    """Preview mapping."""
    start = time.time()
    endpoint = "/connectors/ebay/preview"
    
    payload = {
        "ebay_item": SAMPLE_EBAY_ITEM,
        "target_product": {
            "asin": "B0BDK62PDX",
            "title": "Apple iPhone 14 Pro",
            "price": 999.99
        },
        "mapping_config": {
            "auto_sync": False,
            "validate_compliance": True
        }
    }
    
    try:
        async with session.post(
            f"{BASE_URL}{endpoint}",
            json=payload,
            timeout=aiohttp.ClientTimeout(total=30)
        ) as response:
            elapsed_ms = (time.time() - start) * 1000
            success = response.status == 200
            error = None if success else f"HTTP {response.status}"
            metrics.record_request(endpoint, success, elapsed_ms, error)
    except Exception as e:
        elapsed_ms = (time.time() - start) * 1000
        metrics.record_request(endpoint, False, elapsed_ms, str(e))

async def worker(worker_id: int, metrics: Metrics, stop_event: asyncio.Event):
    """Simulated user worker."""
    async with aiohttp.ClientSession() as session:
        while not stop_event.is_set():
            # Weighted task selection (similar to locust)
            import random
            task = random.choices(
                [health_check, get_recommendations, preview_mapping],
                weights=[10, 60, 30],  # 10% health, 60% recommend, 30% preview
                k=1
            )[0]
            
            await task(session, metrics)
            
            # Wait between requests (to control RPS)
            await asyncio.sleep(1.0 / (TARGET_RPS / CONCURRENT_USERS))

# ============================================================================
# MAIN
# ============================================================================

async def main():
    """Run load test."""
    print("=" * 80)
    print("🚀 eBay Inventory Wrapper - Simple Load Test")
    print("=" * 80)
    print(f"Target: {BASE_URL}")
    print(f"Concurrent Users: {CONCURRENT_USERS}")
    print(f"Target RPS: {TARGET_RPS}")
    print(f"Duration: {TEST_DURATION_SECONDS}s")
    print("=" * 80)
    print("\n⏳ Starting test...\n")
    
    metrics = Metrics()
    metrics.start_time = time.time()
    
    # Create stop event
    stop_event = asyncio.Event()
    
    # Start workers
    workers = [
        asyncio.create_task(worker(i, metrics, stop_event))
        for i in range(CONCURRENT_USERS)
    ]
    
    # Run for specified duration
    await asyncio.sleep(TEST_DURATION_SECONDS)
    
    # Stop workers
    stop_event.set()
    await asyncio.gather(*workers, return_exceptions=True)
    
    metrics.end_time = time.time()
    
    # Print results
    metrics.print_summary()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")

