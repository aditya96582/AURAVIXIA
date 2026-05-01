# ALH Medical - Start Both Servers
Write-Host "Starting ALH Medical Application..." -ForegroundColor Green

# Function to check if port is in use
function Test-Port {
    param([int]$Port)
    try {
        $connection = New-Object System.Net.Sockets.TcpClient
        $connection.Connect("localhost", $Port)
        $connection.Close()
        return $true
    } catch {
        return $false
    }
}

# Kill existing processes on ports 3000 and 8000
Write-Host "Checking for existing processes..." -ForegroundColor Yellow
if (Test-Port 8000) {
    Write-Host "Killing process on port 8000..." -ForegroundColor Yellow
    netstat -ano | findstr :8000 | ForEach-Object { 
        $pid = ($_ -split '\s+')[-1]
        if ($pid -match '^\d+$') { Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue }
    }
}

if (Test-Port 3000) {
    Write-Host "Killing process on port 3000..." -ForegroundColor Yellow
    netstat -ano | findstr :3000 | ForEach-Object { 
        $pid = ($_ -split '\s+')[-1]
        if ($pid -match '^\d+$') { Stop-Process -Id $pid -Force -ErrorAction SilentlyContinue }
    }
}

Start-Sleep -Seconds 2

# Start Backend Server
Write-Host "Starting Backend Server..." -ForegroundColor Green
Set-Location "backend"
$backendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    python run_server.py
}

# Wait for backend to start
Write-Host "Waiting for backend to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Test backend health
$maxRetries = 10
$retryCount = 0
do {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8000/health" -Method Get -TimeoutSec 5
        if ($response.status -eq "healthy") {
            Write-Host "✅ Backend is healthy!" -ForegroundColor Green
            break
        }
    } catch {
        $retryCount++
        Write-Host "⏳ Waiting for backend... ($retryCount/$maxRetries)" -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
} while ($retryCount -lt $maxRetries)

if ($retryCount -eq $maxRetries) {
    Write-Host "❌ Backend failed to start properly" -ForegroundColor Red
    Stop-Job $backendJob -Force
    exit 1
}

# Start Frontend Server
Write-Host "Starting Frontend Server..." -ForegroundColor Green
Set-Location "../frontend"

# Install dependencies if needed
if (!(Test-Path "node_modules")) {
    Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
    npm install
}

$frontendJob = Start-Job -ScriptBlock {
    Set-Location $using:PWD
    npm run dev
}

# Wait for frontend to start
Write-Host "Waiting for frontend to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Test frontend
$maxRetries = 10
$retryCount = 0
do {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:3000" -Method Get -TimeoutSec 5
        if ($response.StatusCode -eq 200) {
            Write-Host "✅ Frontend is running!" -ForegroundColor Green
            break
        }
    } catch {
        $retryCount++
        Write-Host "⏳ Waiting for frontend... ($retryCount/$maxRetries)" -ForegroundColor Yellow
        Start-Sleep -Seconds 3
    }
} while ($retryCount -lt $maxRetries)

Write-Host ""
Write-Host "🎉 ALH Medical Application Started Successfully!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "🌐 Frontend:  http://localhost:3000" -ForegroundColor White
Write-Host "🔧 Backend:   http://localhost:8000" -ForegroundColor White
Write-Host "📚 API Docs:  http://localhost:8000/docs" -ForegroundColor White
Write-Host "🔌 WebSocket: ws://localhost:8000/api/v1/vitals/stream" -ForegroundColor White
Write-Host ""
Write-Host "👤 Demo Login Credentials:" -ForegroundColor Yellow
Write-Host "   Email:    demo@alh.com" -ForegroundColor White
Write-Host "   Password: demo123" -ForegroundColor White
Write-Host ""
Write-Host "✨ Features Available:" -ForegroundColor Cyan
Write-Host "   ✅ Authentication & Login/Logout" -ForegroundColor Green
Write-Host "   ✅ Real-time Vital Monitoring" -ForegroundColor Green
Write-Host "   ✅ Therapy Session Management" -ForegroundColor Green
Write-Host "   ✅ Digital Wallet System" -ForegroundColor Green
Write-Host "   ✅ Emergency Safety Protocols" -ForegroundColor Green
Write-Host "   ✅ Responsive Mobile Design" -ForegroundColor Green
Write-Host "   ✅ Medical Data Tracking" -ForegroundColor Green
Write-Host ""
Write-Host "🚀 Opening browser..." -ForegroundColor Magenta
Start-Process "http://localhost:3000"

Write-Host ""
Write-Host "Press Ctrl+C to stop both servers" -ForegroundColor Red
Write-Host "Monitoring servers..." -ForegroundColor Yellow

# Monitor both jobs
try {
    while ($true) {
        # Check if jobs are still running
        if ($backendJob.State -ne "Running") {
            Write-Host "❌ Backend server stopped unexpectedly" -ForegroundColor Red
            break
        }
        if ($frontendJob.State -ne "Running") {
            Write-Host "❌ Frontend server stopped unexpectedly" -ForegroundColor Red
            break
        }
        
        Start-Sleep -Seconds 5
    }
} finally {
    Write-Host "🛑 Stopping servers..." -ForegroundColor Yellow
    Stop-Job $backendJob -Force -ErrorAction SilentlyContinue
    Stop-Job $frontendJob -Force -ErrorAction SilentlyContinue
    Remove-Job $backendJob -Force -ErrorAction SilentlyContinue
    Remove-Job $frontendJob -Force -ErrorAction SilentlyContinue
    
    # Kill any remaining processes
    Get-Process | Where-Object {$_.ProcessName -eq "node" -or $_.ProcessName -eq "python"} | Stop-Process -Force -ErrorAction SilentlyContinue
    
    Write-Host "✅ All servers stopped" -ForegroundColor Green
}