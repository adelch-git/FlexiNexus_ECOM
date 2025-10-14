#!/usr/bin/env python3
"""
🔍 BOAMP API Discovery Script

Découvre automatiquement les endpoints de l'API BOAMP pour intégration zero-config.

API BOAMP v2 (DILA):
- Marchés publics français
- Appels d'offres
- Attributions de marchés
"""

import asyncio
import json
import logging
import sys
import time
from datetime import datetime
from typing import Dict, Any, List, Optional
import httpx

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("boamp_discovery")

# BOAMP API endpoints candidates
BOAMP_BASE_URLS = [
    "https://www.data.gouv.fr/api/2/datasets/boamp",
    "https://api.dila.premier-ministre.gouv.fr/opendata/boamp",
    "https://echanges.dila.gouv.fr/OPENDATA/BOAMP",
]

# Known BOAMP data endpoints
BOAMP_DATA_ENDPOINTS = [
    "/api/records/1.0/search/",  # Possible endpoint
    "/api/explore/v2.1/catalog/datasets/boamp/records",  # Possible endpoint
]


async def discover_boamp_endpoints():
    """Découvre les endpoints disponibles de l'API BOAMP"""
    
    logger.info("=" * 80)
    logger.info("🔍 BOAMP API DISCOVERY - PHASE 1")
    logger.info("=" * 80)
    
    results = {
        "timestamp": datetime.now().isoformat(),
        "base_urls_tested": [],
        "working_endpoints": [],
        "sample_responses": {}
    }
    
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
        
        # Test 1: data.gouv.fr BOAMP dataset
        logger.info("\n📍 Testing data.gouv.fr BOAMP dataset...")
        
        try:
            url = "https://www.data.gouv.fr/api/1/datasets/boamp/"
            logger.info(f"   Trying: {url}")
            
            response = await client.get(url)
            logger.info(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"   ✅ Dataset found!")
                logger.info(f"   Title: {data.get('title', 'N/A')}")
                logger.info(f"   Resources: {len(data.get('resources', []))}")
                
                # Check resources
                resources = data.get('resources', [])
                if resources:
                    logger.info(f"\n   📦 Resources available:")
                    for i, res in enumerate(resources[:5], 1):
                        logger.info(f"      {i}. {res.get('title', 'N/A')}")
                        logger.info(f"         Format: {res.get('format', 'N/A')}")
                        logger.info(f"         URL: {res.get('url', 'N/A')[:80]}...")
                
                results["working_endpoints"].append({
                    "url": url,
                    "status": "success",
                    "type": "dataset_metadata",
                    "resources_count": len(resources)
                })
                
                # Try to get actual data from first resource
                if resources:
                    data_url = resources[0].get('url')
                    if data_url and 'json' in resources[0].get('format', '').lower():
                        logger.info(f"\n   📡 Fetching sample data from: {data_url[:80]}...")
                        try:
                            data_response = await client.get(data_url)
                            if data_response.status_code == 200:
                                sample_data = data_response.json()
                                logger.info(f"   ✅ Sample data retrieved!")
                                logger.info(f"   Type: {type(sample_data)}")
                                
                                if isinstance(sample_data, list):
                                    logger.info(f"   Records: {len(sample_data)}")
                                    if sample_data:
                                        logger.info(f"   Sample record keys: {list(sample_data[0].keys())[:10]}")
                                        results["sample_responses"]["boamp_record"] = sample_data[0]
                                elif isinstance(sample_data, dict):
                                    logger.info(f"   Keys: {list(sample_data.keys())}")
                                    results["sample_responses"]["boamp_data"] = sample_data
                        except Exception as e:
                            logger.warning(f"   ⚠️  Could not fetch data: {e}")
        
        except Exception as e:
            logger.warning(f"   ❌ Failed: {e}")
            results["base_urls_tested"].append({
                "url": url,
                "status": "failed",
                "error": str(e)
            })
        
        # Test 2: OpenDataSoft BOAMP
        logger.info("\n📍 Testing OpenDataSoft BOAMP API...")
        
        try:
            # OpenDataSoft hosts many French open data APIs
            url = "https://data.economie.gouv.fr/api/records/1.0/search/"
            params = {
                "dataset": "boamp",
                "rows": 5,
                "sort": "-dateparution"
            }
            
            logger.info(f"   Trying: {url}")
            logger.info(f"   Params: {params}")
            
            response = await client.get(url, params=params)
            logger.info(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"   ✅ API endpoint working!")
                
                if 'records' in data:
                    records = data['records']
                    logger.info(f"   Records found: {len(records)}")
                    logger.info(f"   Total available: {data.get('nhits', 'N/A')}")
                    
                    if records:
                        sample_record = records[0]
                        logger.info(f"\n   📋 Sample Record:")
                        logger.info(f"      Keys: {list(sample_record.keys())}")
                        
                        if 'fields' in sample_record:
                            fields = sample_record['fields']
                            logger.info(f"      Fields: {list(fields.keys())[:10]}")
                            
                            # Show interesting fields
                            for key in ['objet', 'objetmarche', 'denominationsociale', 'dateprevisionnelle']:
                                if key in fields:
                                    value = str(fields[key])[:100]
                                    logger.info(f"      {key}: {value}...")
                        
                        results["sample_responses"]["boamp_record_opendatasoft"] = sample_record
                
                results["working_endpoints"].append({
                    "url": url,
                    "status": "success",
                    "type": "api_search",
                    "records_available": data.get('nhits', 0)
                })
        
        except Exception as e:
            logger.warning(f"   ❌ Failed: {e}")
            results["base_urls_tested"].append({
                "url": url,
                "status": "failed",
                "error": str(e)
            })
        
        # Test 3: Direct DILA BOAMP
        logger.info("\n📍 Testing Direct DILA BOAMP...")
        
        try:
            url = "https://echanges.dila.gouv.fr/OPENDATA/BOAMP/"
            logger.info(f"   Trying: {url}")
            
            response = await client.get(url)
            logger.info(f"   Status: {response.status_code}")
            
            if response.status_code == 200:
                content = response.text[:500]
                logger.info(f"   ✅ Endpoint accessible!")
                logger.info(f"   Content type: {response.headers.get('content-type')}")
                logger.info(f"   Preview: {content[:200]}...")
                
                results["working_endpoints"].append({
                    "url": url,
                    "status": "success",
                    "type": "data_directory",
                    "content_type": response.headers.get('content-type')
                })
        
        except Exception as e:
            logger.warning(f"   ❌ Failed: {e}")
    
    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("📊 DISCOVERY SUMMARY")
    logger.info("=" * 80)
    logger.info(f"Working endpoints: {len(results['working_endpoints'])}")
    
    for endpoint in results['working_endpoints']:
        logger.info(f"   ✅ {endpoint['url'][:60]}...")
        logger.info(f"      Type: {endpoint['type']}")
    
    # Save results
    output_file = "boamp_discovery_results.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False, default=str)
    
    logger.info(f"\n💾 Results saved to: {output_file}")
    
    return results


