# ALH Medical App Startup Script
Write-Host "Starting ALH Medical App..." -ForegroundColor Green

# Check prerequisites
Write-Host "Checking prerequisites..." -ForegroundColor Yellow

# Check Node.js
try {
    $nodeVersion = node --version
    Write-Host "✓ Node.js version: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Error: Node.js is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Node.js 18+ from https://nodejs.org/" -ForegroundColor Yellow
    exit 1
}

# Check Python
try {
    $pythonVersion = python --version
    Write-Host "✓ Python version: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ from https://python.org/" -ForegroundColor Yellow
    exit 1
}

# Setup Frontend
Write-Host "`nSetting up frontend..." -ForegroundColor Yellow
Set-Location "frontend"

if (!(Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Cyan
    npm install
    if ($LASTEXITCODE -ne 0) {
        Write-Host "✗ Failed to install frontend dependencies" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "✓ Frontend dependencies already installed" -ForegroundColor Green
}

# Setup Backend
Write-Host "`nSetting up backend..." -ForegroundColor Yellow
Set-Location "../backend"

# Activate virtual environment
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "Activating Python virtual environment..." -ForegroundColor Cyan
    & "venv\Scripts\Activate.ps1"
} else {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Cyan
    python -m venv venv
    & "venv\Scripts\Activate.ps1"
}

# Install minimal backend dependencies
Write-Host "Installing backend dependencies..." -ForegroundColor Cyan
pip install fastapi uvicorn python-multipart pydantic python-jose[cryptography] passlib[bcrypt]

if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Failed to install backend dependencies" -ForegroundColor Red
    exit 1
}

# Start Backend
Write-Host "`nStarting backend server..." -ForegroundColor Green
$backendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    & "venv\Scripts\Activate.ps1"
    python simple_main.py
}

# Wait for backend to start
Write-Host "Waiting for backend to initialize..." -ForegroundColor Cyan
Start-Sleep -Seconds 5

# Test backend health
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 5
    Write-Host "✓ Backend is running and healthy" -ForegroundColor Green
} catch {
    Write-Host "⚠ Backend may still be starting up..." -ForegroundColor Yellow
}

# Start Frontend
Write-Host "`nStarting frontend server..." -ForegroundColor Green
Set-Location "../frontend"
$frontendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    npm run dev
}

# Wait for frontend to start
Write-Host "Waiting for frontend to initialize..." -ForegroundColor Cyan
Start-Sleep -Seconds 8

Write-Host "`n" + "="*60 -ForegroundColor Green
Write-Host "🎉 ALH Medical App is now running!" -ForegroundColor Green
Write-Host "="*60 -ForegroundColor Green
Write-Host ""
Write-Host "📱 Frontend (Web App):  http://localhost:3000" -ForegroundColor Cyan
Write-Host "🔧 Backend API:         http://localhost:8000" -ForegroundColor Cyan
Write-Host "📚 API Documentation:   http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""
Write-Host "🔐 Demo Login Credentials:" -ForegroundColor Yellow
Write-Host "   Email:    demo@alh.com" -ForegroundColor White
Write-Host "   Password: demo123" -ForegroundColor White
Write-Host ""
Write-Host "✨ Available Features:" -ForegroundColor Magenta
Write-Host "   • User Authentication & Login" -ForegroundColor White
Write-Host "   • Medical Dashboard" -ForegroundColor White
Write-Host "   • Mock Vital Monitoring (Heart Rate, SpO2, BP)" -ForegroundColor White
Write-Host "   • Safety Systems & Emergency Stop" -ForegroundColor White
Write-Host "   • Wallet Integration" -ForegroundColor White
Write-Host "   • Therapy Recommendations" -ForegroundColor White
Write-Host "   • Responsive Design (Mobile & Desktop)" -ForegroundColor White
Write-Host ""
Write-Host "🛑 To stop the app, press Ctrl+C" -ForegroundColor Red
Write-Host ""

# Keep script running and monitor jobs
try {
    while ($true) {
        # Check if jobs are still running
        if ($backendJob.State -eq "Failed" -or $backendJob.State -eq "Completed") {
            Write-Host "⚠ Backend process stopped unexpectedly" -ForegroundColor Yellow
            break
        }
        if ($frontendJob.State -eq "Failed" -or $frontendJob.State -eq "Completed") {
            Write-Host "⚠ Frontend process stopped unexpectedly" -ForegroundColor Yellow
            break
        }
        
        Start-Sleep -Seconds 2
    }
} finally {
    Write-Host "`nShutting down services..." -ForegroundColor Yellow
    
    # Stop jobs
    if ($backendJob) { Stop-Job $backendJob -ErrorAction SilentlyContinue }
    if ($frontendJob) { Stop-Job $frontendJob -ErrorAction SilentlyContinue }
    
    # Kill any remaining processes
    Get-Process | Where-Object {$_.ProcessName -eq "node" -and $_.CommandLine -like "*npm run dev*"} | Stop-Process -Force -ErrorAction SilentlyContinue
    Get-Process | Where-Object {$_.ProcessName -eq "python" -and $_.CommandLine -like "*simple_main.py*"} | Stop-Process -Force -ErrorAction SilentlyContinue
    
    Write-Host "✓ Services stopped" -ForegroundColor Green
}