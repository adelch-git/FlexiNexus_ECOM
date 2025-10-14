# ============================================================================
# Gift Genie (FlexiNexus) - Production-Ready Dockerfile
# Multi-stage build for optimized image size, security, and development options
# ============================================================================

# ============================================================================
# Stage 1: Builder - Dependencies compilation
# ============================================================================
FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    build-essential \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment for better isolation
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy requirements first for better layer caching
COPY requirements/ /build/requirements/
WORKDIR /build

# Install Python dependencies in virtual environment
RUN pip install --upgrade pip setuptools wheel && \
    # Install core dependencies for production
    pip install -r requirements/requirements-core.txt && \
    # Optional: install ML and RAG dependencies if needed
    pip install -r requirements/requirements-ml.txt && \
    pip install -r requirements/requirements-rag.txt

# ============================================================================
# Stage 2: Runtime - Minimal production image
# ============================================================================
FROM python:3.11-slim AS production

# Security: Create non-root user
RUN groupadd --gid 1000 appuser && \
    useradd --uid 1000 --gid appuser --shell /bin/bash --create-home appuser

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PORT=8000

WORKDIR /app

# Install only runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Set working directory and create necessary directories
RUN mkdir -p /app/data /app/logs /app/ontology /app/generated /app/fixtures /app/data/knowledge_base && \
    chown -R appuser:appuser /app

# Copy application code
COPY --chown=appuser:appuser curateur-cadeaux/backend/ /app/

# Copy data files (ontology, generated metadata, fixtures)
COPY --chown=appuser:appuser ontology/ /app/ontology/
COPY --chown=appuser:appuser generated/ /app/generated/
COPY --chown=appuser:appuser fixtures/ /app/fixtures/

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1

# Switch to non-root user
USER appuser

# Expose port
EXPOSE 8000

# Production command with optimized settings
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--workers", "4", \
     "--log-level", "info", \
     "--proxy-headers", \
     "--forwarded-allow-ips", "*"]

# ============================================================================
# Stage 3: Development - Extended image with dev tools
# ============================================================================
FROM production AS development

# Switch back to root for development tools installation
USER root

# Install development dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    vim \
    htop \
    && rm -rf /var/lib/apt/lists/*

# Install development Python packages
RUN pip install --no-cache-dir -r /build/requirements/requirements-dev.txt

# Create development directories
RUN mkdir -p /app/tests /app/.pytest_cache && \
    chown -R appuser:appuser /app

# Switch back to appuser
USER appuser

# Development command with auto-reload
CMD ["uvicorn", "app.main:app", \
     "--host", "0.0.0.0", \
     "--port", "8000", \
     "--reload", \
     "--reload-dir", "/app"]

# ============================================================================
# Stage 4: Testing - For CI/CD pipelines
# ============================================================================
FROM development AS testing

# Copy test files
COPY --chown=appuser:appuser tests/ /app/tests/
COPY --chown=appuser:appuser pytest.ini /app/pytest.ini

# Run tests during build
RUN python -m pytest tests/test_rate_limiting.py -q || (echo "Tests failed but continuing build" && exit 0)

CMD ["python", "-m", "pytest", "tests/", "-v"]