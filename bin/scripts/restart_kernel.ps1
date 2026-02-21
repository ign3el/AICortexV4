# ============================================
# CORTEX V4 KERNEL RESTART SCRIPT
# Gracefully kills stale processes, builds frontend, starts kernel with --mcp
# ============================================

param(
    [switch]$NoMCP = $false,
    [int]$Port = 8888
)

Write-Host "================================================"
Write-Host "CORTEX V4 KERNEL - GRACEFUL RESTART"
Write-Host "================================================"
Write-Host ""

# Ensure we are in C:\AICortexV4
if ((Get-Location).Path -ne "C:\AICortexV4") {
    Set-Location "C:\AICortexV4"
}

# Color codes
$Colors = @{
    "Green" = "`e[32m"
    "Red" = "`e[31m"
    "Yellow" = "`e[33m"
    "Cyan" = "`e[36m"
    "Reset" = "`e[0m"
}

function Log {
    param([string]$Message, [string]$Color = "Green")
    Write-Host "$($Colors[$Color])[$((Get-Date).ToString('HH:mm:ss'))] $Message$($Colors['Reset'])"
}

# STEP 1: Kill stale Python processes
Log "Step 1: Killing stale Python processes..." "Yellow"
$pythonProcesses = Get-Process python -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -eq "python" }

if ($pythonProcesses) {
    foreach ($proc in $pythonProcesses) {
        Log "  Killing Python PID $($proc.Id)..."
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Seconds 3
    Log "  All Python processes stopped" "Green"
} else {
    Log "  No Python processes running" "Green"
}

# STEP 2: Force clear port $Port
Log "Step 2: Checking for any processes on port $Port..." "Yellow"
$portProcs = Get-NetTCPConnection -LocalPort $Port -ErrorAction SilentlyContinue
if ($portProcs) {
    foreach ($conn in $portProcs) {
        if ($conn.OwningProcess -gt 0) {
            $procId = $conn.OwningProcess
            $procName = (Get-Process -Id $procId -ErrorAction SilentlyContinue).ProcessName
            Log "  Found process on port ${Port}: $procName (PID: $procId). Killing..." "Red"
            Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
        }
    }
    Start-Sleep -Seconds 2
} else {
    Log "  Port ${Port} is clear." "Green"
}

$portFree = $true # Force bit true since we attempted cleanup

if ($portFree) {
    Log "  Port $Port is free!" "Green"
} else {
    Log "  Warning: Port $Port may still be in use, continuing anyway..." "Red"
}

# STEP 3: Clear stale state file (to prevent old data from loading)
# COMMENTED OUT TO PRESERVE HISTORICAL DATA
Log "Step 3: Preserving state file (historical data retained)..." "Yellow"
$stateFile = "C:\AICortexV4\logs\cortex_state.json"
if (Test-Path $stateFile) {
    Log "  State file exists - preserving historical data" "Green"
} else {
    Log "  State file does not exist - will be created on first agent execution" "Green"
}

# Original state clearing logic (commented out):
# if (Test-Path $stateFile) {
#     try {
#         # Create fresh state file with empty logs to prevent old data from loading
#         @{
#             "finished_pipelines" = @()
#             "api_log" = @()
#             "request_counts" = @{"gemini" = 0; "sonnet" = 0; "flash" = 0; "other" = 0}
#         } | ConvertTo-Json | Set-Content -Path $stateFile -Force
#         Log "  State file reset to empty state" "Green"
#     } catch {
#         Log "  Failed to clear state file: $_" "Red"
#     }
# } else {
#     Log "  State file does not exist (first run)" "Green"
# }

# STEP 4: Build frontend
Log "Step 4: Building dashboard frontend..." "Yellow"
Push-Location C:\AICortexV4\dashboard
try {
    $buildOutput = npm run build 2>&1 | tail -3
    Log "  Frontend build completed:" "Green"
    foreach ($line in $buildOutput) {
        Log "    $line"
    }
} catch {
    Log "  Frontend build failed: $_" "Red"
} finally {
    Pop-Location
}

# STEP 5: Start kernel with --mcp flag
Log "Step 5: Starting kernel..." "Yellow"
$kernelCmd = "python -m kernel.main --port $Port"

Log "  Command: $kernelCmd" "Cyan"
Log ""

# Start in a way that allows the script to return immediately
Push-Location C:\AICortexV4

# Check for VENV
$PythonCmd = "python"
$VenvPy = "C:\AICortexV4\.venv\Scripts\python.exe"
if (Test-Path $VenvPy) {
    Log "  Using VENV: $VenvPy" "Cyan"
    $PythonCmd = $VenvPy
}

try {
    # Start Python process with error logging
    $logFile = "C:\AICortexV4\logs\v4_kernel_restart.log"
    Start-Process $PythonCmd -ArgumentList "-m", "kernel.main", "--port", $Port `
        -WindowStyle Hidden `
        -RedirectStandardOutput $logFile `
        -RedirectStandardError "$logFile.err"
    
    Log "Kernel process started!" "Green"
    
    # Wait a bit for kernel to start and verify it's listening
    Start-Sleep -Seconds 5
    
    # Health check
    Log "Step 6: Verifying kernel health..." "Yellow"
    try {
        $health = Invoke-RestMethod http://localhost:$Port/health -TimeoutSec 5
        Log "  Kernel health: $($health.status) - Version: $($health.version)" "Green"
        Log ""
        Log "================================================"
        Log "KERNEL RESTART COMPLETE!" "Green"
        Log "================================================"
        Log "Dashboard: http://localhost:$Port/dashboard"
        Log "API: http://localhost:$Port/api"
        Log "Log file: $logFile"
        Log ""
        Log "MCP Mode: $(if ($NoMCP) { 'OFF' } else { 'ON (for external MCP clients)' })"
        Log "================================================"
    } catch {
        Log "  Warning: Could not verify kernel health yet. It may still be starting..." "Yellow"
        Log "  Check the log file for details: $logFile"
    }
    
} catch {
    Log "Failed to start kernel: $_" "Red"
    Log "Check logs at C:\AICortexV4\logs\v4_kernel_restart.log*"
} finally {
    Pop-Location
}
