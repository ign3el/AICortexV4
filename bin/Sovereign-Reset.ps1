# 🛡️ Agentic Cortex V3.0 - Sovereign Reset Script
# This script forcefully terminates all legacy V2 processes, DELETES legacy services, and restarts the V3.0 Engine.

Write-Host "Starting Sovereign Reset (V3.0)..." -ForegroundColor Cyan

# 1. Stop and DELETE Legacy Services
Write-Host "Purging legacy Windows services..." -ForegroundColor Yellow
$servicesToPurge = @("AIAgenticCortexV2", "CortexLauncherService")

foreach ($svcName in $servicesToPurge) {
    if (Get-Service -Name $svcName -ErrorAction SilentlyContinue) {
        Write-Host "   Stopping and Deleting service: $svcName"
        Stop-Service -Name $svcName -Force -ErrorAction SilentlyContinue
        sc.exe delete $svcName
    }
}

# 2. Kill all Python processes related to Kernel or MCP
Write-Host "Terminating all Python instances..." -ForegroundColor Red
$processes = Get-Process | Where-Object { $_.ProcessName -match "python" }
foreach ($p in $processes) {
    try {
        $cmd = (Get-WmiObject Win32_Process -Filter "ProcessId=$($p.Id)").CommandLine
        if ($cmd -match "kernel.py" -or $cmd -match "mcp_adapter.py" -or $cmd -match "AICortexV3" -or $cmd -match "AIAgenticCortexV2") {
            Write-Host "   Killing PID $($p.Id): $cmd"
            Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue
        }
    } catch {
        # Some processes might exit or be inaccessible
    }
}

# 3. Force Clear Port 8888
Write-Host "Clearing Port 8888..." -ForegroundColor Yellow
$connections = Get-NetTCPConnection -LocalPort 8888 -ErrorAction SilentlyContinue
foreach ($conn in $connections) {
    if ($conn.OwningProcess -ne 0) {
        Stop-Process -Id $conn.OwningProcess -Force -ErrorAction SilentlyContinue
    }
}

# 4. Clear Python Cache (__pycache__)
Write-Host "Purging Python bytecode cache..." -ForegroundColor Yellow
if (Test-Path "C:\AICortexV3") {
    $pycaches = Get-ChildItem -Path "C:\AICortexV3" -Filter "__pycache__" -Recurse -Directory
    foreach ($cache in $pycaches) {
        Remove-Item -Path $cache.FullName -Recurse -Force -ErrorAction SilentlyContinue
    }
}

# 5. Set Sovereign Environment
Write-Host "Aligning Environment: CORTEX_HOME=C:\AICortexV3" -ForegroundColor Green
[System.Environment]::SetEnvironmentVariable("CORTEX_HOME", "C:\AICortexV3", "Machine")
$env:CORTEX_HOME = "C:\AICortexV3"

# 6. Restart Kernel
Write-Host "Starting Sovereign Kernel (V3.0)..." -ForegroundColor Green
if (Test-Path "C:\AICortexV3\bin\start_kernel.bat") {
    Start-Process -FilePath "C:\AICortexV3\bin\start_kernel.bat" -WindowStyle Hidden
} else {
    Write-Host "ERROR: start_kernel.bat not found!" -ForegroundColor Red
}

# 7. Restart MCP Adapter
Write-Host "Starting V5.1 MCP Bridge..." -ForegroundColor Green
if (Test-Path "C:\AICortexV3\mcp_adapter.py") {
    Start-Process -FilePath "C:\Python314\python.exe" -ArgumentList "C:\AICortexV3\mcp_adapter.py" -WindowStyle Hidden
} else {
    Write-Host "ERROR: mcp_adapter.py not found!" -ForegroundColor Red
}

Write-Host "Sovereign Reset Complete. Port 8888 is now served by V3.0." -ForegroundColor Cyan
Write-Host "Please 'Restart/Reload MCP Servers' in your IDE now." -ForegroundColor White
