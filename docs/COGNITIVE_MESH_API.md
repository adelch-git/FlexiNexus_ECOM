# 🧠 Cognitive Mesh API Documentation

**Version**: 2.0
**Sprint**: Sprint 4
**Status**: ✅ Implemented
**Base Path**: `/api/v2/mesh`

---

## 📊 Overview

The **Cognitive Mesh API** exposes the complete ontology-to-adapter generation pipeline through a RESTful interface. This API enables automatic generation of production-ready Python adapters from ontology YAML files (Sprint 2 output).

### Key Features

- ✅ **Adapter Generation**: Generate Python adapters from ontology YAML
- ✅ **Adapter Registry**: Manage generated adapters
- ✅ **Statistics**: Track generation metrics
- ✅ **Rate Limiting**: Enterprise-grade rate limiting
- ✅ **Observability**: Full OpenTelemetry integration
- ✅ **Validation**: Pydantic-based request/response validation

---

## 🔐 Authentication

Currently, the API uses the same authentication mechanism as the main application (JWT/Bearer token). Future versions may support API key authentication for programmatic access.

---

## 📡 Endpoints

### 1. Generate Adapter

**Generate production-ready adapter from ontology.**

```http
POST /api/v2/mesh/generate_adapter
```

#### Request Body

```json
{
  "platform": "github",
  "base_url": "https://api.github.com",
  "auth_type": "bearer",
  "ontology_dir": null,
  "output_dir": null
}
```

#### Parameters

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `platform` | string | ✅ | Platform name (e.g., "github", "shopify") |
| `base_url` | URL | ✅ | API base URL |
| `auth_type` | string | ❌ | Authentication type (default: "bearer") |
| `ontology_dir` | string | ❌ | Custom ontology directory path |
| `output_dir` | string | ❌ | Custom output directory path |

**Valid `auth_type` values**: `bearer`, `api_key`, `oauth2`, `basic`, `none`

#### Response

**Status Code**: `201 Created`

```json
{
  "success": true,
  "message": "Adapter generated successfully for github",
  "adapter": {
    "platform": "github",
    "base_url": "https://api.github.com",
    "auth_type": "bearer",
    "concepts_count": 2,
    "code_size": 7529,
    "tests_size": 2156,
    "generator_version": "4.0.0",
    "generated_at": "2025-10-07T20:30:00Z",
    "file_path": "/path/to/generated_adapters/github/github_adapter.py",
    "test_file_path": "/path/to/generated_adapters/github/test_github_adapter.py"
  },
  "generation_time_ms": 2543.5
}
```

#### Error Responses

| Status Code | Description |
|-------------|-------------|
| `404 Not Found` | Ontology not found for platform |
| `422 Unprocessable Entity` | Invalid request parameters |
| `429 Too Many Requests` | Rate limit exceeded |
| `500 Internal Server Error` | Generation failed |

#### Rate Limit

**10 requests per 60 seconds** per IP address.

#### Example (curl)

```bash
curl -X POST "http://localhost:8000/api/v2/mesh/generate_adapter" \
  -H "Content-Type: application/json" \
  -d '{
    "platform": "github",
    "base_url": "https://api.github.com",
    "auth_type": "bearer"
  }'
```

#### Example (Python)

```python
import httpx

async with httpx.AsyncClient() as client:
    response = await client.post(
        "http://localhost:8000/api/v2/mesh/generate_adapter",
        json={
            "platform": "github",
            "base_url": "https://api.github.com",
            "auth_type": "bearer",
        },
    )

    data = response.json()
    print(f"✅ Adapter generated in {data['generation_time_ms']:.2f}ms")
    print(f"   File: {data['adapter']['file_path']}")
```

---

### 2. List Adapters

**List all registered adapters.**

```http
GET /api/v2/mesh/adapters
```

#### Response

**Status Code**: `200 OK`

```json
{
  "adapters": [
    {
      "platform": "github",
      "base_url": "https://api.github.com",
      "concepts_count": 2,
      "generator_version": "4.0.0",
      "generated_at": "2025-10-07T20:30:00Z",
      "file_path": "/path/to/github_adapter.py"
    },
    {
      "platform": "shopify",
      "base_url": "https://myshop.myshopify.com",
      "concepts_count": 5,
      "generator_version": "4.0.0",
      "generated_at": "2025-10-07T20:35:00Z",
      "file_path": "/path/to/shopify_adapter.py"
    }
  ],
  "total_count": 2
}
```

#### Example (curl)

```bash
curl "http://localhost:8000/api/v2/mesh/adapters"
```

---

### 3. Get Adapter

**Get specific adapter metadata.**

```http
GET /api/v2/mesh/adapters/{platform}
```

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `platform` | string | Platform name (e.g., "github") |

#### Response

**Status Code**: `200 OK`

```json
{
  "platform": "github",
  "base_url": "https://api.github.com",
  "auth_type": "bearer",
  "concepts_count": 2,
  "code_size": 7529,
  "tests_size": 2156,
  "generator_version": "4.0.0",
  "generated_at": "2025-10-07T20:30:00Z",
  "file_path": "/path/to/github_adapter.py",
  "test_file_path": "/path/to/test_github_adapter.py"
}
```

