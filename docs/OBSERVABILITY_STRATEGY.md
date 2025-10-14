# 📊 Observability Strategy

**Version**: 2.0
**Last Updated**: 2025-10-07
**Status**: ✅ Foundation Complete, Production Expansion Planned

---

## Overview

### Current State (Sprint 2)

The pipeline has **observability foundations** built-in:
- ✅ Structured logging (per stage)
- ✅ Performance metrics (duration, counts)
- ✅ Error tracking (errors, warnings)
- ✅ Progress tracking (real-time callbacks)

### Future State (Production)

Production observability will add:
- ⏳ Distributed tracing (OpenTelemetry)
- ⏳ Metrics aggregation (Prometheus)
- ⏳ Dashboards (Grafana)
- ⏳ Alerting (PagerDuty/Slack)

---

## Current Observability Features

### 1. Structured Logging

**Implementation**: Python `logging` module

```python
import logging

logger = logging.getLogger(__name__)

# Stage logging
logger.info(f"📍 STAGE 1: API DISCOVERY")
logger.info(f"✅ Discovery completed in {duration:.2f}s")
logger.error(f"❌ Discovery failed: {error}")
logger.warning(f"⚠️ Sampling had issues: {warning}")
```

**Log Levels**:
- `DEBUG`: Detailed execution flow
- `INFO`: Stage completion, metrics
- `WARNING`: Non-critical issues
- `ERROR`: Critical failures

**Enable Debug Logging**:
```python
import logging

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
```

---

### 2. Performance Metrics

**StageResult Metrics**:
```python
@dataclass
class StageResult:
    stage: PipelineStage
    status: PipelineStatus
    duration_s: float          # ✅ Stage duration
    metrics: Dict[str, Any]    # ✅ Custom metrics
    errors: List[str]          # ✅ Error tracking
    warnings: List[str]        # ✅ Warning tracking
```

**Pipeline-Level Metrics**:
```python
@dataclass
class PipelineResult:
    status: PipelineStatus
    total_duration_s: float              # ✅ Total duration

    # Ontology metrics
    concepts_generated: int              # ✅ Concept count
    concepts_validated: int              # ✅ LLM validated
    final_concepts_count: int            # ✅ Final count
    avg_concept_quality: float           # ✅ Quality score

    # Validation metrics
    validation_precision: float          # ✅ Precision
    validation_recall: float             # ✅ Recall
    validation_f1_score: float           # ✅ F1 score

    # Error tracking
    errors: List[str]                    # ✅ All errors
    warnings: List[str]                  # ✅ All warnings
```

**Accessing Metrics**:
```python
result = await pipeline.generate_ontology(...)

# Pipeline metrics
print(f"Duration: {result.total_duration_s:.2f}s")
print(f"Concepts: {result.final_concepts_count}")
print(f"Quality: {result.avg_concept_quality:.1%}")

# Stage metrics
for stage_result in result.stage_results:
    print(f"{stage_result.stage.value}: {stage_result.duration_s:.2f}s")
    print(f"  Metrics: {stage_result.metrics}")
```

---

### 3. Progress Tracking

**Real-time Progress Callback**:
```python
def progress_callback(progress: PipelineProgress):
    print(
        f"Stage: {progress.current_stage.value} | "
        f"Progress: {progress.progress_pct:.1f}% | "
        f"Elapsed: {progress.elapsed_time_s:.1f}s | "
        f"Remaining: {progress.estimated_remaining_s:.1f}s"
    )

result = await pipeline.generate_ontology(
    ...,
    progress_callback=progress_callback
)
```

**Progress Data**:
```python
@dataclass
class PipelineProgress:
    current_stage: PipelineStage          # ✅ Current stage
    progress_pct: float                   # ✅ Progress %
    elapsed_time_s: float                 # ✅ Elapsed time
    estimated_remaining_s: float          # ✅ ETA
    stage_metrics: Dict[str, Any]         # ✅ Stage metrics
    errors: List[str]                     # ✅ Errors
    warnings: List[str]                   # ✅ Warnings
```

---

### 4. Error Tracking

