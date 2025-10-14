"""
Load Testing Script for eBay Inventory Mapping Wrapper.

This script performs comprehensive load testing on the eBay Inventory Wrapper
to validate production-readiness and identify performance bottlenecks.

Target: 100 requests/second sustained load
Tools: Locust (Python load testing framework)

Usage:
    # Install locust first:
    pip install locust

    # Run load test (Web UI):
    locust -f load_test_ebay_wrapper.py --host=http://localhost:8000

    # Run headless (command line):
    locust -f load_test_ebay_wrapper.py --host=http://localhost:8000 \
           --users 100 --spawn-rate 10 --run-time 5m --headless

    # Conservative start (recommended):
    locust -f load_test_ebay_wrapper.py --host=http://localhost:8000 \
           --users 10 --spawn-rate 2 --run-time 2m --headless

Requirements:
    - FlexiNexus server running on localhost:8000
    - eBay API credentials configured in .env
    - PostgreSQL database running
    - Redis cache (optional but recommended)

Safety:
    - Starts with low load to avoid hitting eBay API rate limits
    - Uses realistic test data
    - Monitors error rates
    - Respects rate limiting
"""

import json
import random
import time
from datetime import datetime
from typing import Dict, Any

from locust import HttpUser, task, between, events
from locust.runners import MasterRunner, WorkerRunner

# ============================================================================
# TEST DATA
# ============================================================================

# Sample eBay items for testing
SAMPLE_EBAY_ITEMS = [
    {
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
    },
    {
        "item_id": "v1|234567890123|0",
        "title": "Sony WH-1000XM5 Wireless Noise Cancelling Headphones Black",
        "category_id": "112529",
        "category_name": "Headphones",
        "price": 399.99,
        "currency": "USD",
        "condition": "New",
        "quantity": 25,
        "sku": "SONY-WH1000XM5-BLACK",
        "upc": "027242920583",
        "brand": "Sony",
        "mpn": "WH1000XM5/B"
    },
    {
        "item_id": "v1|345678901234|0",
        "title": "Samsung 65-Inch QLED 4K Smart TV QN65Q80C",
        "category_id": "11071",
        "category_name": "Televisions",
        "price": 1499.99,
        "currency": "USD",
        "condition": "New",
        "quantity": 5,
        "sku": "SAMSUNG-QN65Q80C",
        "upc": "887276720234",
        "brand": "Samsung",
        "mpn": "QN65Q80CAFXZA"
    },
    {
        "item_id": "v1|456789012345|0",
        "title": "Nike Air Max 270 Men's Running Shoes Size 10 Black White",
        "category_id": "15709",
        "category_name": "Athletic Shoes",
        "price": 149.99,
        "currency": "USD",
        "condition": "New",
        "quantity": 50,
        "sku": "NIKE-AIRMAX270-10-BW",
        "upc": "193151694478",
        "brand": "Nike",
        "mpn": "AH8050-002"
    },
    {
        "item_id": "v1|567890123456|0",
        "title": "KitchenAid Artisan Stand Mixer 5-Quart Empire Red",
        "category_id": "20667",
        "category_name": "Mixers",
        "price": 429.99,
        "currency": "USD",
        "condition": "New",
        "quantity": 15,
        "sku": "KITCHENAID-KSM150PSER",
        "upc": "883049370927",
        "brand": "KitchenAid",
        "mpn": "KSM150PSER"
    }
]

# Target marketplaces for mapping
TARGET_MARKETPLACES = ["amazon", "shopify"]

# ============================================================================
# METRICS TRACKING
# ============================================================================

# Global metrics storage
metrics = {
    "total_requests": 0,
    "successful_requests": 0,
    "failed_requests": 0,
    "health_checks": 0,
    "recommendations": 0,
    "previews": 0,
    "publishes": 0,
    "response_times": [],
    "errors": []
}

@events.test_start.add_listener
def on_test_start(environment, **kwargs):
    """Initialize test."""
    print("=" * 80)
    print("🚀 Starting eBay Inventory Wrapper Load Test")
    print("=" * 80)
    print(f"Target: {environment.host}")
    print(f"Users: {environment.runner.target_user_count if hasattr(environment.runner, 'target_user_count') else 'N/A'}")
    print(f"Test Data: {len(SAMPLE_EBAY_ITEMS)} sample eBay items")
    print("=" * 80)