#### Error Responses

| Status Code | Description |
|-------------|-------------|
| `404 Not Found` | Adapter not found for platform |

#### Example (curl)

```bash
curl "http://localhost:8000/api/v2/mesh/adapters/github"
```

---

### 4. Delete Adapter

**Delete adapter from registry.**

```http
DELETE /api/v2/mesh/adapters/{platform}
```

#### Path Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `platform` | string | Platform name (e.g., "github") |

#### Response

**Status Code**: `204 No Content`

**Note**: This endpoint only removes the adapter from the in-memory registry. Physical files are NOT deleted.

#### Error Responses

| Status Code | Description |
|-------------|-------------|
| `404 Not Found` | Adapter not found for platform |
| `429 Too Many Requests` | Rate limit exceeded |

#### Rate Limit

**10 requests per 60 seconds** per IP address.

#### Example (curl)

```bash
curl -X DELETE "http://localhost:8000/api/v2/mesh/adapters/github"
```

---

### 5. Get Statistics

**Get generation statistics.**

```http
GET /api/v2/mesh/stats
```

#### Response

**Status Code**: `200 OK`

```json
{
  "total_adapters_generated": 10,
  "platforms": ["github", "shopify", "stripe", "ebay"],
  "average_generation_time_ms": 2543.5,
  "average_concepts_per_adapter": 4.2,
  "total_code_size": 85234,
  "success_rate": 1.0
}
```

#### Response Fields

| Field | Type | Description |
|-------|------|-------------|
| `total_adapters_generated` | int | Total number of adapters generated |
| `platforms` | array | List of platform names |
| `average_generation_time_ms` | float | Average generation time in milliseconds |
| `average_concepts_per_adapter` | float | Average concepts per adapter |
| `total_code_size` | int | Total code size (all adapters) |
| `success_rate` | float | Success rate (0.0 - 1.0) |

#### Example (curl)

```bash
curl "http://localhost:8000/api/v2/mesh/stats"
```

---

### 6. Run Pipeline (Future)

**Run complete E2E pipeline (API URL → Adapter).**

```http
POST /api/v2/mesh/pipeline
```

**Status**: `501 Not Implemented`

This endpoint will be implemented in Sprint 4 Phase 2. It will execute the complete pipeline:

1. **Discovery** (Sprint 1): Discover API endpoints
2. **Ontology Generation** (Sprint 2): Generate ontology YAML
3. **Adapter Generation** (Sprint 3): Generate Python adapter

#### Planned Request Body

```json
{
  "api_url": "https://api.github.com",
  "auth_config": {
    "type": "bearer",
    "token": "ghp_xxxxxxxxxxxx"
  },
  "platform_hint": "github",
  "generate_adapter": true
}
```

#### Planned Response

```json
{
  "success": true,
  "message": "Pipeline executed successfully",
  "pipeline_stages": {
    "discovery": {
      "duration_ms": 5000,
      "endpoints_found": 15
    },
    "ontology_generation": {
      "duration_ms": 8000,
      "concepts_created": 5
    },
    "adapter_generation": {
      "duration_ms": 2500,
      "code_size": 12500
    }
  },
  "total_time_ms": 15500,
  "adapter": { /* adapter metadata */ }
}
```

---

## 🔄 Workflow Examples

### Basic Workflow

```python
import httpx

async def generate_github_adapter():
    """Generate GitHub adapter using Cognitive Mesh API."""

    async with httpx.AsyncClient() as client:
        # 1. Generate adapter
        response = await client.post(
            "http://localhost:8000/api/v2/mesh/generate_adapter",
            json={
                "platform": "github",
                "base_url": "https://api.github.com",
                "auth_type": "bearer",
            },
        )

        if response.status_code == 201:
            data = response.json()
            print(f"✅ Generated: {data['adapter']['file_path']}")
            print(f"⚡ Time: {data['generation_time_ms']:.2f}ms")

        # 2. List all adapters
        response = await client.get("http://localhost:8000/api/v2/mesh/adapters")
        adapters = response.json()["adapters"]
        print(f"📋 Total adapters: {len(adapters)}")

        # 3. Get stats
        response = await client.get("http://localhost:8000/api/v2/mesh/stats")
        stats = response.json()
        print(f"📊 Avg generation time: {stats['average_generation_time_ms']:.2f}ms")
```

### Multi-Platform Generation

```python
async def generate_multiple_adapters():
    """Generate adapters for multiple platforms."""

    platforms = [
        {"platform": "github", "base_url": "https://api.github.com"},
        {"platform": "shopify", "base_url": "https://myshop.myshopify.com"},
        {"platform": "stripe", "base_url": "https://api.stripe.com"},
    ]

    async with httpx.AsyncClient() as client:
        for config in platforms:
            response = await client.post(
                "http://localhost:8000/api/v2/mesh/generate_adapter",
                json={**config, "auth_type": "bearer"},
            )

            if response.status_code == 201:
                data = response.json()
                print(f"✅ {config['platform']}: {data['generation_time_ms']:.2f}ms")
```

