# 🚀 IMPLEMENTATION PLAN: eBay Inventory Mapping Wrapper

**Goal:** Production-ready commercial launch of eBay Inventory Mapping Wrapper  
**Timeline:** 6 weeks  
**Team Size:** 1-2 developers  
**Priority:** P0 (Critical for commercial launch)

---

## 📋 PREREQUISITES

### Required Access & Credentials
- [ ] eBay Developer Account (Production + Sandbox)
- [ ] eBay App ID and Client Secret
- [ ] eBay Inventory Mapping API access (GraphQL)
- [ ] PostgreSQL database (production + staging)
- [ ] Redis instance (caching)
- [ ] OpenAI/Anthropic API keys (for LLM consensus)

### Development Environment
- [ ] Python 3.11+
- [ ] PostgreSQL 14+
- [ ] Redis 7+
- [ ] Node.js 18+ (for frontend)
- [ ] Docker + Docker Compose

---

## 🎯 MILESTONE 1: Core Router & Configuration (Week 1)

### Deliverables
1. ✅ `/connectors/ebay/*` router implementation
2. ✅ Environment-based configuration
3. ✅ Health check endpoint
4. ✅ Stub implementations for all endpoints

### Tasks

#### Task 1.1: Create Router File (Day 1)
**File:** `flexinexus/wrappers/ebay_inventory/inventory_mapping_router.py`

```python
"""
eBay Inventory Mapping API Router.

Provides endpoints for AI-powered inventory mapping:
- POST /connectors/ebay/recommend - Get mapping recommendations
- POST /connectors/ebay/preview - Preview mapping
- POST /connectors/ebay/publish - Publish mapping
- GET /connectors/ebay/health - Health check
"""

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/connectors/ebay",
    tags=["eBay Inventory Mapping"]
)

# ============================================================================
# REQUEST/RESPONSE MODELS (Match Frontend Types)
# ============================================================================

class ProductIdentifier(BaseModel):
    """Product identifier across marketplaces."""
    marketplace: str
    product_id: str
    sku: Optional[str] = None
    upc: Optional[str] = None
    ean: Optional[str] = None
    isbn: Optional[str] = None

class MappingRecommendation(BaseModel):
    """Mapping recommendation from AI engine."""
    target_product_id: str
    target_marketplace: str
    product_title: str
    product_description: Optional[str] = None
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    match_reasons: List[str]
    price_estimate: Optional[float] = None
    currency: Optional[str] = "USD"
    availability_status: Optional[str] = None
    product_identifiers: Optional[ProductIdentifier] = None

class RecommendRequest(BaseModel):
    """Request for mapping recommendations."""
    ebay_item_id: str
    target_marketplace: str = "AMAZON"
    limit: int = Field(default=10, ge=1, le=50)
    min_confidence: float = Field(default=0.7, ge=0.0, le=1.0)

class RecommendResponse(BaseModel):
    """Response with recommendations."""
    success: bool
    recommendations: List[MappingRecommendation]
    total_count: int
    query_time_ms: float
    meta: Dict[str, Any]

# ... (Additional models for Preview, Publish)

# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/health")
async def health_check():
    """Health check for eBay Inventory Mapping API."""
    return {
        "status": "healthy",
        "service": "eBay Inventory Mapping API",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "features": {
            "recommendations": True,
            "preview": True,
            "publish": True,
            "ai_powered": True
        }
    }

@router.post("/recommend", response_model=RecommendResponse)
async def get_recommendations(request: RecommendRequest):
    """Get AI-powered mapping recommendations."""
    # TODO: Implement real recommendation engine
    return RecommendResponse(
        success=True,
        recommendations=[],
        total_count=0,
        query_time_ms=0.0,
        meta={
            "ebay_item_id": request.ebay_item_id,
            "target_marketplace": request.target_marketplace,
            "environment": "sandbox"
        }
    )

# ... (Additional endpoints)
```

**Acceptance Criteria:**
- [ ] Router file created with all 4 endpoints
- [ ] All Pydantic models match frontend TypeScript types
- [ ] Health check returns 200 OK
- [ ] Stub responses return correct structure

#### Task 1.2: Environment Configuration (Day 1-2)
**File:** `flexinexus/wrappers/ebay_inventory/config.py`