@events.test_stop.add_listener
def on_test_stop(environment, **kwargs):
    """Print final report."""
    print("\n" + "=" * 80)
    print("📊 LOAD TEST RESULTS")
    print("=" * 80)
    print(f"Total Requests: {metrics['total_requests']}")
    print(f"Successful: {metrics['successful_requests']}")
    print(f"Failed: {metrics['failed_requests']}")
    print(f"Success Rate: {(metrics['successful_requests'] / max(metrics['total_requests'], 1)) * 100:.2f}%")
    print("-" * 80)
    print(f"Health Checks: {metrics['health_checks']}")
    print(f"Recommendations: {metrics['recommendations']}")
    print(f"Previews: {metrics['previews']}")
    print(f"Publishes: {metrics['publishes']}")
    print("-" * 80)
    
    if metrics['response_times']:
        sorted_times = sorted(metrics['response_times'])
        p50 = sorted_times[len(sorted_times) // 2]
        p95 = sorted_times[int(len(sorted_times) * 0.95)]
        p99 = sorted_times[int(len(sorted_times) * 0.99)]
        print(f"Response Time p50: {p50:.2f}ms")
        print(f"Response Time p95: {p95:.2f}ms")
        print(f"Response Time p99: {p99:.2f}ms")
    
    if metrics['errors']:
        print("-" * 80)
        print("Top Errors:")
        error_counts = {}
        for error in metrics['errors']:
            error_counts[error] = error_counts.get(error, 0) + 1
        for error, count in sorted(error_counts.items(), key=lambda x: x[1], reverse=True)[:5]:
            print(f"  {count}x: {error}")
    
    print("=" * 80)

# ============================================================================
# LOAD TEST USER
# ============================================================================

class EbayInventoryUser(HttpUser):
    """
    Simulated user for eBay Inventory Wrapper load testing.
    
    Performs realistic workflows:
    1. Health check (10% of requests)
    2. Get recommendations (60% of requests)
    3. Preview mapping (25% of requests)
    4. Publish mapping (5% of requests)
    """
    
    # Wait between 1-3 seconds between tasks (realistic user behavior)
    wait_time = between(1, 3)
    
    def on_start(self):
        """Initialize user session."""
        self.item_index = 0
        self.last_recommendation = None
    
    @task(10)
    def health_check(self):
        """Health check endpoint (10% of requests)."""
        start_time = time.time()
        
        with self.client.get(
            "/connectors/ebay/health",
            catch_response=True,
            name="/connectors/ebay/health"
        ) as response:
            elapsed = (time.time() - start_time) * 1000
            metrics['total_requests'] += 1
            metrics['health_checks'] += 1
            metrics['response_times'].append(elapsed)
            
            if response.status_code == 200:
                metrics['successful_requests'] += 1
                response.success()
            else:
                metrics['failed_requests'] += 1
                error_msg = f"Health check failed: {response.status_code}"
                metrics['errors'].append(error_msg)
                response.failure(error_msg)
    
    @task(60)
    def get_recommendations(self):
        """Get mapping recommendations (60% of requests)."""
        start_time = time.time()
        
        # Select random eBay item
        ebay_item = random.choice(SAMPLE_EBAY_ITEMS)
        target_marketplace = random.choice(TARGET_MARKETPLACES)
        
        payload = {
            "ebay_item": ebay_item,
            "target_marketplace": target_marketplace,
            "max_recommendations": 5,
            "min_confidence": 0.7
        }
        
        with self.client.post(
            "/connectors/ebay/recommend",
            json=payload,
            catch_response=True,
            name="/connectors/ebay/recommend"
        ) as response:
            elapsed = (time.time() - start_time) * 1000
            metrics['total_requests'] += 1
            metrics['recommendations'] += 1
            metrics['response_times'].append(elapsed)
            
            if response.status_code == 200:
                metrics['successful_requests'] += 1
                try:
                    data = response.json()
                    if data.get("recommendations"):
                        self.last_recommendation = data["recommendations"][0]
                    response.success()
                except Exception as e:
                    metrics['failed_requests'] += 1
                    error_msg = f"Invalid JSON response: {str(e)}"
                    metrics['errors'].append(error_msg)
                    response.failure(error_msg)
            else:
                metrics['failed_requests'] += 1
                error_msg = f"Recommendation failed: {response.status_code}"
                metrics['errors'].append(error_msg)
                response.failure(error_msg)
    
    @task(25)
    def preview_mapping(self):
        """Preview mapping (25% of requests)."""
        if not self.last_recommendation:
            # Skip if no recommendation available
            return
        
        start_time = time.time()
        
        ebay_item = random.choice(SAMPLE_EBAY_ITEMS)
        
        payload = {
            "ebay_item": ebay_item,
            "target_product": self.last_recommendation.get("target_product", {}),
            "mapping_config": {
                "auto_sync": False,
                "validate_compliance": True
            }
        }
        
        with self.client.post(
            "/connectors/ebay/preview",
            json=payload,
            catch_response=True,
            name="/connectors/ebay/preview"
        ) as response:
            elapsed = (time.time() - start_time) * 1000
            metrics['total_requests'] += 1
            metrics['previews'] += 1
            metrics['response_times'].append(elapsed)
            
            if response.status_code == 200:
                metrics['successful_requests'] += 1
                response.success()
            else:
                metrics['failed_requests'] += 1
                error_msg = f"Preview failed: {response.status_code}"
                metrics['errors'].append(error_msg)
                response.failure(error_msg)
    
    @task(5)
    def publish_mapping(self):
        """Publish mapping (5% of requests - lowest priority)."""
        # NOTE: This is commented out by default to avoid actually publishing
        # to production eBay. Uncomment only for testing in sandbox environment.
        pass
        
        # Uncomment below for sandbox testing:
        # if not self.last_recommendation:
        #     return
        # 
        # start_time = time.time()
        # 
        # ebay_item = random.choice(SAMPLE_EBAY_ITEMS)
        # 
        # payload = {
        #     "ebay_item": ebay_item,
        #     "target_product": self.last_recommendation.get("target_product", {}),
        #     "mapping_config": {
        #         "auto_sync": False,
        #         "validate_compliance": True
        #     },
        #     "confirm": True  # Required for publish
        # }
        # 
        # with self.client.post(
        #     "/connectors/ebay/publish",
        #     json=payload,
        #     catch_response=True,
        #     name="/connectors/ebay/publish"
        # ) as response:
        #     elapsed = (time.time() - start_time) * 1000
        #     metrics['total_requests'] += 1
        #     metrics['publishes'] += 1
        #     metrics['response_times'].append(elapsed)
        #     
        #     if response.status_code == 200:
        #         metrics['successful_requests'] += 1
        #         response.success()
        #     else:
        #         metrics['failed_requests'] += 1
        #         error_msg = f"Publish failed: {response.status_code}"
        #         metrics['errors'].append(error_msg)
        #         response.failure(error_msg)

