# Gift Genie Demo Dashboard - Dockerfile
# Multi-stage build for optimized demo deployment

# Stage 1: Builder
FROM python:3.11-slim as builder

WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY demo/requirements.txt /build/demo_requirements.txt
COPY curateur-cadeaux/backend/requirements.txt /build/backend_requirements.txt

# Install Python dependencies
RUN pip install --no-cache-dir --user -r /build/demo_requirements.txt
RUN pip install --no-cache-dir --user -r /build/backend_requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim

WORKDIR /app

# Copy Python packages from builder
COPY --from=builder /root/.local /root/.local

# Make sure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Copy application code
COPY demo/ /app/demo/
COPY curateur-cadeaux/backend/app/ /app/curateur-cadeaux/backend/app/
COPY .env.example /app/.env.example

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Set working directory for Streamlit
WORKDIR /app

# Run Streamlit
CMD ["streamlit", "run", "demo/app.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true", \
     "--browser.gatherUsageStats=false"]