```python
"""Configuration for eBay Inventory Mapping Wrapper."""

from pydantic_settings import BaseSettings
from typing import Optional

class EbayInventoryConfig(BaseSettings):
    """eBay Inventory Mapping configuration."""
    
    # eBay API Credentials
    ebay_client_id: str
    ebay_client_secret: str
    ebay_environment: str = "sandbox"  # sandbox or production
    
    # eBay API Endpoints
    ebay_graphql_endpoint: Optional[str] = None
    ebay_oauth_token_url: Optional[str] = None
    
    # Database
    database_url: str
    
    # Redis
    redis_url: str
    redis_ssl: bool = False
    
    # FlexiNexus Core
    flexinexus_api_url: str = "http://localhost:8000"
    
    class Config:
        env_file = ".env"
        env_prefix = "EBAY_INVENTORY_"

def get_ebay_config() -> EbayInventoryConfig:
    """Get eBay Inventory configuration."""
    return EbayInventoryConfig()
```

**Update `.env` file:**
```bash
# eBay Inventory Mapping Configuration
EBAY_INVENTORY_EBAY_CLIENT_ID=your_client_id_here
EBAY_INVENTORY_EBAY_CLIENT_SECRET=your_client_secret_here
EBAY_INVENTORY_EBAY_ENVIRONMENT=sandbox
EBAY_INVENTORY_DATABASE_URL=postgresql://user:pass@localhost:5432/flexinexus
EBAY_INVENTORY_REDIS_URL=redis://localhost:6379/0
```

**Acceptance Criteria:**
- [ ] Configuration class created
- [ ] All credentials loaded from environment
- [ ] No hardcoded secrets in code
- [ ] Configuration validated on startup

#### Task 1.3: Update Main App (Day 2)
**File:** `flexinexus/main.py`

Update router registration (already attempted, just needs the file to exist):

```python
# eBay Inventory Mapping API (NEW - GraphQL endpoints)
try:
    from flexinexus.wrappers.ebay_inventory.inventory_mapping_router import router as ebay_mapping_router
    app.include_router(ebay_mapping_router)
    logger.info("✅ eBay Inventory Mapping API loaded (GraphQL)")
except ImportError as e:
    logger.warning(f"eBay Inventory Mapping API not available: {e}")
```

**Acceptance Criteria:**
- [ ] Router successfully loaded on app startup
- [ ] All endpoints accessible at `/connectors/ebay/*`
- [ ] No import errors
- [ ] Logs show successful loading

#### Task 1.4: Integration Testing (Day 2-3)
**File:** `tests/test_ebay_inventory_mapping_router.py`

```python
"""Tests for eBay Inventory Mapping Router."""

import pytest
from fastapi.testclient import TestClient
from flexinexus.main import create_app

@pytest.fixture
def client():
    app = create_app()
    return TestClient(app)

def test_health_endpoint(client):
    """Test health check endpoint."""
    response = client.get("/connectors/ebay/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["service"] == "eBay Inventory Mapping API"

def test_recommend_endpoint_structure(client):
    """Test recommend endpoint returns correct structure."""
    response = client.post("/connectors/ebay/recommend", json={
        "ebay_item_id": "v1|123456789|0",
        "target_marketplace": "AMAZON",
        "limit": 5,
        "min_confidence": 0.7
    })
    assert response.status_code == 200
    data = response.json()
    assert "success" in data
    assert "recommendations" in data
    assert "total_count" in data
    assert "query_time_ms" in data
    assert "meta" in data
```

**Acceptance Criteria:**
- [ ] All endpoint tests pass
- [ ] Response structures match frontend expectations
- [ ] Error handling works correctly
- [ ] Frontend can connect successfully

---

## 🗄️ MILESTONE 2: Database Layer (Week 2)

### Deliverables
1. ✅ SQLAlchemy models for all tables
2. ✅ Database migrations (Alembic)
3. ✅ CRUD operations
4. ✅ Connection pooling and error handling

### Tasks

#### Task 2.1: Database Models (Day 4-5)
**File:** `flexinexus/wrappers/ebay_inventory/models.py`