**Error Classification**:
```python
from app.utils.resilience import classify_error, ErrorSeverity

error = Exception("Connection timeout")
severity = classify_error(error)

# Returns:
# - TRANSIENT: Retry recommended
# - PERMANENT: Don't retry
# - UNKNOWN: Retry with caution
```

**Error Collection**:
```python
# Stage errors
stage_result.errors = ["Discovery timeout"]

# Pipeline errors
pipeline_result.errors = [
    "Discovery failed: 401 Unauthorized",
    "LLM enhancement failed: Rate limit"
]

# Check errors
if result.errors:
    logger.error(f"Pipeline errors: {result.errors}")
```

---

### 5. Circuit Breaker Monitoring

**Circuit Breaker Stats**:
```python
from app.utils.resilience import get_circuit_breaker

breaker = get_circuit_breaker("api_calls")

stats = breaker.get_stats()
# {
#   "name": "api_calls",
#   "state": "closed",
#   "failure_count": 0,
#   "total_requests": 142,
#   "total_failures": 3,
#   "total_successes": 139,
#   "uptime": 3600.0
# }
```

**Monitor All Breakers**:
```python
from app.utils.resilience import get_all_circuit_breakers

breakers = get_all_circuit_breakers()

for name, breaker in breakers.items():
    stats = breaker.get_stats()
    print(f"{name}: {stats['state']} ({stats['total_requests']} requests)")
```

---

## Monitoring Dashboard (Current)

### Key Metrics to Track

#### Pipeline Health
- ✅ **Success Rate**: `successful_runs / total_runs`
- ✅ **Average Duration**: `sum(duration) / count`
- ✅ **P50/P95/P99 Latency**: Percentiles
- ✅ **Error Rate**: `errors / total_runs`

#### Stage Performance
- ✅ **Discovery Time**: `stage_results[0].duration_s`
- ✅ **Sampling Time**: `stage_results[1].duration_s`
- ✅ **LLM Time**: `stage_results[4].duration_s`
- ✅ **Total Time**: `total_duration_s`

#### Quality Metrics
- ✅ **Concepts Generated**: `concepts_generated`
- ✅ **Concept Quality**: `avg_concept_quality`
- ✅ **Validation F1**: `validation_f1_score`

#### Resilience Metrics
- ✅ **Retry Count**: Track retries per stage
- ✅ **Circuit Breaker State**: `breaker.stats.state`
- ✅ **Fallback Usage**: Track fallback invocations

---

## Production Observability (Future)

### 1. Distributed Tracing (OpenTelemetry)

**Implementation Plan**:
```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.jaeger import JaegerExporter

# Setup tracer
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# Add tracing to pipeline
@tracer.start_as_current_span("pipeline.generate_ontology")
async def generate_ontology(...):
    with tracer.start_as_current_span("stage.discovery"):
        # Discovery logic

    with tracer.start_as_current_span("stage.sampling"):
        # Sampling logic
```

**Benefits**:
- 🔍 End-to-end request tracing
- 📊 Latency breakdown per stage
- 🔗 Cross-service correlation
- 🐛 Performance bottleneck identification

---

### 2. Metrics Aggregation (Prometheus)

**Metrics to Export**:
```python
from prometheus_client import Counter, Histogram, Gauge

# Pipeline metrics
pipeline_requests_total = Counter(
    'pipeline_requests_total',
    'Total pipeline executions',
    ['status', 'platform']
)

pipeline_duration_seconds = Histogram(
    'pipeline_duration_seconds',
    'Pipeline execution duration',
    ['stage', 'platform']
)

concepts_generated = Gauge(
    'concepts_generated',
    'Number of concepts generated',
    ['platform']
)

# Resilience metrics
retry_attempts_total = Counter(
    'retry_attempts_total',
    'Total retry attempts',
    ['stage', 'error_type']
)

circuit_breaker_state = Gauge(
    'circuit_breaker_state',
    'Circuit breaker state (0=closed, 1=open, 2=half-open)',
    ['name']
)
```

**Expose Metrics**:
```python
from prometheus_client import start_http_server

# Start Prometheus metrics server
start_http_server(9090)
```

