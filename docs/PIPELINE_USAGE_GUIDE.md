# 📘 E2E Ontology Pipeline - Usage Guide

**Version**: 2.0 (Sprint 2 Complete)
**Last Updated**: 2025-10-07
**Status**: ✅ Production-Ready

---

## 📋 Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Pipeline Architecture](#pipeline-architecture)
4. [Configuration](#configuration)
5. [Usage Examples](#usage-examples)
6. [Error Handling](#error-handling)
7. [Performance Optimization](#performance-optimization)
8. [Troubleshooting](#troubleshooting)

---

## Overview

The E2E Ontology Pipeline automatically generates validated ontologies from any API in **<5 minutes**.

### What It Does

```
API URL → Discovery → Sampling → Bridge → Ontology Generation → LLM Enhancement → YAML Files → Validation
```

### Key Features

- ✅ **100% Real APIs** - No mocks or simulations
- ✅ **Auto-Detection** - Detects REST/GraphQL APIs automatically
- ✅ **ML-Powered** - Uses machine learning for concept extraction
- ✅ **LLM Enhancement** - GPT-4 validation and synonym expansion
- ✅ **Empirical Validation** - Precision/Recall/F1 metrics
- ✅ **Production-Ready** - Enterprise-grade error handling

---

## Quick Start

### Prerequisites

```bash
# Required environment variables
GITHUB_API_TOKEN=your_github_token_here  # For GitHub API testing
LLM_API_KEY=your_openai_key_here         # For LLM enhancement
```

### Basic Usage

```python
import asyncio
from app.bridge.e2e_ontology_pipeline import (
    OntologyGenerationPipeline,
    PipelineConfig
)

async def generate_ontology():
    # 1. Configure pipeline
    config = PipelineConfig(
        enable_llm_enhancement=True,
        enable_validation=True,
        total_timeout_s=300.0,  # 5 minutes
    )

    # 2. Create pipeline
    pipeline = OntologyGenerationPipeline(config=config)

    # 3. Generate ontology
    result = await pipeline.generate_ontology(
        api_url="https://api.github.com",
        auth_config={"bearer_token": "your_token"},
        platform_name="github",
    )

    # 4. Check results
    print(f"Status: {result.status.value}")
    print(f"Concepts: {result.final_concepts_count}")
    print(f"Quality: {result.avg_concept_quality:.1%}")
    print(f"Output: {result.ontology_yaml_path}")

# Run
asyncio.run(generate_ontology())
```

### Expected Output

```
✅ Status: success
✅ Duration: 187.3s
✅ Concepts: 47
✅ Quality: 87.3%
✅ Output: /tmp/ontology_github_20251007/
```

---

## Pipeline Architecture

### 7-Stage Pipeline

```mermaid
graph LR
    A[API URL] --> B[Stage 1: Discovery]
    B --> C[Stage 2: Sampling]
    C --> D[Stage 3: Bridge]
    D --> E[Stage 4: Ontology Generation]
    E --> F[Stage 5: LLM Enhancement]
    F --> G[Stage 6: YAML Writing]
    G --> H[Stage 7: Validation]
    H --> I[Validated YAML]
```

### Stage Details

| Stage | Input | Output | Duration | Purpose |
|-------|-------|--------|----------|---------|
| **1. Discovery** | API URL | Endpoints list | ~5-10s | Discover all API endpoints |
| **2. Sampling** | Endpoints | Sample data | ~10-30s | Collect real data samples |
| **3. Bridge** | Samples | Products | ~1-2s | Convert to product format |
| **4. Ontology Gen** | Products | Concepts | ~5-15s | Extract concepts (ML) |
| **5. LLM Enhancement** | Concepts | Enhanced concepts | ~30-60s | Validate & enrich (GPT-4) |
| **6. YAML Writing** | Enhanced concepts | YAML files | ~1-2s | Write to files |
| **7. Validation** | YAML files | Metrics | ~10-30s | Validate with test queries |

---

## Configuration

### PipelineConfig Options

```python
from app.bridge.e2e_ontology_pipeline import PipelineConfig

config = PipelineConfig(
    # Discovery (Stage 1)
    discovery_timeout_s=30.0,              # Timeout for API discovery
    enable_discovery_docs=True,            # Include API documentation

    # Sampling (Stage 2)
    max_endpoints_to_sample=5,             # Limit endpoints (faster)
    samples_per_endpoint=10,               # Samples per endpoint
    sampling_timeout_s=60.0,               # Timeout for sampling
    max_concurrent_requests=3,             # Parallel requests limit

    # Bridge (Stage 3)
    include_field_samples=True,            # Include field-level products
    extract_nested_objects=True,           # Extract nested structures

    # Ontology Generation (Stage 4)
    max_concepts=200,                      # Maximum concepts to generate
    min_concept_frequency=2,               # Minimum concept frequency
    min_concept_confidence=0.6,            # Minimum confidence score
    use_ml_clustering=True,                # Use ML clustering
    use_embeddings=True,                   # Use embeddings (slower)

    # LLM Enhancement (Stage 5)
    enable_llm_enhancement=True,           # Enable GPT-4 enhancement
    llm_provider="openai",                 # LLM provider
    llm_model="gpt-4o-mini",              # LLM model
    llm_api_key="your_key",               # LLM API key
    batch_size=5,                          # Concepts per LLM batch

    # YAML Writing (Stage 6)
    max_keywords_per_concept=10,           # Max keywords per concept
    max_synonyms_per_concept=10,           # Max synonyms per concept
    min_concept_quality=0.5,               # Filter low-quality concepts

    # Validation (Stage 7)
    enable_validation=True,                # Enable empirical validation

    # Overall
    total_timeout_s=300.0,                 # Total pipeline timeout (5 min)
)
```

### Performance Profiles

#### Fast Profile (Development)
```python
config = PipelineConfig(
    max_endpoints_to_sample=2,
    samples_per_endpoint=3,
    enable_llm_enhancement=False,
    enable_validation=False,
    use_embeddings=False,
    total_timeout_s=60.0,  # 1 minute
)
```

#### Balanced Profile (Recommended)
```python
config = PipelineConfig(
    max_endpoints_to_sample=5,
    samples_per_endpoint=10,
    enable_llm_enhancement=True,
    enable_validation=True,
    total_timeout_s=300.0,  # 5 minutes
)
```

#### High-Quality Profile (Production)
```python
config = PipelineConfig(
    max_endpoints_to_sample=10,
    samples_per_endpoint=20,
    enable_llm_enhancement=True,
    llm_model="gpt-4",  # Better quality
    enable_validation=True,
    use_embeddings=True,
    total_timeout_s=600.0,  # 10 minutes
)
```

---

## Usage Examples

### Example 1: GitHub API

```python
config = PipelineConfig(
    enable_llm_enhancement=True,
    enable_validation=True,
)

pipeline = OntologyGenerationPipeline(config=config)

result = await pipeline.generate_ontology(
    api_url="https://api.github.com",
    auth_config={"bearer_token": os.getenv("GITHUB_API_TOKEN")},
    platform_name="github",
    output_dir=Path("./ontologies/github"),
)
```

### Example 2: Shopify API

```python
result = await pipeline.generate_ontology(
    api_url="https://your-store.myshopify.com/admin/api/2024-10",
    auth_config={
        "headers": {
            "X-Shopify-Access-Token": os.getenv("SHOPIFY_ACCESS_TOKEN")
        }
    },
    platform_name="shopify",
)
```

### Example 3: Stripe API

```python
result = await pipeline.generate_ontology(
    api_url="https://api.stripe.com/v1",
    auth_config={"bearer_token": os.getenv("STRIPE_API_KEY")},
    platform_name="stripe",
)
```

### Example 4: Progress Tracking

```python
def progress_callback(progress):
    print(
        f"Stage: {progress.current_stage.value} | "
        f"Progress: {progress.progress_pct:.1f}% | "
        f"Elapsed: {progress.elapsed_time_s:.1f}s"
    )

result = await pipeline.generate_ontology(
    api_url="https://api.github.com",
    auth_config={"bearer_token": token},
    platform_name="github",
    progress_callback=progress_callback,
)
```

---

## Error Handling

### Error Scenarios

The pipeline handles various error scenarios gracefully:

#### 1. Authentication Errors
```python
# Invalid token
result = await pipeline.generate_ontology(
    api_url="https://api.github.com",
    auth_config={"bearer_token": "invalid_token"},
)

# Result:
# status: FAILED
# errors: ["Discovery failed: 401 Unauthorized"]
```

#### 2. Timeout Errors
```python
# Very short timeout
config = PipelineConfig(total_timeout_s=1.0)

result = await pipeline.generate_ontology(...)

# Result:
# status: FAILED
# errors: ["Pipeline timeout (1.0s)"]
```

#### 3. Invalid API URL
```python
result = await pipeline.generate_ontology(
    api_url="https://invalid-domain-12345.com",
)

# Result:
# status: FAILED
# errors: ["Discovery failed: Connection timeout"]
```

### Error Recovery

The pipeline uses **resilience utilities** for production-grade error handling:

#### Retry Logic
```python
from app.utils.resilience import with_retry

@with_retry(max_retries=3, initial_delay_s=2.0)
async def fetch_data():
    # Automatically retries on transient errors
    # (timeouts, rate limits, network issues)
    ...
```

#### Circuit Breaker
```python
from app.utils.resilience import get_circuit_breaker

breaker = get_circuit_breaker("api_calls")

result = await breaker.call(fetch_data)
# Blocks requests if service is failing
# Automatically tests recovery
```

#### Fallback Strategy
```python
from app.utils.resilience import with_fallback

result = await with_fallback(
    primary=lambda: fetch_from_llm(),
    fallback=lambda: fetch_from_ml(),
    context="concept_enhancement"
)
```

---

## Performance Optimization

### Tips for Faster Execution

1. **Reduce Sampling**
   ```python
   config.max_endpoints_to_sample = 3
   config.samples_per_endpoint = 5
   ```

2. **Disable Optional Stages**
   ```python
   config.enable_llm_enhancement = False
   config.enable_validation = False
   ```

3. **Use Faster LLM Model**
   ```python
   config.llm_model = "gpt-4o-mini"  # vs "gpt-4"
   ```

4. **Disable Embeddings**
   ```python
   config.use_embeddings = False
   ```

5. **Increase Concurrency**
   ```python
   config.max_concurrent_requests = 5  # Faster sampling
   ```

### Performance Targets

| Profile | Duration | Concepts | Quality |
|---------|----------|----------|---------|
| Fast | 30-60s | 20-50 | 70-80% |
| Balanced | 3-5 min | 50-100 | 85-90% |
| High-Quality | 5-10 min | 100-200 | 90-95% |

---

## Troubleshooting

### Common Issues

#### Issue 1: "Discovery failed: 401 Unauthorized"
**Cause**: Invalid or missing authentication token

**Solution**:
```python
# Check your token
print(os.getenv("GITHUB_API_TOKEN"))  # Should not be None

# Verify token format
auth_config = {"bearer_token": f"ghp_..."}  # GitHub token format
```

#### Issue 2: "Pipeline timeout"
**Cause**: Timeout too short or API too slow

**Solution**:
```python
# Increase timeout
config.total_timeout_s = 600.0  # 10 minutes

# Or reduce work
config.max_endpoints_to_sample = 3
```

#### Issue 3: "No concepts generated"
**Cause**: Insufficient samples or low-quality data

**Solution**:
```python
# Increase sampling
config.samples_per_endpoint = 20

# Lower thresholds
config.min_concept_frequency = 1
config.min_concept_confidence = 0.4
```

#### Issue 4: "LLM enhancement failed"
**Cause**: Invalid LLM API key or rate limit

**Solution**:
```python
# Check LLM key
print(os.getenv("LLM_API_KEY"))

# Use fallback (disable LLM)
config.enable_llm_enhancement = False
```

### Debug Mode

Enable detailed logging:

```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# Run pipeline
result = await pipeline.generate_ontology(...)
```

---

## Output Format

### YAML Files Generated

```
ontology_<platform>_<timestamp>/
├── concepts.yml          # Core concepts (products, resources)
├── mapping.yml           # Field mappings (API → concepts)
├── synonyms.yml          # Synonyms and keywords
└── report.json          # Generation report (metrics)
```

### concepts.yml Example

```yaml
concepts:
  repository:
    name: Repository
    category: resource
    description: Git repository resource
    keywords:
      - repository
      - repo
      - project
    synonyms:
      - code repository
      - git repo
      - source code
    quality_score: 0.92
    source: ml_clustering + llm_validation
```

### Validation Report

```json
{
  "avg_precision": 0.89,
  "avg_recall": 0.85,
  "avg_f1_score": 0.87,
  "test_queries": 12,
  "queries_passed": 10,
  "queries_failed": 2
}
```

---

## Best Practices

### 1. Always Use Authentication
```python
# ✅ Good
auth_config = {"bearer_token": os.getenv("API_TOKEN")}

# ❌ Bad (may hit rate limits)
auth_config = None
```

### 2. Set Realistic Timeouts
```python
# ✅ Good (5 minutes for production)
config.total_timeout_s = 300.0

# ❌ Bad (too short)
config.total_timeout_s = 10.0
```

### 3. Enable LLM for Production
```python
# ✅ Good (high quality)
config.enable_llm_enhancement = True
config.enable_validation = True

# ⚠️ OK for dev only
config.enable_llm_enhancement = False
```

### 4. Monitor Progress
```python
# ✅ Good (visibility)
result = await pipeline.generate_ontology(
    ...,
    progress_callback=lambda p: print(f"{p.progress_pct:.0f}%")
)
```

### 5. Handle Errors Gracefully
```python
# ✅ Good
if result.status == PipelineStatus.FAILED:
    logger.error(f"Pipeline failed: {result.errors}")
    # Take action (retry, alert, fallback)
```

---

## API Reference

See [API Documentation](./API_REFERENCE.md) for detailed API reference.

---

## Support

- **Issues**: [GitHub Issues](https://github.com/youraccount/gift-genie/issues)
- **Documentation**: [Full Docs](https://docs.gift-genie.com)
- **Contact**: support@gift-genie.com

---

**Last Updated**: 2025-10-07
**Version**: 2.0 (Sprint 2 Complete)
**Status**: ✅ Production-Ready