```python
"""Database models for eBay Inventory Mapping."""

from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, JSON, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
import uuid

Base = declarative_base()

class EbayInventoryItem(Base):
    """eBay inventory item."""
    __tablename__ = "ebay_inventory_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ebay_item_id = Column(String(255), unique=True, nullable=False, index=True)
    sku = Column(String(255), index=True)
    title = Column(Text, nullable=False)
    description = Column(Text)
    price = Column(Float, nullable=False)
    currency = Column(String(10), default="USD")
    quantity = Column(Integer, nullable=False)
    condition = Column(String(50), default="NEW")
    category = Column(String(255))
    brand = Column(String(255))
    image_url = Column(Text)
    status = Column(String(50), default="ACTIVE", index=True)
    metadata = Column(JSON, default={})
    last_synced = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class EbayMappingRecommendation(Base):
    """Mapping recommendation."""
    __tablename__ = "ebay_mapping_recommendations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ebay_item_id = Column(String(255), nullable=False, index=True)
    target_marketplace = Column(String(50), nullable=False)
    target_product_id = Column(String(255), nullable=False)
    confidence_score = Column(Float, nullable=False)
    match_reasons = Column(JSON, default=[])
    product_data = Column(JSON, default={})
    created_at = Column(DateTime, default=datetime.utcnow)

class EbayPublishedMapping(Base):
    """Published mapping."""
    __tablename__ = "ebay_published_mappings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    mapping_id = Column(String(255), unique=True, nullable=False, index=True)
    ebay_item_id = Column(String(255), nullable=False, index=True)
    target_marketplace = Column(String(50), nullable=False)
    target_product_id = Column(String(255), nullable=False)
    sync_enabled = Column(Boolean, default=True)
    status = Column(String(50), default="ACTIVE")
    published_at = Column(DateTime, default=datetime.utcnow)
    last_synced = Column(DateTime)
    sync_errors = Column(JSON, default=[])
    metadata = Column(JSON, default={})
```

**Acceptance Criteria:**
- [ ] All models created with proper types
- [ ] Indexes added for performance
- [ ] Relationships defined correctly
- [ ] JSON fields for flexible data

#### Task 2.2: Database Connection (Day 5)
**File:** `flexinexus/wrappers/ebay_inventory/database.py`

```python
"""Database connection and session management."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import QueuePool
from contextlib import contextmanager
from .config import get_ebay_config
from .models import Base

config = get_ebay_config()

# Create engine with connection pooling
engine = create_engine(
    config.database_url,
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,  # Verify connections before using
    echo=False
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initialize database (create tables)."""
    Base.metadata.create_all(bind=engine)

@contextmanager
def get_db() -> Session:
    """Get database session (context manager)."""
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

async def get_db_session() -> Session:
    """Get database session (FastAPI dependency)."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

**Acceptance Criteria:**
- [ ] Connection pooling configured
- [ ] Session management working
- [ ] Error handling implemented
- [ ] FastAPI dependency injection ready

#### Task 2.3: CRUD Operations (Day 6-7)
**File:** `flexinexus/wrappers/ebay_inventory/crud.py`

```python
"""CRUD operations for eBay Inventory Mapping."""

from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from .models import EbayInventoryItem, EbayMappingRecommendation, EbayPublishedMapping

# ============================================================================
# Inventory Items
# ============================================================================

def create_inventory_item(db: Session, item_data: dict) -> EbayInventoryItem:
    """Create new inventory item."""
    item = EbayInventoryItem(**item_data)
    db.add(item)
    db.commit()
    db.refresh(item)
    return item

def get_inventory_item(db: Session, ebay_item_id: str) -> Optional[EbayInventoryItem]:
    """Get inventory item by eBay item ID."""
    return db.query(EbayInventoryItem).filter(
        EbayInventoryItem.ebay_item_id == ebay_item_id
    ).first()

def list_inventory_items(
    db: Session,
    limit: int = 100,
    offset: int = 0,
    status: Optional[str] = None
) -> List[EbayInventoryItem]:
    """List inventory items with pagination."""
    query = db.query(EbayInventoryItem)
    if status:
        query = query.filter(EbayInventoryItem.status == status)
    return query.offset(offset).limit(limit).all()

# ============================================================================
# Recommendations
# ============================================================================

def create_recommendation(db: Session, rec_data: dict) -> EbayMappingRecommendation:
    """Create new recommendation."""
    rec = EbayMappingRecommendation(**rec_data)
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec

def get_recommendations(
    db: Session,
    ebay_item_id: str,
    target_marketplace: str,
    min_confidence: float = 0.7
) -> List[EbayMappingRecommendation]:
    """Get recommendations for an item."""
    return db.query(EbayMappingRecommendation).filter(
        EbayMappingRecommendation.ebay_item_id == ebay_item_id,
        EbayMappingRecommendation.target_marketplace == target_marketplace,
        EbayMappingRecommendation.confidence_score >= min_confidence
    ).order_by(EbayMappingRecommendation.confidence_score.desc()).all()

# ============================================================================
# Published Mappings
# ============================================================================

