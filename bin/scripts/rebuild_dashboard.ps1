#!/usr/bin/env pwsh
# Cortex V4 Dashboard Rebuilder

$CortexHome = "C:\AICortexV4"
$DashboardDir = "$CortexHome\dashboard"

Write-Host "Rebuilding Cortex V4 Dashboard..." -ForegroundColor Cyan
Push-Location $DashboardDir

if (Test-Path "package.json") {
    if (-not (Test-Path "node_modules")) {
        Write-Host "Installing dependencies..." -ForegroundColor Yellow
        npm install
    }
    
    Write-Host "Building for production..." -ForegroundColor Yellow
    npm run build
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "Build Complete!" -ForegroundColor Green
    } else {
        Write-Host "Build Failed!" -ForegroundColor Red
    }
} else {
    Write-Host "Error: dashboard not found." -ForegroundColor Red
}

Pop-Location
Pause
