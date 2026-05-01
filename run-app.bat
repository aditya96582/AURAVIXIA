@echo off
echo Starting ALH Medical App...
echo.

REM Check if PowerShell is available
powershell -Command "Get-Host" >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: PowerShell is required to run this application
    echo Please ensure PowerShell is installed and available in PATH
    pause
    exit /b 1
)

REM Run the PowerShell script
powershell -ExecutionPolicy Bypass -File "run-app.ps1"

pause