def create_published_mapping(db: Session, mapping_data: dict) -> EbayPublishedMapping:
    """Create published mapping."""
    mapping = EbayPublishedMapping(**mapping_data)
    db.add(mapping)
    db.commit()
    db.refresh(mapping)
    return mapping

def get_published_mapping(db: Session, mapping_id: str) -> Optional[EbayPublishedMapping]:
    """Get published mapping by ID."""
    return db.query(EbayPublishedMapping).filter(
        EbayPublishedMapping.mapping_id == mapping_id
    ).first()
```

**Acceptance Criteria:**
- [ ] All CRUD operations implemented
- [ ] Proper error handling
- [ ] Type hints for all functions
- [ ] Unit tests passing

---

## 🤖 MILESTONE 3: Real GraphQL Client (Week 2-3)

### Deliverables
1. ✅ eBay Inventory Mapping GraphQL client
2. ✅ OAuth 2.0 authentication
3. ✅ Real API integration
4. ✅ Error handling and retries

### Tasks

#### Task 3.1: GraphQL Client Refactor (Day 8-10)
**File:** `flexinexus/wrappers/ebay_inventory/ebay_graphql_client.py`

```python
"""Real eBay Inventory Mapping GraphQL Client."""

import httpx
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from .config import get_ebay_config
from .oauth import OAuthClient

logger = logging.getLogger(__name__)

class EbayInventoryMappingGraphQLClient:
    """Client for eBay's Inventory Mapping GraphQL API."""
    
    def __init__(self, client_id: str, client_secret: str, environment: str = "sandbox"):
        self.client_id = client_id
        self.client_secret = client_secret
        self.environment = environment
        
        # Set endpoints based on environment
        if environment == "production":
            self.graphql_endpoint = "https://api.ebay.com/sell/inventory/v1/graphql"
            self.oauth_token_url = "https://api.ebay.com/identity/v1/oauth2/token"
        else:
            self.graphql_endpoint = "https://api.sandbox.ebay.com/sell/inventory/v1/graphql"
            self.oauth_token_url = "https://api.sandbox.ebay.com/identity/v1/oauth2/token"
        
        # OAuth client
        self.oauth_client = OAuthClient(client_id, client_secret, environment)
        self.access_token = None
        self.token_expires_at = None
    
    async def _ensure_authenticated(self):
        """Ensure we have a valid access token."""
        if not self.access_token or datetime.now() >= self.token_expires_at:
            token_data = await self.oauth_client.get_access_token()
            self.access_token = token_data["access_token"]
            self.token_expires_at = datetime.now() + timedelta(seconds=token_data["expires_in"] - 60)
    
    async def get_mapping_recommendations(
        self,
        ebay_item_id: str,
        target_marketplace: str,
        limit: int = 10,
        min_confidence: float = 0.7
    ) -> List[Dict[str, Any]]:
        """Get mapping recommendations from eBay GraphQL API."""
        await self._ensure_authenticated()
        
        query = """
        query GetMappingRecommendations($itemId: ID!, $marketplace: String!, $limit: Int!, $minConfidence: Float!) {
            inventoryMappingRecommendations(
                ebayItemId: $itemId
                targetMarketplace: $marketplace
                limit: $limit
                minConfidence: $minConfidence
            ) {
                targetProductId
                targetMarketplace
                productTitle
                productDescription
                confidenceScore
                matchReasons
                priceEstimate
                currency
                availabilityStatus
                productIdentifiers {
                    marketplace
                    productId
                    sku
                    upc
                    ean
                    isbn
                }
            }
        }
        """
        
        variables = {
            "itemId": ebay_item_id,
            "marketplace": target_marketplace,
            "limit": limit,
            "minConfidence": min_confidence
        }
        
        result = await self._execute_query(query, variables)
        return result.get("data", {}).get("inventoryMappingRecommendations", [])
    
    async def _execute_query(self, query: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        """Execute GraphQL query against eBay API."""
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-EBAY-C-MARKETPLACE-ID": "EBAY_US"  # TODO: Make configurable
        }
        
        payload = {
            "query": query,
            "variables": variables
        }
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                self.graphql_endpoint,
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            return response.json()

def create_ebay_inventory_mapping_client(
    client_id: str,
    client_secret: str,
    environment: str = "sandbox"
) -> EbayInventoryMappingGraphQLClient:
    """Factory function to create eBay GraphQL client."""
    return EbayInventoryMappingGraphQLClient(client_id, client_secret, environment)
