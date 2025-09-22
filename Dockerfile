# Simple backend image for the FastAPI service
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install system deps if needed (keep lean for MVP)
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Copy backend and install requirements
COPY curateur-cadeaux/backend/ /app/
# Include ontology and fixtures for simulation/testing
COPY ontology/ /app/ontology/
COPY fixtures/ /app/fixtures/
RUN python -m pip install --upgrade pip && \
    python -m pip install -r requirements.txt

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
