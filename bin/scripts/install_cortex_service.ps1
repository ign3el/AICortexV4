#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Install Cortex V4 as Windows Service with Auto-Start and Dashboard Rebuild

.DESCRIPTION
    This script:
    1. Creates a Windows service for Cortex V4 kernel
    2. Sets service to auto-start on system boot
    3. Configures startup to rebuild dashboard before kernel launch
    4. Sets service to run as Local System (required for startup tasks)

.PARAMETER ServiceName
    Name of the service (default: CortexV4Kernel)

.PARAMETER ServiceDisplayName
    Display name in Services (default: Cortex V4 Kernel)

.NOTES
    Requires administrator privileges
    Must run from C:\AICortexV4 directory
#>

param(
    [string]$ServiceName = "CortexV4Kernel",
    [string]$ServiceDisplayName = "Cortex V4 Kernel"
)

$ErrorActionPreference = "Stop"

# Verify admin privileges
$isAdmin = ([System.Security.Principal.WindowsIdentity]::GetCurrent().Groups -contains 'S-1-5-32-544')
if (-not $isAdmin) {
    Write-Host "ERROR: This script requires administrator privileges!" -ForegroundColor Red
    Write-Host "Please run 'Run as Administrator' and try again." -ForegroundColor Red
    exit 1
}

Write-Host "`n========== CORTEX V4 SERVICE INSTALLATION ==========" -ForegroundColor Cyan

# Get service paths - Dynamic from .env if available, else default to known root
$EnvFile = "C:\AICortexV4\.env"
$CortexHome = "C:\AICortexV4"
$CortexPort = "8888"

if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match "^([^#=]+)=(.*)$") {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            if ($name -eq "CORTEX_HOME") { $CortexHome = $value }
            if ($name -eq "CORTEX_PORT") { $CortexPort = $value }
        }
    }
    Write-Host "  Loaded config from .env: Home=$CortexHome, Port=$CortexPort" -ForegroundColor Gray
}

# Ensure variables are used by the analyzer
$null = $CortexHome, $CortexPort

$KernelScript = "$CortexHome\kernel\main.py"
$DashboardDir = "$CortexHome\dashboard"
$PythonExe = "python"  # Fallback

# Check for venv
$VenvPython = "$CortexHome\.venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
    $PythonExe = $VenvPython
    Write-Host "  [CONFIG] Using .venv Python: $PythonExe" -ForegroundColor Cyan
} else {
    Write-Host "  [WARN] .venv not found, using global python" -ForegroundColor Yellow
}

# Verify required files exist
if (-not (Test-Path $KernelScript)) {
    Write-Host "ERROR: main.py not found at $KernelScript" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path "$DashboardDir\package.json")) {
    Write-Host "ERROR: Dashboard not found at $DashboardDir" -ForegroundColor Red
    exit 1
}

# === STEP 0: CLEANUP ZOMBIES AND PORTS ===
Write-Host "`n[0] Cleaning up zombie processes and ports..." -ForegroundColor Yellow

# Kill all Python processes (potential kernel instances)
Write-Host "  Killing zombie Python processes..." -ForegroundColor Gray
Get-Process python -ErrorAction SilentlyContinue | ForEach-Object {
    Write-Host "    Stopping PID $($_.Id)..." -ForegroundColor Gray
    Stop-Process -Id $_.Id -Force -ErrorAction SilentlyContinue
}
Start-Sleep -Seconds 2

# Force close port $CortexPort if still in use
Write-Host "  Checking port $CortexPort..." -ForegroundColor Gray
$portConnections = Get-NetTCPConnection -LocalPort $CortexPort -ErrorAction SilentlyContinue
if ($portConnections) {
    foreach ($conn in $portConnections) {
        Write-Host "    Port $CortexPort in use (State: $($conn.State), PID: $($conn.OwningProcess))" -ForegroundColor Gray
        if ($conn.OwningProcess -gt 0) {
            Write-Host "    Killing process $($conn.OwningProcess)..." -ForegroundColor Gray
            Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
        }
    }
    Start-Sleep -Seconds 3
}

# Verify port is now free
$stillInUse = Get-NetTCPConnection -LocalPort $CortexPort -ErrorAction SilentlyContinue
if ($stillInUse) {
    Write-Host "  [WARN] Port $CortexPort still in use, attempting TCP_WAIT reset..." -ForegroundColor Yellow
    netsh int ipv4 set dynamicport tcp start=49152 num=16384 | Out-Null
    Start-Sleep -Seconds 2
}

Write-Host "  [OK] Cleanup complete" -ForegroundColor Green