```

**Acceptance Criteria:**
- [ ] Real eBay GraphQL API integration
- [ ] OAuth 2.0 authentication working
- [ ] All query methods implemented
- [ ] Error handling and retries
- [ ] Tests passing with real API (sandbox)

---

## 🧠 MILESTONE 4: AI Recommendation Engine (Week 3-4)

### Deliverables
1. ✅ FlexiNexus Core integration
2. ✅ E-commerce Pack transforms
3. ✅ Hybrid Consensus scoring
4. ✅ Category and attribute mapping

### Tasks

#### Task 4.1: Recommendation Engine (Day 11-14)
**File:** `flexinexus/wrappers/ebay_inventory/recommendation_engine.py`

```python
"""AI-powered recommendation engine for eBay Inventory Mapping."""

from flexinexus.core.universal_engine import UniversalDecisionEngine
from flexinexus.packs.ecommerce import ECommercePack
from flexinexus.core.consensus import HybridConsensusEngine
from typing import List, Dict, Any

class EbayMappingRecommendationEngine:
    """AI-powered recommendation engine."""
    
    def __init__(self):
        self.universal_engine = UniversalDecisionEngine()
        self.ecommerce_pack = ECommercePack()
        self.consensus_engine = HybridConsensusEngine(
            weight_deterministic=0.6,
            weight_llm=0.4,
            weight_neural=0.0  # Intentionally disabled
        )
    
    async def generate_recommendations(
        self,
        ebay_item: Dict[str, Any],
        target_marketplace: str,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Generate AI-powered mapping recommendations."""
        
        # Step 1: Extract and normalize eBay item data
        normalized_item = await self.ecommerce_pack.normalize_product(ebay_item)
        
        # Step 2: Use Universal Engine to detect domain and infer schema
        domain = await self.universal_engine.detect_domain(normalized_item)
        schema = await self.universal_engine.infer_schema(normalized_item)
        
        # Step 3: Generate ontology mapping
        ontology = await self.universal_engine.generate_ontology(schema, domain)
        
        # Step 4: Search target marketplace for matches
        candidates = await self._search_marketplace(normalized_item, target_marketplace)
        
        # Step 5: Score candidates using Hybrid Consensus
        scored_candidates = []
        for candidate in candidates:
            score = await self.consensus_engine.compute_consensus(
                field_name="product_match",
                concept_name=candidate["product_id"],
                deterministic_score=self._compute_deterministic_score(normalized_item, candidate),
                llm_score=await self._compute_llm_score(normalized_item, candidate),
                neural_score=0.0  # Disabled
            )
            scored_candidates.append({
                **candidate,
                "confidence_score": score.final_score,
                "match_reasons": score.rationale.split(". ")
            })
        
        # Step 6: Rank and return top-K
        scored_candidates.sort(key=lambda x: x["confidence_score"], reverse=True)
        return scored_candidates[:limit]
```

**Acceptance Criteria:**
- [ ] FlexiNexus Core integration working
- [ ] E-commerce Pack transforms applied
- [ ] Hybrid Consensus scoring implemented
- [ ] Recommendations ranked correctly
- [ ] Tests passing with real data

---

## 📅 PHASE 3: EXECUTION ROADMAP

### Week 1: Foundation
- **Days 1-2:** Router + Configuration
- **Day 3:** Integration testing
- **Deliverable:** Working `/connectors/ebay/*` endpoints

### Week 2: Database + GraphQL
- **Days 4-7:** Database layer
- **Days 8-10:** Real GraphQL client
- **Deliverable:** Data persistence + Real eBay API integration

### Week 3-4: AI Engine
- **Days 11-14:** Recommendation engine
- **Days 15-18:** Testing + optimization
- **Deliverable:** AI-powered recommendations

### Week 5: Production Hardening
- **Days 19-21:** Error handling, logging, monitoring
- **Days 22-23:** Performance optimization
- **Day 24:** Security audit
- **Deliverable:** Production-ready code

### Week 6: Launch
- **Days 25-27:** Final testing
- **Days 28-29:** Documentation
- **Day 30:** Production deployment

---

## ✅ SUCCESS CRITERIA

### Technical
- [ ] All endpoints return 200 OK
- [ ] Frontend successfully connects
- [ ] Real eBay API integration working
- [ ] Database persistence functional
- [ ] AI recommendations accurate (>80% confidence)
- [ ] Response time < 2 seconds (p95)
- [ ] Error rate < 1%

### Business
- [ ] Demo-ready for customers
- [ ] Documentation complete
- [ ] Security audit passed
- [ ] Performance benchmarks met
- [ ] Ready for commercial launch

---

**END OF IMPLEMENTATION PLAN**

