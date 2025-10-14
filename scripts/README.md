# FlexiNexus Migration Scripts

This directory contains scripts for validating and tracking the FlexiNexus migration progress.

## Scripts Overview

### 1. `validate_migration.py` - Comprehensive Validation

**Purpose**: Complete validation of migration status, architecture integrity, and component health.

**Features**:
- ✅ Validates FlexiNexus Core imports
- ✅ Checks Bridge Layer functionality
- ✅ Verifies new routers are available
- ✅ Validates Packs (E-commerce, Finance, Ads)
- ✅ Detects circular dependencies
- ✅ Generates detailed report

**Usage**:
```bash
python scripts/validate_migration.py
```

**Output Example**:
```
🔍 Starting Migration Validation...
============================================================

📦 Validating FlexiNexus Core...
✅ UniversalDecisionEngine imported
✅ APIDiscoveryEngine imported
✅ HybridOntologyEngine imported
✅ HybridConsensusEngine imported
✅ AdapterGenerator imported
⚠️ Metrics registry not available: ...

🌉 Validating Bridge Layer...
✅ LegacyBridge initialized
✅ Migration progress: 46.9%

🛤️ Validating Routers...
✅ Cognitive Mesh router (FlexiNexus) imported
✅ Endpoint '/discover' found
✅ Endpoint '/map' found
...

============================================================
📊 VALIDATION REPORT
============================================================

✅ Successes: 15
⚠️ Warnings: 3
❌ Errors: 0

✅ VALIDATION PASSED
============================================================
```

**Exit Codes**:
- `0` - All validations passed
- `1` - Validation failed (errors found)

---

### 2. `quick_validate.py` - Quick Smoke Tests

**Purpose**: Fast validation for critical components only.

**Features**:
- ✅ Bridge Layer import
- ✅ Core Components import
- ✅ Routers import
- ✅ Packs import
- ✅ Migration progress display

**Usage**:
```bash
python scripts/quick_validate.py
```

**Output Example**:
```
🔍 Quick Migration Validation

✅ Bridge Layer: OK
   Progress: 46.9%
✅ Core Components: OK
✅ Cognitive Mesh Router: OK
   Endpoints: 9
✅ E-commerce Pack: OK
⚠️ Finance Pack: not yet implemented
✅ Metrics: OK

✅ ALL CRITICAL TESTS PASSED!
🚀 FlexiNexus migration is functional
```

**When to use**:
- Before starting development
- After making changes to FlexiNexus Core
- Quick sanity check

**Estimated runtime**: 5-10 seconds

---

## Running the Scripts

### Prerequisites

Ensure you're in the project root:
```bash
cd c:\Users\user\Downloads\FlexiNexus
```

### Option 1: Direct Python Execution

```bash
python scripts/validate_migration.py
python scripts/quick_validate.py
```

### Option 2: PowerShell

```powershell
# Comprehensive validation
python "c:\Users\user\Downloads\FlexiNexus\scripts\validate_migration.py"

# Quick validation
python "c:\Users\user\Downloads\FlexiNexus\scripts\quick_validate.py"
```

### Option 3: From Any Directory

```bash
# Set project root
$env:PYTHONPATH = "c:\Users\user\Downloads\FlexiNexus"

# Run scripts
python scripts/validate_migration.py
```

---

## Troubleshooting

### Issue: Import Errors

**Symptom**:
```
❌ Core Components: FAILED - cannot import name 'UniversalDecisionEngine'
```

**Cause**: FlexiNexus Core has import issues or circular dependencies.

**Solution**:
1. Check `flexinexus/core/__init__.py` exports
2. Verify no circular imports
3. Check for heavy imports blocking (PyTorch, ML models)

### Issue: Script Timeout

**Symptom**: Script hangs or takes >30 seconds

**Cause**: Heavy dependencies (PyTorch, ML models) loading on import.

**Solution**:
1. Check `flexinexus/core/universal_engine.py` for legacy imports
2. Remove or comment out lines 21, 42, 60 (legacy ML imports)
3. Implement lazy loading for heavy dependencies

### Issue: Bridge Layer Not Found

**Symptom**:
```
❌ Bridge Layer: FAILED - cannot import name 'get_bridge'
```

**Cause**: Bridge Layer exports not configured correctly.

**Solution**:
1. Check `flexinexus/bridge/__init__.py` has `get_bridge` in `__all__`
2. Verify `legacy_adapter.py` defines `get_bridge()` function

---

## Adding New Validations

### Example: Add validation for new router

```python
def validate_new_router(self):
    """Validate new router."""
    logger.info("\n🛤️ Validating New Router...")
    
    try:
        from flexinexus.routers.my_router import router
        self.successes.append("✅ New Router imported")
        
        # Check endpoints
        routes = [route.path for route in router.routes]
        if len(routes) > 0:
            self.successes.append(f"✅ Found {len(routes)} endpoints")
        else:
            self.warnings.append("⚠️ No endpoints found")
            
    except Exception as e:
        self.errors.append(f"❌ New Router import failed: {e}")
```

Then add to `validate_all()`:
```python
self.validate_new_router()
```

---

## Integration with CI/CD

### GitHub Actions Example

```yaml
name: Migration Validation

on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      
      - name: Install dependencies
        run: |
          pip install -r requirements-core.txt
      
      - name: Run validation
        run: |
          python scripts/validate_migration.py
```

### Pre-commit Hook

```bash
# .git/hooks/pre-commit
#!/bin/sh
python scripts/quick_validate.py
if [ $? -ne 0 ]; then
    echo "❌ Validation failed. Fix issues before committing."
    exit 1
fi
```

---

## Maintenance

### Keeping Scripts Updated

When adding new components to FlexiNexus:

1. **Add validation** in `validate_migration.py`
2. **Update expected imports** in both scripts
3. **Document** in this README
4. **Test** scripts after changes

### Regular Checks

Run validation scripts:
- ✅ Before each commit
- ✅ After merging branches
- ✅ Before deploying
- ✅ Weekly during migration

---

## Related Files

- `MIGRATION_STATUS.md` - Real-time migration progress
- `MIGRATION_SUMMARY.md` - Summary of accomplishments
- `NEXT_ACTIONS.md` - Next steps guide
- `TODAY_SUMMARY.md` - Daily summary

---

## Contact & Support

For issues with validation scripts:
1. Check this README first
2. Review error messages carefully
3. Check related migration documentation
4. Fix underlying issues (don't just skip validations!)

---

**Last Updated**: Now  
**Maintained By**: FlexiNexus Migration Team  
**Status**: ✅ Active