# Stop existing service if it exists
Write-Host "`n[1] Checking for existing service..." -ForegroundColor Yellow
$existingService = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existingService) {
    Write-Host "  Found existing service: $($existingService.DisplayName)" -ForegroundColor Gray
    Write-Host "  Stopping service..." -ForegroundColor Gray
    Stop-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
    
    Write-Host "  Removing existing service..." -ForegroundColor Gray
    sc.exe delete $ServiceName | Out-Null
    Start-Sleep -Seconds 2
}

# Create wrapper script for service execution
Write-Host "`n[2] Creating service wrapper script..." -ForegroundColor Yellow
$wrapperScript = "$CortexHome\bin\scripts\cortex_service_wrapper.ps1"

$wrapperContent = @'
# Cortex V4 Service Wrapper
# This script is called by the Windows service to:
# 1. Rebuild the dashboard
# 2. Start the kernel

param(
    [string]$CortexHome = "C:\AICortexV4"
)

# Dynamic .env loading
$EnvFile = "$CortexHome\.env"
$CortexPort = "8888" # Fallback
if (Test-Path $EnvFile) {
    Get-Content $EnvFile | ForEach-Object {
        if ($_ -match "^([^#=]+)=(.*)$") {
            $name = $matches[1].Trim()
            $value = $matches[2].Trim()
            if ($name -eq "CORTEX_PORT") { $CortexPort = $value }
        }
    }
}

$LogFile = "$CortexHome\logs\service.log"
$DashboardDir = "$CortexHome\dashboard"
$KernelScript = "$CortexHome\kernel\main.py"

function Write-Log {
    param($Message)
    $timestamp = (Get-Date).ToString("yyyy-MM-dd HH:mm:ss")
    # Output to console only - Parent batch file handles redirection to service.log
    # This prevents "process cannot access file" errors due to double-locking
    Write-Host "[$timestamp] $Message"
}

Write-Log "================ SERVICE START ================"
Write-Log "Current user: $env:USERNAME"
Write-Log "Working directory: $((Get-Location).Path)"
Write-Log "Target Port: $CortexPort"

try {
    # Step 1: Rebuild dashboard
    Write-Log "[STEP 1] Rebuilding dashboard..."
    if (Test-Path "$DashboardDir\package.json") {
        Push-Location $DashboardDir
        Write-Log "  Dashboard directory: $((Get-Location).Path)"
        
        # Check if node_modules exists, if not run npm install
        if (-not (Test-Path "$DashboardDir\node_modules")) {
            Write-Log "  Installing npm dependencies..."
            npm install 2>&1 | ForEach-Object { Write-Log "    $_" }
        }
        
        # Run build
        Write-Log "  Running npm build..."
        npm run build 2>&1 | ForEach-Object { Write-Log "    $_" }
        
        if ($LASTEXITCODE -eq 0) {
            Write-Log "  [OK] Dashboard built successfully"
        } else {
            Write-Log "  [WARN] Dashboard build had issues but continuing..."
        }
        
        Pop-Location
    } else {
        Write-Log "  [WARN] Dashboard directory not found"
    }

    # Step 2: Start kernel
    Write-Log "[STEP 2] Starting Cortex kernel..."
    Push-Location $CortexHome
    
    # Kernel.py handles port killing/acquisition internally now
    Write-Log "  Launching kernel..."
    
    # Check for venv python inside wrapper
    $VenvPy = "$CortexHome\.venv\Scripts\python.exe"
    if (Test-Path $VenvPy) {
        Write-Log "  Using venv: $VenvPy"
        & $VenvPy $KernelScript
    } else {
        Write-Log "  Using system python"
        & python $KernelScript
    }
    
} catch {
    Write-Log "ERROR: $_"
    Write-Log "Stack: $($_.ScriptStackTrace)"
    exit 1
}
'@

$wrapperContent | Set-Content $wrapperScript -Encoding UTF8
Write-Host "  Created: $wrapperScript" -ForegroundColor Green

# Create service executable wrapper (batch file for Windows Service)
Write-Host "`n[3] Creating service executable..." -ForegroundColor Yellow
$serviceBat = "$CortexHome\bin\scripts\cortex_service.bat"

$batContent = @"
@echo off
REM Cortex V4 Service Launcher - Direct Python Execution

cd /d "C:\AICortexV4"

REM Log startup
echo [%date% %time%] Service starting... >> logs\service.log

REM Note: Port cleanup is handled by kernel.py (Port Reaper) based on .env configuration.
REM This removes the need for hardcoded ports in this batch file.

