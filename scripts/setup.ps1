# ALH Medical Web App Setup Script (PowerShell)
# This script sets up the development environment on Windows

Write-Host "🏥 Setting up ALH Medical Web App..." -ForegroundColor Green

# Check if Docker is installed
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Docker is not installed. Please install Docker Desktop first." -ForegroundColor Red
    exit 1
}

if (-not (Get-Command docker-compose -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Docker Compose is not installed. Please install Docker Compose first." -ForegroundColor Red
    exit 1
}

# Create environment files
Write-Host "📝 Creating environment files..." -ForegroundColor Yellow

if (-not (Test-Path "backend\.env")) {
    Copy-Item "backend\.env.example" "backend\.env"
    Write-Host "✅ Created backend\.env from example" -ForegroundColor Green
    Write-Host "⚠️  Please update the SECRET_KEY and ENCRYPTION_KEY in backend\.env" -ForegroundColor Yellow
}

if (-not (Test-Path "frontend\.env.local")) {
    @"
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_ENVIRONMENT=development
"@ | Out-File -FilePath "frontend\.env.local" -Encoding UTF8
    Write-Host "✅ Created frontend\.env.local" -ForegroundColor Green
}

# Create monitoring configuration
Write-Host "📊 Setting up monitoring..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path "monitoring" | Out-Null

@"
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'alh-backend'
    static_configs:
      - targets: ['backend:8000']
    metrics_path: '/metrics'
    scrape_interval: 5s

  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:5432']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']
"@ | Out-File -FilePath "monitoring\prometheus.yml" -Encoding UTF8

# Create database initialization script
New-Item -ItemType Directory -Force -Path "scripts" | Out-Null
@"
-- ALH Medical Database Initialization

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create audit schema for sensitive operations
CREATE SCHEMA IF NOT EXISTS audit;

-- Set timezone
SET timezone = 'Asia/Kolkata';

-- Create indexes for performance
-- These will be created by SQLAlchemy, but we can add custom ones here

COMMENT ON DATABASE alh_medical IS 'ALH Medical Web App - Clinical Grade Database';
"@ | Out-File -FilePath "scripts\init-db.sql" -Encoding UTF8

Write-Host "🐳 Starting Docker services..." -ForegroundColor Blue
docker-compose up -d

Write-Host "⏳ Waiting for services to be ready..." -ForegroundColor Yellow
Start-Sleep -Seconds 30

# Check service health
Write-Host "🔍 Checking service health..." -ForegroundColor Yellow

try {
    $null = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing -TimeoutSec 5
    Write-Host "✅ Backend is ready" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend is not ready" -ForegroundColor Red
}

try {
    $null = Invoke-WebRequest -Uri "http://localhost:3000" -UseBasicParsing -TimeoutSec 5
    Write-Host "✅ Frontend is ready" -ForegroundColor Green
} catch {
    Write-Host "❌ Frontend is not ready" -ForegroundColor Red
}

Write-Host ""
Write-Host "🎉 ALH Medical Web App setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "📋 Service URLs:" -ForegroundColor Cyan
Write-Host "   Frontend:       http://localhost:3000"
Write-Host "   Backend API:    http://localhost:8000"
Write-Host "   API Docs:       http://localhost:8000/docs"
Write-Host "   MQTT Dashboard: http://localhost:18083 (admin/public)"
Write-Host "   Prometheus:     http://localhost:9090"
Write-Host "   Grafana:        http://localhost:3001 (admin/admin123)"
Write-Host ""
Write-Host "🔧 Next steps:" -ForegroundColor Yellow
Write-Host "   1. Update SECRET_KEY and ENCRYPTION_KEY in backend\.env"
Write-Host "   2. Review and customize auto-stop thresholds in backend\.env"
Write-Host "   3. Set up SSL certificates for production deployment"
Write-Host "   4. Configure monitoring alerts"
Write-Host ""
Write-Host "📚 Documentation:" -ForegroundColor Cyan
Write-Host "   - API Documentation: http://localhost:8000/docs"
Write-Host "   - Project README: .\README.md"
Write-Host ""
Write-Host "🚨 Security Reminders:" -ForegroundColor Red
Write-Host "   - This is a MEDICAL APPLICATION - follow all compliance requirements"
Write-Host "   - Never commit real secrets to version control"
Write-Host "   - Enable 2FA for all admin accounts"
Write-Host "   - Regularly update dependencies for security patches"