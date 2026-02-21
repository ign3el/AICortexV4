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