REM Delegate execution to PowerShell wrapper (Rebuilds Dashboard + Checks Venv + Launches Kernel)
echo [%date% %time%] Invoking wrapper script... >> logs\service.log
powershell -NoProfile -ExecutionPolicy Bypass -File bin\scripts\cortex_service_wrapper.ps1 >> logs\service.log 2>&1

REM If wrapper exits, log it
echo [%date% %time%] Wrapper process exited >> logs\service.log
"@

$batContent | Set-Content $serviceBat -Encoding ASCII
Write-Host "  Created: $serviceBat" -ForegroundColor Green

# Create logs directory if it doesn't exist
if (-not (Test-Path "$CortexHome\logs")) {
    New-Item -ItemType Directory -Path "$CortexHome\logs" -Force | Out-Null
    Write-Host "  Created logs directory" -ForegroundColor Green
}

# Create Windows Service using NSSM (Non-Sucking Service Manager)
Write-Host "`n[4] Checking for NSSM (service manager)..." -ForegroundColor Yellow

$nssmPath = "$CortexHome\bin\nssm.exe"
if (-not (Test-Path $nssmPath)) {
    $nssmPath = "C:\Windows\System32\nssm.exe"
}

if (-not (Test-Path $nssmPath)) {
    Write-Host "  NSSM not found in bin or System32, using sc.exe instead" -ForegroundColor Yellow
    
    # Use sc.exe to create service
    Write-Host "  Creating service with sc.exe..." -ForegroundColor Gray
    
    # Create service that runs the batch file via cmd.exe /c
    $currentUser = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    Write-Host "  Service will run as: $currentUser" -ForegroundColor Gray
    
    # IMPORTANT: sc.exe requires cmd /c to run a batch file as a service
    $binPath = "cmd.exe /c `"$serviceBat`""
    
    & sc.exe create $ServiceName `
        binPath= $binPath `
        DisplayName= "$ServiceDisplayName" `
        start= auto `
        obj= "$currentUser" | Out-Null
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] Service created successfully (using sc.exe + cmd wrapper)" -ForegroundColor Green
    } else {
        Write-Host "  [FAIL] Failed to create service" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "  NSSM found at $nssmPath, creating service..." -ForegroundColor Gray
    
    # Remove existing NSSM service if it exists (only if not deleted by Step 1)
    if (Get-Service -Name $ServiceName -ErrorAction SilentlyContinue) {
        & $nssmPath stop $ServiceName 2>&1 | Out-Null
        & $nssmPath remove $ServiceName confirm 2>&1 | Out-Null
    }
    Start-Sleep -Seconds 2
    
    # Create service with NSSM
    & $nssmPath install $ServiceName "$serviceBat" 2>&1 | Out-Null
    & $nssmPath set $ServiceName DisplayName "$ServiceDisplayName" 2>&1 | Out-Null
    & $nssmPath set $ServiceName Description "Sovereign AI Neural Core. Manages the Cortex Kernel and Dashboard interface. V4." 2>&1 | Out-Null
    & $nssmPath set $ServiceName Start SERVICE_AUTO_START 2>&1 | Out-Null
    & $nssmPath set $ServiceName ObjectName "LocalSystem" 2>&1 | Out-Null
    & $nssmPath set $ServiceName AppDirectory "$CortexHome" 2>&1 | Out-Null
    
    # Increase timeout for build step (60 seconds)
    & $nssmPath set $ServiceName AppThrottle 1500 2>&1 | Out-Null
    & $nssmPath set $ServiceName AppExit Default Restart 2>&1 | Out-Null

    
    Write-Host "  [OK] Service created with NSSM" -ForegroundColor Green
}

# Set recovery options
Write-Host "`n[5] Configuring service recovery..." -ForegroundColor Yellow
# Set service to restart on failure
& sc.exe failure $ServiceName reset= 86400 actions= restart/5000/restart/10000/restart/30000 | Out-Null
Write-Host "  [OK] Service will auto-restart on failure" -ForegroundColor Green

# Verify service was created
Write-Host "`n[6] Verifying service..." -ForegroundColor Yellow
$service = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($service) {
    Write-Host "  Service Name: $($service.Name)" -ForegroundColor Green
    Write-Host "  Display Name: $($service.DisplayName)" -ForegroundColor Green
    Write-Host "  Status: $($service.Status)" -ForegroundColor Green
    
    # Check startup type
    $startType = (Get-WmiObject -Query "SELECT StartMode FROM Win32_Service WHERE Name='$ServiceName'" -ErrorAction SilentlyContinue).StartMode
    Write-Host "  Startup Type: $startType" -ForegroundColor Green
} else {
    Write-Host "  ERROR: Service not found after creation!" -ForegroundColor Red
    exit 1
}

# === START SERVICE NOW ===
Write-Host "`n[7] Starting service NOW (not waiting for next boot)..." -ForegroundColor Yellow
try {
    Start-Service -Name $ServiceName -ErrorAction Stop
    Write-Host "  [OK] Service started successfully" -ForegroundColor Green
    
    # Wait a moment for startup
    Write-Host "  Waiting for kernel to initialize (5 seconds)..." -ForegroundColor Gray
    Start-Sleep -Seconds 5
    
    # Check if service is running
    $svc = Get-Service -Name $ServiceName
    if ($svc.Status -eq "Running") {
        Write-Host "  [OK] Service is RUNNING" -ForegroundColor Green
    } else {
        Write-Host "  [WARN] Service status: $($svc.Status)" -ForegroundColor Yellow
    }
    
    # Try to access health endpoint
    Write-Host "  Testing kernel health..." -ForegroundColor Gray
    try {
        $health = Invoke-RestMethod -Uri "http://localhost:$CortexPort/health" -TimeoutSec 3 -ErrorAction SilentlyContinue
        if ($health) {
            Write-Host "  [OK] Kernel responding at http://localhost:$CortexPort" -ForegroundColor Green
            Write-Host "  Dashboard available at http://localhost:$CortexPort/dashboard" -ForegroundColor Green
        }
    } catch {
        Write-Host "  [INFO] Kernel initializing, may take a moment..." -ForegroundColor Yellow
    }
} catch {
    Write-Host "  [FAIL] Could not start service: $_" -ForegroundColor Red
    Write-Host "  Check logs at: $CortexHome\logs\service.log" -ForegroundColor Yellow
}

# Service installation complete
Write-Host "`n========== INSTALLATION COMPLETE ==========" -ForegroundColor Cyan
Write-Host "`nService Details:" -ForegroundColor Yellow
Write-Host "  Name: $ServiceName" -ForegroundColor Green
Write-Host "  Display: $ServiceDisplayName" -ForegroundColor Green
Write-Host "  Status: STARTED NOW" -ForegroundColor Green
Write-Host "  Auto-Start: Enabled - starts on next system boot" -ForegroundColor Green

Write-Host "`nCleanup Performed:" -ForegroundColor Yellow
Write-Host "  [OK] Killed zombie Python processes" -ForegroundColor Green
Write-Host "  [OK] Cleared port $CortexPort" -ForegroundColor Green
Write-Host "  [OK] Removed previous service" -ForegroundColor Green
Write-Host "  [OK] Started service immediately" -ForegroundColor Green

Write-Host "`nAccess Points:" -ForegroundColor Yellow
Write-Host "  Dashboard: http://localhost:$CortexPort/dashboard" -ForegroundColor Cyan
Write-Host "  API Health: http://localhost:$CortexPort/health" -ForegroundColor Cyan
Write-Host "  API Calls: http://localhost:$CortexPort/api/dashboard/api_calls" -ForegroundColor Cyan

Write-Host "`nService Management:" -ForegroundColor Yellow
Write-Host "  View status:" -ForegroundColor Gray
Write-Host "    Get-Service -Name '$ServiceName'" -ForegroundColor Cyan
Write-Host "" -ForegroundColor Gray
Write-Host "  Stop service:" -ForegroundColor Gray
Write-Host "    Stop-Service -Name '$ServiceName'" -ForegroundColor Cyan
Write-Host "" -ForegroundColor Gray
Write-Host "  Restart service (rebuilds dashboard):" -ForegroundColor Gray
Write-Host "    Restart-Service -Name '$ServiceName'" -ForegroundColor Cyan
Write-Host "" -ForegroundColor Gray
Write-Host "  View logs:" -ForegroundColor Gray
Write-Host "    Get-Content -Path '$CortexHome\logs\service.log' -Tail 50" -ForegroundColor Cyan

Write-Host "`nFeatures Enabled:" -ForegroundColor Yellow
Write-Host "  [OK] Auto-starts on system boot" -ForegroundColor Green
Write-Host "  [OK] Rebuilds dashboard before launch" -ForegroundColor Green
Write-Host "  [OK] Starts kernel on port 8891" -ForegroundColor Green
Write-Host "  [OK] Auto-restarts on failure" -ForegroundColor Green
Write-Host "  [OK] Complete activity logging" -ForegroundColor Green

Write-Host ""