---

### 3. Dashboards (Grafana)

**Dashboard Panels**:

#### Panel 1: Pipeline Overview
- Success rate (gauge)
- Total runs (counter)
- Average duration (graph)
- Error rate (graph)

#### Panel 2: Stage Latency
- Discovery latency (graph)
- Sampling latency (graph)
- LLM latency (graph)
- Validation latency (graph)

#### Panel 3: Quality Metrics
- Concepts generated (graph)
- Average quality (graph)
- Validation F1 (graph)

#### Panel 4: Resilience
- Retry rate (graph)
- Circuit breaker states (status map)
- Fallback invocations (counter)

**Example Grafana Query**:
```promql
# Average pipeline duration by platform
avg(pipeline_duration_seconds) by (platform)

# Error rate last 5 minutes
rate(pipeline_requests_total{status="failed"}[5m])

# P95 latency by stage
histogram_quantile(0.95, pipeline_duration_seconds) by (stage)
```

---

### 4. Alerting

**Alert Rules**:

#### High Error Rate
```yaml
alert: HighPipelineErrorRate
expr: rate(pipeline_requests_total{status="failed"}[5m]) > 0.1
for: 5m
annotations:
  summary: "High pipeline error rate (>10%)"
  description: "Pipeline error rate is {{ $value }}%"
```

#### High Latency
```yaml
alert: HighPipelineLatency
expr: avg(pipeline_duration_seconds) > 300
for: 10m
annotations:
  summary: "Pipeline latency exceeds 5 minutes"
  description: "Average duration is {{ $value }}s"
```

#### Circuit Breaker Open
```yaml
alert: CircuitBreakerOpen
expr: circuit_breaker_state{name="api_calls"} == 1
for: 5m
annotations:
  summary: "API calls circuit breaker is OPEN"
  description: "Service may be down or degraded"
```

**Alert Channels**:
- 📧 Email (critical alerts)
- 💬 Slack (all alerts)
- 📟 PagerDuty (on-call rotation)

---

### 5. Log Aggregation (ELK Stack)

**Structured Logging**:
```python
import logging
import json

class StructuredLogger:
    def __init__(self, logger):
        self.logger = logger

    def log_event(
        self,
        event_type: str,
        level: str = "INFO",
        **kwargs
    ):
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "level": level,
            **kwargs
        }

        self.logger.info(json.dumps(log_entry))

# Usage
structured_logger = StructuredLogger(logger)

structured_logger.log_event(
    event_type="pipeline_start",
    api_url="https://api.github.com",
    platform="github"
)

structured_logger.log_event(
    event_type="stage_complete",
    stage="discovery",
    duration_s=5.3,
    endpoints_found=43
)
```

**ELK Pipeline**:
```
Logs → Filebeat → Logstash → Elasticsearch → Kibana
```

**Kibana Queries**:
```
# All pipeline errors
event_type:"pipeline_error" AND level:"ERROR"

# Slow stages
event_type:"stage_complete" AND duration_s:>30

# Auth failures
event_type:"pipeline_error" AND error_message:*401*
```

---

## Observability Best Practices

### 1. Use Correlation IDs
```python
import uuid

correlation_id = str(uuid.uuid4())

logger.info(
    f"[{correlation_id}] Pipeline started",
    extra={"correlation_id": correlation_id}
)
```

### 2. Log at Appropriate Levels
```python
# ✅ Good
logger.debug("Detailed config: {config}")     # Debug details
logger.info("Pipeline completed in 187s")      # Normal flow
logger.warning("Sampling had partial failures") # Non-critical
logger.error("Discovery failed: 401")          # Critical

# ❌ Bad
logger.info("Variable x = 123")                # Too verbose
logger.error("User clicked button")            # Wrong level
```

### 3. Include Context
```python
# ✅ Good
logger.error(
    f"Discovery failed for {api_url}",
    extra={
        "api_url": api_url,
        "platform": platform,
        "error_type": type(error).__name__,
        "duration_s": duration
    }
)

# ❌ Bad
logger.error("Failed")  # No context
```

