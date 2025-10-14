# ═══════════════════════════════════════════════════════════════════
# eBay Inventory Mapping E2E Tests Runner (PowerShell)
# ═══════════════════════════════════════════════════════════════════

Write-Host "═══════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host "eBay Inventory Mapping Wrapper - E2E Test Suite" -ForegroundColor Cyan
Write-Host "═══════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
Write-Host ""

# Check if .env exists
if (-not (Test-Path ".env")) {
    Write-Host "❌ .env file not found!" -ForegroundColor Red
    Write-Host "   Please create .env from .env.example and configure eBay credentials."
    exit 1
}

# Load environment variables from .env
Get-Content .env | ForEach-Object {
    if ($_ -match '^\s*([^#][^=]*?)\s*=\s*(.*?)\s*$') {
        $name = $matches[1]
        $value = $matches[2]
        [Environment]::SetEnvironmentVariable($name, $value, "Process")
    }
}

# Check credentials
$clientId = $env:EBAY_CLIENT_ID
$clientSecret = $env:EBAY_CLIENT_SECRET

if ([string]::IsNullOrEmpty($clientId) -or [string]::IsNullOrEmpty($clientSecret)) {
    Write-Host "❌ eBay credentials not configured!" -ForegroundColor Red
    Write-Host "   Please set EBAY_CLIENT_ID and EBAY_CLIENT_SECRET in .env"
    exit 1
}

# Display environment
$ebayEnv = if ($env:EBAY_ENV) { $env:EBAY_ENV } else { "sandbox" }
$clientIdShort = $clientId.Substring(0, [Math]::Min(10, $clientId.Length))
Write-Host "Environment: $ebayEnv ($clientIdShort...)" -ForegroundColor Green
Write-Host ""

# Safety check for production
if ($ebayEnv -eq "production" -or $ebayEnv -eq "prod") {
    Write-Host "⚠️  WARNING: Running against PRODUCTION eBay API!" -ForegroundColor Yellow
    Write-Host "   Publish tests will be SKIPPED for safety."
    Write-Host ""
    $confirm = Read-Host "Continue? (yes/no)"
    if ($confirm -ne "yes") {
        Write-Host "Aborted."
        exit 0
    }
}

# Run tests
Write-Host "Running E2E tests..." -ForegroundColor Cyan
Write-Host ""

# Enable network tests
$env:E2E_NETWORK = "1"

# Run pytest with nice output
pytest tests/test_ebay_inventory_mapping_e2e.py `
    -v `
    -s `
    --tb=short `
    --color=yes `
    -m "e2e" `
    $args

$exitCode = $LASTEXITCODE

Write-Host ""
Write-Host "═══════════════════════════════════════════════════════════════════" -ForegroundColor Cyan
if ($exitCode -eq 0) {
    Write-Host "✅ ALL TESTS PASSED" -ForegroundColor Green
} else {
    Write-Host "❌ SOME TESTS FAILED" -ForegroundColor Red
}
Write-Host "═══════════════════════════════════════════════════════════════════" -ForegroundColor Cyan

exit $exitCode
