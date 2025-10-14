# FlexiNexus Project Structure

**Last Updated**: 2025-10-14  
**Status**: ✅ Clean and Organized

---

## 📁 Directory Structure

```
FlexiNexus/
├── 📁 flexinexus/              # Core application code
│   ├── core/                   # Core engine (universal, domain-agnostic)
│   ├── packs/                  # Vertical-specific packs (E-commerce ✅, Finance 🔄, Ads 🔄, Travel 🔄)
│   ├── wrappers/               # Application-specific wrappers (eBay Inventory ✅)
│   ├── routers/                # FastAPI routers
│   ├── services/               # Shared services
│   └── main.py                 # Application entry point
│
├── 📁 tests/                   # All tests
│   ├── load/                   # Load testing scripts
│   │   ├── load_test_ebay_wrapper.py  # Advanced Locust-based load test
│   │   ├── simple_load_test.py        # Simple load test (no external deps)
│   │   └── README.md                  # Load testing documentation
│   ├── test_*.py               # Unit/integration tests
│   └── conftest.py             # Pytest configuration
│
├── 📁 docs/                    # All documentation
│   ├── ARCHITECTURE.md         # System architecture
│   ├── QUICKSTART.md           # Quick start guide
│   ├── STATUS.md               # Project status
│   ├── LOAD_TESTING_GUIDE.md  # Load testing guide
│   ├── IMPLEMENTATION_PLAN_EBAY_WRAPPER.md  # eBay wrapper implementation
│   ├── PROJECT_REORGANIZATION_REPORT.md     # Reorganization report
│   └── ... (other technical docs)
│
├── 📁 scripts/                 # Utility scripts
│   ├── frontend/               # Frontend-related scripts
│   │   ├── main_frontend.py   # Frontend launcher
│   │   └── README.md
│   ├── detect_circular_deps.py
│   ├── quick_validate.py
│   ├── train_neural_ontology.py
│   └── validate_production_config.py
│
├── 📁 data/                    # Data files
│   ├── knowledge_base/         # Knowledge base data
│   └── ebay_inventory.db       # SQLite database (development)
│
├── 📁 config/                  # Configuration files
│   ├── adapters/               # Adapter configurations
│   ├── grafana/                # Grafana dashboards
│   ├── prometheus.yml          # Prometheus config
│   └── otel-collector.yml      # OpenTelemetry config
│
├── 📁 frontend-ebay-inventory/ # eBay Inventory Mapping UI (React/Next.js)
├── 📁 frontend-v2/             # FlexiNexus Core UI (Next.js)
├── 📁 examples/                # Example code and demos
├── 📁 fixtures/                # Test fixtures
├── 📁 ontology/                # Ontology definitions (Amazon, eBay, Shopify, etc.)
├── 📁 benchmarks/              # Performance benchmarks
├── 📁 reports/                 # Generated reports
├── 📁 tools/                   # Development tools
├── 📁 helm/                    # Kubernetes Helm charts
├── 📁 k8s/                     # Kubernetes manifests
├── 📁 requirements/            # Python dependencies (organized by category)
│
└── 📄 Root Files (Configuration & Entry Points)
    ├── .env                    # Environment variables (not in git)
    ├── .env.example            # Environment template
    ├── .gitignore              # Git ignore rules
    ├── .dockerignore           # Docker ignore rules
    ├── README.md               # Project README
    ├── requirements.txt        # Python dependencies
    ├── pytest.ini              # Pytest configuration
    ├── Dockerfile              # Docker build
    ├── docker-compose.yml      # Docker Compose (main)
    ├── docker-compose.dev.yml  # Docker Compose (development)
    ├── docker-compose.prod.yml # Docker Compose (production)
    ├── Makefile                # Build automation
    ├── start_server.py         # Server entry point
    ├── FlexiNexus_vision.ini   # Project vision
    ├── TEST_COMMANDS.ps1       # Test commands (Windows)
    └── TEST_COMMANDS.sh        # Test commands (Unix)
```

---

## 🎯 Key Directories

### Application Code

**`flexinexus/`** - Core application code
- `core/` - Universal engine (domain-agnostic)
- `packs/` - Vertical-specific logic (E-commerce, Finance, Ads, Travel)
- `wrappers/` - Application-specific implementations (eBay Inventory)
- `routers/` - FastAPI API endpoints
- `services/` - Shared services (LLM, caching, etc.)

