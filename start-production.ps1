# ALH Medical Production Startup Script
Write-Host "Starting ALH Medical Production Environment..." -ForegroundColor Green

# Check prerequisites
$nodeVersion = node --version 2>$null
$pythonVersion = python --version 2>$null

if (-not $nodeVersion) {
    Write-Host "Error: Node.js is required but not installed" -ForegroundColor Red
    exit 1
}

if (-not $pythonVersion) {
    Write-Host "Error: Python is required but not installed" -ForegroundColor Red
    exit 1
}

Write-Host "Node.js: $nodeVersion" -ForegroundColor Cyan
Write-Host "Python: $pythonVersion" -ForegroundColor Cyan

# Setup backend
Write-Host "Setting up backend environment..." -ForegroundColor Yellow
Set-Location "backend"

if (!(Test-Path "venv")) {
    Write-Host "Creating Python virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& "venv\Scripts\Activate.ps1"

Write-Host "Installing backend dependencies..." -ForegroundColor Yellow
pip install -r requirements.txt

Write-Host "Initializing database with dummy data..." -ForegroundColor Yellow
python -c "import asyncio; from app.services.dummy_data import init_dummy_data; asyncio.run(init_dummy_data())"

# Setup frontend
Write-Host "Setting up frontend environment..." -ForegroundColor Yellow
Set-Location "../frontend"

if (!(Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    npm install
}

Write-Host "Building frontend for production..." -ForegroundColor Yellow
npm run build

# Start services
Write-Host "Starting backend server..." -ForegroundColor Green
Set-Location "../backend"
Start-Process -FilePath "python" -ArgumentList "main.py" -WindowStyle Normal

Start-Sleep -Seconds 5

Write-Host "Starting frontend server..." -ForegroundColor Green
Set-Location "../frontend"
Start-Process -FilePath "npm" -ArgumentList "start" -WindowStyle Normal

Write-Host ""
Write-Host "=== ALH Medical Production Environment Started ===" -ForegroundColor Green
Write-Host "Frontend: http://localhost:3000" -ForegroundColor Cyan
Write-Host "Backend API: http://localhost:8000" -ForegroundColor Cyan
Write-Host "API Documentation: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host "WebSocket: ws://localhost:8000/api/v1/vitals/stream" -ForegroundColor Cyan
Write-Host ""
Write-Host "Demo Credentials:" -ForegroundColor Yellow
Write-Host "Email: demo@alh.com" -ForegroundColor White
Write-Host "Password: demo123" -ForegroundColor White
Write-Host ""
Write-Host "Features Available:" -ForegroundColor Yellow
Write-Host "✅ Full Authentication (Login/Logout/2FA)" -ForegroundColor Green
Write-Host "✅ Real-time Vital Monitoring" -ForegroundColor Green
Write-Host "✅ Therapy Session Management" -ForegroundColor Green
Write-Host "✅ Wallet & Payment System" -ForegroundColor Green
Write-Host "✅ Emergency Safety Protocols" -ForegroundColor Green
Write-Host "✅ Medical Data Tracking" -ForegroundColor Green
Write-Host "✅ Comprehensive Audit Logging" -ForegroundColor Green
Write-Host "✅ Responsive UI/UX" -ForegroundColor Green
Write-Host ""
Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Red

# Keep script running
try {
    while ($true) {
        Start-Sleep -Seconds 1
    }
} finally {
    Write-Host "Shutting down services..." -ForegroundColor Yellow
    Get-Process | Where-Object {$_.ProcessName -eq "node" -or $_.ProcessName -eq "python"} | Stop-Process -Force
}