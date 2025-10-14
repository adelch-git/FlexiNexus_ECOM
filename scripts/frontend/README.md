# Frontend Scripts

This directory contains scripts for launching and managing FlexiNexus frontend applications.

## Files

### `main_frontend.py`
Launcher script for the FlexiNexus frontend application.

**Usage:**
```bash
python scripts/frontend/main_frontend.py
```

## Frontend Applications

FlexiNexus has two frontend applications:

### 1. eBay Inventory Mapping UI (`frontend-ebay-inventory/`)
Production-ready React/Next.js application for eBay inventory mapping.

**Features:**
- eBay item search and selection
- AI-powered mapping recommendations
- Mapping preview and validation
- Bulk mapping operations
- Real-time sync status

**Start:**
```bash
cd frontend-ebay-inventory
npm install
npm run dev
```

**Access:** http://localhost:3000

### 2. FlexiNexus Core UI (`frontend-v2/`)
Next.js application for FlexiNexus core features.

**Features:**
- Universal API explorer
- Ontology management
- Adapter configuration
- System monitoring

**Start:**
```bash
cd frontend-v2
npm install
npm run dev
```

**Access:** http://localhost:3001

## Related Documentation

- **`frontend-ebay-inventory/README.md`** - eBay Inventory UI documentation
- **`frontend-ebay-inventory/ARCHITECTURE_UI.md`** - UI architecture
- **`frontend-v2/README.md`** - Core UI documentation