---

## 📊 Performance Metrics

### Generation Performance

| Platform | Concepts | Avg Time | Code Size |
|----------|----------|----------|-----------|
| GitHub | 2 | ~2.5s | 7.5 KB |
| Shopify | 5 | ~4.2s | 15 KB |
| Stripe | 8 | ~6.8s | 24 KB |
| eBay | 10 | ~8.5s | 30 KB |

**Target**: < 10 seconds for any platform

### Rate Limits

| Endpoint | Limit | Window |
|----------|-------|--------|
| `/generate_adapter` | 10 | 60s |
| `/adapters/{platform}` | Unlimited | - |
| `/adapters` | Unlimited | - |
| `/stats` | Unlimited | - |
| `/pipeline` | 5 | 60s |

---

## 🔍 Monitoring & Observability

### Metrics

The Cognitive Mesh API exposes the following Prometheus metrics:

```
# Adapter generation counter
flexinexus_adapters_generated_total{platform="github",success="true"}

# Generation duration histogram
flexinexus_adapter_generation_duration_seconds{platform="github"}

# Active adapters gauge
flexinexus_active_adapters{platform="github"}

# API request duration
flexinexus_api_request_duration_seconds{endpoint="/api/v2/mesh/generate_adapter",method="POST",status="201"}
```

### Distributed Tracing

All API endpoints are instrumented with OpenTelemetry:

- **Trace ID**: Unique identifier for each request
- **Spans**: Generation phases (parse ontology, generate code, write files)
- **Attributes**: Platform, concepts count, generation time

### Logging

```
INFO [cognitive_mesh] Generating adapter for github (ontology=/path/to/ontology, output=/path/to/output)
INFO [cognitive_mesh] Adapter generated successfully: github (2543.50ms)
ERROR [cognitive_mesh] Failed to generate adapter: Ontology not found
```

---

## 🚨 Error Handling

### Error Response Format

```json
{
  "detail": "Ontology not found: [Errno 2] No such file or directory: '/path/to/ontology/github'"
}
```

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| `Ontology not found` | Platform ontology doesn't exist | Create ontology first (Sprint 2) |
| `Failed to parse ontology` | Invalid YAML syntax | Validate ontology YAML |
| `Failed to generate adapter` | Generation logic error | Check generator logs |
| `Failed to write adapter` | File system error | Check permissions |

---

## 🎯 Best Practices

### 1. Ontology First

Always generate ontology (Sprint 2) before adapter generation:

```bash
# Step 1: Generate ontology (Sprint 2)
curl -X POST "http://localhost:8000/api/ontology/generate" \
  -d '{"api_url": "https://api.github.com"}'

# Step 2: Generate adapter (Sprint 3)
curl -X POST "http://localhost:8000/api/v2/mesh/generate_adapter" \
  -d '{"platform": "github", "base_url": "https://api.github.com"}'
```

### 2. Custom Paths

Use custom paths for organized adapter management:

```python
response = await client.post(
    "/api/v2/mesh/generate_adapter",
    json={
        "platform": "my-platform",
        "base_url": "https://api.example.com",
        "ontology_dir": "/custom/ontology/my-platform",
        "output_dir": "/custom/adapters/my-platform",
    },
)
```

### 3. Error Handling

Always handle errors gracefully:

```python
try:
    response = await client.post("/api/v2/mesh/generate_adapter", json=payload)
    response.raise_for_status()
    data = response.json()
except httpx.HTTPStatusError as e:
    if e.response.status_code == 404:
        print("❌ Ontology not found. Generate ontology first.")
    elif e.response.status_code == 429:
        print("⚠️ Rate limit exceeded. Retry after 60s.")
    else:
        print(f"❌ Error: {e.response.json()['detail']}")
```

### 4. Stats Monitoring

Monitor generation statistics regularly:

```python
stats = (await client.get("/api/v2/mesh/stats")).json()

if stats["average_generation_time_ms"] > 10000:
    print("⚠️ Generation time exceeds target (10s)")

if stats["success_rate"] < 0.95:
    print("⚠️ Success rate below 95%")
```

---

## 🔮 Roadmap

### Phase 2 (Sprint 4)
- ✅ Cognitive Mesh API Core
- 🔄 Complete E2E Pipeline endpoint
- 🔄 Adapter versioning
- 🔄 Batch generation

### Phase 3 (Future)
- 🔮 Adapter hot-reload
- 🔮 Real-time generation streaming
- 🔮 A/B testing for adapters
- 🔮 Adapter marketplace

---

## 📚 Related Documentation

- [Sprint 3 E2E Pipeline](./SPRINT3_E2E_PIPELINE.md)
- [Architecture Overview](./ARCHITECTURE.md)
- [Ontology Generation](./SPRINT2_ARCHITECTURE.md)
- [API Discovery](./SPRINT1_DISCOVERY.md)

---

**Last Updated**: 2025-10-07
**Version**: 2.0
**Status**: ✅ Production Ready