### 4. Monitor Resilience Metrics
```python
# Track retry attempts
retry_count = 0

@with_retry(max_retries=3)
async def fetch_data():
    nonlocal retry_count
    retry_count += 1
    logger.info(f"Attempt {retry_count}")

# Log circuit breaker state changes
breaker = get_circuit_breaker("api")

async def on_state_change(old_state, new_state):
    logger.warning(
        f"Circuit breaker {breaker.name}: {old_state} → {new_state}"
    )
```

---

## Current Monitoring Workflow

### Development
```bash
# 1. Enable debug logging
export LOG_LEVEL=DEBUG

# 2. Run pipeline with progress tracking
python run_pipeline.py --progress

# 3. Check logs
tail -f logs/pipeline.log

# 4. Analyze metrics
python -c "
import json
with open('result.json') as f:
    result = json.load(f)
    print(f'Duration: {result[\"total_duration_s\"]}s')
    print(f'Concepts: {result[\"final_concepts_count\"]}')
"
```

### Production (Future)
```bash
# 1. Check Grafana dashboard
open http://grafana:3000/d/pipeline

# 2. Query Prometheus
curl http://prometheus:9090/api/v1/query?query=pipeline_requests_total

# 3. Search logs in Kibana
open http://kibana:5601

# 4. View traces in Jaeger
open http://jaeger:16686
```

---

## Metrics Retention

### Current (File-based)
- **Logs**: 30 days (rolling)
- **Metrics**: Session-only (in-memory)
- **Reports**: Permanent (JSON files)

### Future (Production)
- **Traces**: 7 days (hot), 30 days (cold)
- **Metrics**: 90 days (Prometheus)
- **Logs**: 30 days (Elasticsearch)
- **Reports**: Permanent (S3)

---

## Implementation Roadmap

### Sprint 2 (Current) ✅
- [x] Structured logging
- [x] Performance metrics
- [x] Error tracking
- [x] Progress callbacks
- [x] Circuit breaker stats

### Sprint 4 (Production) ⏳
- [ ] OpenTelemetry tracing
- [ ] Prometheus metrics
- [ ] Grafana dashboards
- [ ] Alert rules
- [ ] ELK log aggregation

### Sprint 5 (Advanced) 🔮
- [ ] Custom metrics (business KPIs)
- [ ] Anomaly detection (ML-based)
- [ ] Predictive alerting
- [ ] Cost optimization insights

---

## Quick Reference

### Log Existing Metrics
```python
# After pipeline execution
result = await pipeline.generate_ontology(...)

logger.info(f"Pipeline completed: {result.status.value}")
logger.info(f"Duration: {result.total_duration_s:.2f}s")
logger.info(f"Concepts: {result.final_concepts_count}")
logger.info(f"Quality: {result.avg_concept_quality:.1%}")

for stage_result in result.stage_results:
    logger.info(
        f"Stage {stage_result.stage.value}: "
        f"{stage_result.duration_s:.2f}s ({stage_result.status.value})"
    )
```

### Monitor Circuit Breakers
```python
from app.utils.resilience import get_all_circuit_breakers

for name, breaker in get_all_circuit_breakers().items():
    stats = breaker.get_stats()

    if stats["state"] != "closed":
        logger.warning(
            f"Circuit breaker '{name}' is {stats['state']} "
            f"({stats['failure_count']} failures)"
        )
```

### Export Metrics to JSON
```python
metrics = {
    "pipeline": {
        "status": result.status.value,
        "duration_s": result.total_duration_s,
        "concepts": result.final_concepts_count,
        "quality": result.avg_concept_quality,
    },
    "stages": [
        {
            "stage": sr.stage.value,
            "duration_s": sr.duration_s,
            "status": sr.status.value,
            "metrics": sr.metrics,
        }
        for sr in result.stage_results
    ],
    "errors": result.errors,
    "warnings": result.warnings,
}

with open("metrics.json", "w") as f:
    json.dump(metrics, f, indent=2)
```

---

**Last Updated**: 2025-10-07
**Version**: 2.0
**Status**: ✅ Foundation Complete, Production Expansion Planned