### Tests

**`tests/`** - All tests
- `load/` - Load testing scripts (NEW: organized separately)
- `test_*.py` - Unit and integration tests
- `conftest.py` - Pytest fixtures and configuration

### Documentation

**`docs/`** - All documentation
- Architecture, guides, runbooks, ADRs
- All `.md` files consolidated here for easy discovery

### Scripts

**`scripts/`** - Utility scripts
- `frontend/` - Frontend-related scripts
- Database initialization, validation, training scripts

### Data

**`data/`** - Data files
- Knowledge base
- Development databases
- Generated data

---

## 🚀 Quick Start

### Start the Server
```bash
python start_server.py
```

### Run Tests
```bash
# All tests
pytest tests/ -v

# Load tests
python tests/load/simple_load_test.py
```

### Start Frontend
```bash
# eBay Inventory UI
cd frontend-ebay-inventory
npm install && npm run dev

# Core UI
cd frontend-v2
npm install && npm run dev
```

---

## 📖 Documentation

### Getting Started
- **`README.md`** - Project overview and quick start
- **`docs/QUICKSTART.md`** - Detailed quick start guide
- **`docs/STATUS.md`** - Current project status

### Architecture
- **`docs/ARCHITECTURE.md`** - System architecture
- **`docs/ENGINE_ARCHITECTURE.md`** - Core engine architecture
- **`docs/ADAPTER_ARCHITECTURE.md`** - Adapter architecture

### Guides
- **`docs/LOAD_TESTING_GUIDE.md`** - Load testing guide
- **`docs/MIGRATION_GUIDE.md`** - Migration guide
- **`docs/PIPELINE_USAGE_GUIDE.md`** - Pipeline usage guide

### Operations
- **`docs/PLAYBOOK_PROD.md`** - Production playbook
- **`docs/RUNBOOK_SRE.md`** - SRE runbook
- **`docs/OBSERVABILITY_STRATEGY.md`** - Observability strategy

---

## 🔧 Configuration

### Environment Variables
- **`.env`** - Local environment variables (not in git)
- **`.env.example`** - Template with all variables documented
- **`.env.production.example`** - Production template

### Application Config
- **`config/`** - Application configuration files
- **`FlexiNexus_vision.ini`** - Project vision and goals

---

## 🧪 Testing

### Unit/Integration Tests
```bash
pytest tests/test_*.py -v
```

### Load Tests
```bash
# Simple load test
python tests/load/simple_load_test.py

# Advanced load test (requires Locust)
pip install locust
locust -f tests/load/load_test_ebay_wrapper.py --host=http://localhost:8000
```

### E2E Tests
```bash
pytest tests/test_*_e2e.py -v
```

---

## 📦 Dependencies

### Main Dependencies
- **`requirements.txt`** - All dependencies (consolidated)
- **`requirements/`** - Dependencies organized by category
  - `requirements-core.txt` - Core dependencies
  - `requirements-ml.txt` - ML dependencies
  - `requirements-dev.txt` - Development dependencies
  - `requirements-observability.txt` - Observability dependencies

---

## 🐳 Docker

### Development
```bash
docker-compose -f docker-compose.dev.yml up
```

### Production
```bash
docker-compose -f docker-compose.prod.yml up
```

### Observability Stack
```bash
docker-compose -f docker-compose.observability.yml up
```

---

## ☸️ Kubernetes

### Helm Charts
```bash
cd helm/flexinexus
helm install flexinexus .
```

### Raw Manifests
```bash
kubectl apply -k k8s/overlays/production
```

---

## 📊 Recent Changes

**2025-10-14**: Project reorganization
- Moved load testing scripts to `tests/load/`
- Moved documentation to `docs/`
- Moved frontend scripts to `scripts/frontend/`
- Moved database files to `data/`
- Created README files for new directories
- Updated configuration files

See **`docs/PROJECT_REORGANIZATION_REPORT.md`** for details.

---

## 🤝 Contributing

1. Follow the directory structure
2. Place tests in `tests/`
3. Place documentation in `docs/`
4. Place scripts in `scripts/`
5. Update README files when adding new directories

---

## 📞 Support

- **Documentation**: See `docs/` directory
- **Issues**: GitHub Issues
- **Discussions**: GitHub Discussions

---

**Last Updated**: 2025-10-14  
**Maintained By**: FlexiNexus Team

