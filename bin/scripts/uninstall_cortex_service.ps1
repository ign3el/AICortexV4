#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Uninstalls the Cortex Kernel Windows service.
.DESCRIPTION
    This script stops and removes the Cortex Kernel service using nssm.
.NOTES
    Requires Administrator privileges to remove a Windows service.
#>

param(
    [string]$ServiceName = "CortexKernelV4"
)

# --- 1. SCRIPT INITIALIZATION AND VALIDATION ---

# Check for Administrator rights
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Error "This script must be run as Administrator to remove services."
    exit 1
}

# Set dynamic paths
# Set dynamic paths
$CORTEX_HOME = Resolve-Path "$PSScriptRoot\..\.." | Select-Object -ExpandProperty Path
$BinDir = Join-Path -Path $CORTEX_HOME -ChildPath "bin"
$NssmExe = Join-Path -Path $BinDir -ChildPath "nssm.exe"


# Validate that nssm.exe exists
if (-not (Test-Path $NssmExe)) {
    Write-Error "nssm.exe not found at '$NssmExe'. Cannot uninstall the service without it."
    exit 1
}

# --- 2. SERVICE UNINSTALLATION ---

Write-Host "--- Uninstalling '$ServiceName' service..." -ForegroundColor Yellow

# Check if the service exists
$svc = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if (-not $svc) {
    Write-Host "Service '$ServiceName' is not installed. Nothing to do." -ForegroundColor Green
    exit 0
}

# Stop the service
Write-Host "Stopping service..."
Stop-Service -Name $ServiceName -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 1

# Remove the service using nssm
Write-Host "Removing service..."
& $NssmExe remove $ServiceName confirm

Start-Sleep -Seconds 1

# Final verification
$svc = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if (-not $svc) {
    Write-Host "Service '$ServiceName' was removed successfully." -ForegroundColor Green
} else {
    Write-Error "Failed to remove the service. You may need to remove it manually using 'sc.exe delete $ServiceName'."
}

Write-Host ""
