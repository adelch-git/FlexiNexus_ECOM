# 🛠️ Tools Directory

Utility scripts for development, auditing, and maintenance.

## Audit Scripts

### `audit_post_implementation.py`

Comprehensive technical debt auditor that scans for:
- Obsolete files
- Code duplications
- Mock usage in tests
- TODO/FIXME comments

**Usage**:
```bash
python tools/audit_post_implementation.py
```

### `audit_technical_debt.py`

Legacy audit script - use `audit_post_implementation.py` instead.

### `audit_phase3_technical_debt.py`

Specialized auditor for PHASE 3 (Sample Data Enrichment) that checks:
- Temporary files
- Code duplications specific to PHASE 3
- Circular imports
- Mock usage in new tests
- Obsolete documentation

**Usage**:
```bash
python tools/audit_phase3_technical_debt.py
```

## Other Tools

### Shopify Tools

Located in `tools/shopify/` - TypeScript utilities for Shopify integration testing and data seeding.

## Best Practices

1. **Run audits regularly** before committing major features
2. **Zero tolerance** for technical debt - fix issues immediately
3. **100% real tests** - no mocks or simulations
4. **Clean as you go** - remove temporary files

## Maintenance

These scripts are maintained as part of the development workflow. Update them when:
- Adding new file patterns to ignore
- Introducing new code patterns to check
- Extending audit capabilities

