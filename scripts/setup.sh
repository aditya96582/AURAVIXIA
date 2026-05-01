#!/bin/bash

# ALH Medical Web App Setup Script
# This script sets up the development environment

set -e

echo "🏥 Setting up ALH Medical Web App..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Create environment files
echo "📝 Creating environment files..."

if [ ! -f backend/.env ]; then
    cp backend/.env.example backend/.env
    echo "✅ Created backend/.env from example"
    echo "⚠️  Please update the SECRET_KEY and ENCRYPTION_KEY in backend/.env"
fi

if [ ! -f frontend/.env.local ]; then
    cat > frontend/.env.local << EOF
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_WS_URL=ws://localhost:8000
NEXT_PUBLIC_ENVIRONMENT=development
EOF
    echo "✅ Created frontend/.env.local"
fi

# Create monitoring configuration
echo "📊 Setting up monitoring..."
mkdir -p monitoring

cat > monitoring/prometheus.yml << EOF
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
EOF

# Create database initialization script
mkdir -p scripts
cat > scripts/init-db.sql << EOF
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
EOF

echo "🐳 Starting Docker services..."
docker-compose up -d

echo "⏳ Waiting for services to be ready..."
sleep 30

# Check service health
echo "🔍 Checking service health..."

# Check PostgreSQL
if docker-compose exec -T postgres pg_isready -U alh_user -d alh_medical; then
    echo "✅ PostgreSQL is ready"
else
    echo "❌ PostgreSQL is not ready"
fi

# Check Redis
if docker-compose exec -T redis redis-cli ping | grep -q PONG; then
    echo "✅ Redis is ready"
else
    echo "❌ Redis is not ready"
fi

# Check Backend
if curl -f http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend is ready"
else
    echo "❌ Backend is not ready"
fi

# Check Frontend
if curl -f http://localhost:3000 > /dev/null 2>&1; then
    echo "✅ Frontend is ready"
else
    echo "❌ Frontend is not ready"
fi

echo ""
echo "🎉 ALH Medical Web App setup complete!"
echo ""
echo "📋 Service URLs:"
echo "   Frontend:    http://localhost:3000"
echo "   Backend API: http://localhost:8000"
echo "   API Docs:    http://localhost:8000/docs"
echo "   MQTT Dashboard: http://localhost:18083 (admin/public)"
echo "   Prometheus:  http://localhost:9090"
echo "   Grafana:     http://localhost:3001 (admin/admin123)"
echo ""
echo "🔧 Next steps:"
echo "   1. Update SECRET_KEY and ENCRYPTION_KEY in backend/.env"
echo "   2. Review and customize auto-stop thresholds in backend/.env"
echo "   3. Set up SSL certificates for production deployment"
echo "   4. Configure monitoring alerts"
echo ""
echo "📚 Documentation:"
echo "   - API Documentation: http://localhost:8000/docs"
echo "   - Project README: ./README.md"
echo ""
echo "🚨 Security Reminders:"
echo "   - This is a MEDICAL APPLICATION - follow all compliance requirements"
echo "   - Never commit real secrets to version control"
echo "   - Enable 2FA for all admin accounts"
echo "   - Regularly update dependencies for security patches"
echo ""