async def test_boamp_search():
    """Test une recherche réelle sur l'API BOAMP"""
    
    logger.info("\n" + "=" * 80)
    logger.info("🔍 BOAMP API SEARCH TEST")
    logger.info("=" * 80)
    
    # Using OpenDataSoft endpoint (most reliable)
    url = "https://data.economie.gouv.fr/api/records/1.0/search/"
    
    test_queries = [
        {"q": "informatique", "description": "IT contracts"},
        {"q": "fourniture", "description": "Supplies"},
        {"q": "travaux", "description": "Construction work"},
    ]
    
    results = []
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        for test in test_queries:
            query = test["q"]
            description = test["description"]
            
            logger.info(f"\n📍 Testing query: '{query}' ({description})")
            
            params = {
                "dataset": "boamp",
                "q": query,
                "rows": 3,
                "sort": "-dateparution"
            }
            
            try:
                start_time = time.time()
                response = await client.get(url, params=params)
                elapsed = time.time() - start_time
                
                logger.info(f"   Status: {response.status_code}")
                logger.info(f"   Time: {elapsed:.2f}s")
                
                if response.status_code == 200:
                    data = response.json()
                    records = data.get('records', [])
                    total = data.get('nhits', 0)
                    
                    logger.info(f"   ✅ Found: {total} total matches")
                    logger.info(f"   Returned: {len(records)} records")
                    
                    if records:
                        for i, record in enumerate(records, 1):
                            fields = record.get('fields', {})
                            objet = fields.get('objet', fields.get('objetmarche', 'N/A'))
                            logger.info(f"      {i}. {objet[:80]}...")
                    
                    results.append({
                        "query": query,
                        "status": "success",
                        "total_matches": total,
                        "records_returned": len(records),
                        "elapsed_seconds": elapsed
                    })
                else:
                    logger.warning(f"   ❌ HTTP {response.status_code}")
                    results.append({
                        "query": query,
                        "status": "failed",
                        "http_code": response.status_code
                    })
            
            except Exception as e:
                logger.error(f"   ❌ Error: {e}")
                results.append({
                    "query": query,
                    "status": "error",
                    "error": str(e)
                })
    
    logger.info("\n" + "=" * 80)
    logger.info("✅ SEARCH TEST COMPLETED")
    logger.info("=" * 80)
    
    # Save search results
    with open("boamp_search_test_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    return results


async def main():
    """Main execution"""
    
    logger.info("🚀 Starting BOAMP API Discovery...")
    logger.info("=" * 80)
    
    try:
        # Phase 1: Discover endpoints
        discovery_results = await discover_boamp_endpoints()
        
        # Phase 2: Test search functionality
        search_results = await test_boamp_search()
        
        logger.info("\n" + "=" * 80)
        logger.info("🎉 BOAMP DISCOVERY COMPLETED SUCCESSFULLY!")
        logger.info("=" * 80)
        logger.info(f"Working endpoints: {len(discovery_results['working_endpoints'])}")
        logger.info(f"Search tests: {len(search_results)}")
        
        return 0
    
    except Exception as e:
        logger.error(f"❌ CRITICAL ERROR: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)

