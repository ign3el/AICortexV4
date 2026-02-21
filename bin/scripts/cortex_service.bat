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
