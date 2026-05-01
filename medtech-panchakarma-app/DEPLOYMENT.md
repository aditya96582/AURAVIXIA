# AyurSutra Care - Deployment Guide

## Overview
This guide provides comprehensive instructions for deploying the AyurSutra Care MedTech system across different environments.

## Architecture Summary

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Android App   │    │   Backend API   │    │  AI Services    │
│   (Kotlin)      │◄──►│   (Node.js)     │◄──►│   (Python)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  USB Devices    │    │   PostgreSQL    │    │   ML Models     │
│  (ESP32/STM32)  │    │  + TimescaleDB  │    │  (TensorFlow)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Prerequisites

### System Requirements
- **OS**: Ubuntu 20.04+ / CentOS 8+ / Windows Server 2019+
- **CPU**: 4+ cores, 2.4GHz+
- **RAM**: 16GB+ (32GB recommended for production)
- **Storage**: 500GB+ SSD
- **Network**: 1Gbps+ bandwidth

### Software Dependencies
- Docker 24.0+
- Docker Compose 2.0+
- Kubernetes 1.28+ (for production)
- Node.js 18+
- Python 3.9+
- PostgreSQL 15+
- Redis 7+
- Nginx 1.20+

## Environment Setup

### Development Environment

#### 1. Clone Repository
```bash
git clone https://github.com/ayursutra/medtech-panchakarma-app.git
cd medtech-panchakarma-app
```

#### 2. Environment Configuration
```bash
# Copy environment templates
cp backend/.env.example backend/.env
cp ai/questionnaire/.env.example ai/questionnaire/.env
cp ai/vitals/.env.example ai/vitals/.env

# Configure environment variables
nano backend/.env
```

#### 3. Start Development Services
```bash
# Start all services with Docker Compose
docker-compose -f docker-compose.dev.yml up -d

# Verify services
curl http://localhost:3000/health
curl http://localhost:8000/health
curl http://localhost:8001/health
```

### Staging Environment

#### 1. Infrastructure Setup
```bash
# Create staging namespace
kubectl create namespace staging

# Apply staging configurations
kubectl apply -f infra/k8s/staging/ -n staging
```

#### 2. Database Setup
```bash
# Deploy PostgreSQL with TimescaleDB
helm install postgres-staging bitnami/postgresql \
  --set auth.postgresPassword=staging_password \
  --set primary.persistence.size=100Gi \
  --namespace staging

# Create TimescaleDB extension
kubectl exec -it postgres-staging-0 -n staging -- \
  psql -U postgres -d ayursutra -c "CREATE EXTENSION IF NOT EXISTS timescaledb;"
```

#### 3. Application Deployment
```bash
# Deploy backend services
kubectl apply -f infra/k8s/backend-deployment.yaml -n staging

# Deploy AI services
kubectl apply -f infra/k8s/ai-deployment.yaml -n staging

# Configure ingress
kubectl apply -f infra/k8s/ingress-staging.yaml -n staging
```

### Production Environment

#### 1. Infrastructure Provisioning
```bash
# Using Terraform (optional)
cd infra/terraform
terraform init
terraform plan -var-file="production.tfvars"
terraform apply
```

#### 2. High Availability Setup
```bash
# Deploy with multiple replicas
kubectl apply -f infra/k8s/production/ -n production

# Configure load balancer
kubectl apply -f infra/k8s/load-balancer.yaml -n production

# Setup monitoring
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace
```

#### 3. SSL/TLS Configuration
```bash
# Install cert-manager
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml

# Configure Let's Encrypt
kubectl apply -f infra/k8s/cert-issuer.yaml
```

## Component Deployment

### Backend API Deployment

#### Docker Deployment
```bash
# Build backend image
docker build -t ayursutra-backend:latest -f infra/docker/Dockerfile.backend backend/

# Run backend container
docker run -d \
  --name ayursutra-backend \
  --env-file backend/.env \
  -p 3000:3000 \
  ayursutra-backend:latest
```

#### Kubernetes Deployment
```yaml
# backend-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: backend-deployment
spec:
  replicas: 3
  selector:
    matchLabels:
      app: backend
  template:
    metadata:
      labels:
        app: backend
    spec:
      containers:
      - name: backend
        image: ayursutra-backend:latest
        ports:
        - containerPort: 3000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
```

### AI Services Deployment

#### Questionnaire Service
```bash
# Build and deploy
docker build -t ayursutra-ai-questionnaire:latest -f infra/docker/Dockerfile.ai ai/questionnaire/

docker run -d \
  --name ai-questionnaire \
  -p 8000:8000 \
  ayursutra-ai-questionnaire:latest
```

#### Vitals Anomaly Detection
```bash
# Build and deploy
docker build -t ayursutra-ai-vitals:latest -f infra/docker/Dockerfile.ai ai/vitals/

docker run -d \
  --name ai-vitals \
  -p 8001:8001 \
  ayursutra-ai-vitals:latest
```

### Database Deployment

#### PostgreSQL with TimescaleDB
```bash
# Using Docker
docker run -d \
  --name postgres-timescale \
  -e POSTGRES_DB=ayursutra \
  -e POSTGRES_USER=postgres \
  -e POSTGRES_PASSWORD=secure_password \
  -p 5432:5432 \
  -v postgres_data:/var/lib/postgresql/data \
  timescale/timescaledb:latest-pg15

# Initialize database
docker exec -it postgres-timescale psql -U postgres -d ayursutra -c "
  CREATE EXTENSION IF NOT EXISTS timescaledb;
  CREATE TABLE vitals_data (
    time TIMESTAMPTZ NOT NULL,
    user_id UUID NOT NULL,
    heart_rate INTEGER,
    spo2 INTEGER,
    ecg_value REAL
  );
  SELECT create_hypertable('vitals_data', 'time');
"
```

### Android App Deployment

#### Build Release APK
```bash
cd android

# Generate signing key (first time only)
keytool -genkey -v -keystore app/keystore.jks -keyalg RSA -keysize 2048 -validity 10000 -alias ayursutra

# Build release APK
./gradlew assembleRelease

# Sign APK
jarsigner -verbose -sigalg SHA1withRSA -digestalg SHA1 \
  -keystore app/keystore.jks \
  app/build/outputs/apk/release/app-release-unsigned.apk \
  ayursutra

# Align APK
zipalign -v 4 \
  app/build/outputs/apk/release/app-release-unsigned.apk \
  app/build/outputs/apk/release/app-release.apk
```

#### Distribution Options
1. **Google Play Store**: Follow Play Console guidelines
2. **Enterprise Distribution**: Use MDM solutions
3. **Direct Download**: Host on secure server with authentication

### Firmware Deployment

#### ESP32-S3 Vitals Monitor
```bash
cd firmware/vitals-monitor

# Configure target
idf.py set-target esp32s3

# Build firmware
idf.py build

# Flash to device
idf.py -p /dev/ttyUSB0 flash monitor
```

#### Light Therapy Device
```bash
cd firmware/light-therapy-device

# Build and flash
idf.py build
idf.py -p /dev/ttyUSB1 flash
```

## Configuration Management

### Environment Variables

#### Backend Configuration
```bash
# backend/.env
NODE_ENV=production
PORT=3000
DATABASE_URL=postgresql://user:pass@localhost:5432/ayursutra
REDIS_URL=redis://localhost:6379
JWT_SECRET=your-super-secure-jwt-secret
RAZORPAY_KEY_ID=rzp_live_xxxxxxxxxx
RAZORPAY_KEY_SECRET=your-razorpay-secret
```

#### AI Services Configuration
```bash
# ai/questionnaire/.env
ENVIRONMENT=production
LOG_LEVEL=INFO
MODEL_PATH=/app/models/
DATABASE_URL=postgresql://user:pass@localhost:5432/ayursutra
```

### Kubernetes Secrets
```bash
# Create database secret
kubectl create secret generic db-secret \
  --from-literal=url="postgresql://user:pass@postgres:5432/ayursutra" \
  -n production

# Create API keys secret
kubectl create secret generic api-keys \
  --from-literal=jwt-secret="your-jwt-secret" \
  --from-literal=razorpay-key="your-razorpay-key" \
  -n production
```

## Monitoring and Logging

### Application Monitoring
```bash
# Deploy Prometheus and Grafana
helm install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace

# Configure custom dashboards
kubectl apply -f infra/monitoring/grafana-dashboards.yaml
```

### Log Aggregation
```bash
# Deploy ELK stack
helm install elasticsearch elastic/elasticsearch -n logging --create-namespace
helm install kibana elastic/kibana -n logging
helm install filebeat elastic/filebeat -n logging
```

### Health Checks
```bash
# Backend health check
curl https://api.ayursutracare.com/health

# AI services health check
curl https://ai.ayursutracare.com/questionnaire/health
curl https://ai.ayursutracare.com/vitals/health

# Database health check
kubectl exec -it postgres-0 -- pg_isready
```

## Security Configuration

### SSL/TLS Setup
```bash
# Generate certificates with Let's Encrypt
certbot certonly --nginx -d api.ayursutracare.com
certbot certonly --nginx -d ai.ayursutracare.com
```

### Firewall Configuration
```bash
# Allow only necessary ports
ufw allow 22/tcp    # SSH
ufw allow 80/tcp    # HTTP
ufw allow 443/tcp   # HTTPS
ufw enable
```

### Database Security
```sql
-- Create application user with limited privileges
CREATE USER ayursutra_app WITH PASSWORD 'secure_password';
GRANT CONNECT ON DATABASE ayursutra TO ayursutra_app;
GRANT USAGE ON SCHEMA public TO ayursutra_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO ayursutra_app;
```

## Backup and Recovery

### Database Backup
```bash
# Automated backup script
#!/bin/bash
BACKUP_DIR="/backups/postgres"
DATE=$(date +%Y%m%d_%H%M%S)

pg_dump -h localhost -U postgres ayursutra | gzip > "$BACKUP_DIR/ayursutra_$DATE.sql.gz"

# Keep only last 30 days of backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +30 -delete
```

### Application Data Backup
```bash
# Backup uploaded files and configurations
tar -czf /backups/app_data_$(date +%Y%m%d).tar.gz \
  /app/uploads \
  /app/config \
  /app/logs
```

### Disaster Recovery
```bash
# Database restore
gunzip -c /backups/postgres/ayursutra_20240101_120000.sql.gz | \
  psql -h localhost -U postgres ayursutra

# Application restore
tar -xzf /backups/app_data_20240101.tar.gz -C /
```

## Performance Optimization

### Database Optimization
```sql
-- Create indexes for frequently queried columns
CREATE INDEX idx_vitals_user_time ON vitals_data (user_id, time DESC);
CREATE INDEX idx_bookings_user_status ON bookings (user_id, status);

-- Configure TimescaleDB compression
ALTER TABLE vitals_data SET (
  timescaledb.compress,
  timescaledb.compress_segmentby = 'user_id'
);

-- Enable compression policy
SELECT add_compression_policy('vitals_data', INTERVAL '7 days');
```

### Application Caching
```bash
# Redis configuration for caching
redis-cli CONFIG SET maxmemory 2gb
redis-cli CONFIG SET maxmemory-policy allkeys-lru
```

### CDN Configuration
```nginx
# Nginx configuration for static assets
location /static/ {
    expires 1y;
    add_header Cache-Control "public, immutable";
    gzip on;
    gzip_types text/css application/javascript image/svg+xml;
}
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Issues
```bash
# Check database connectivity
pg_isready -h localhost -p 5432

# Check connection pool
kubectl logs deployment/backend-deployment | grep "database"
```

#### 2. High Memory Usage
```bash
# Check memory usage
kubectl top pods -n production

# Scale up if needed
kubectl scale deployment backend-deployment --replicas=5
```

#### 3. SSL Certificate Issues
```bash
# Check certificate expiry
openssl x509 -in /etc/ssl/certs/ayursutracare.com.crt -text -noout | grep "Not After"

# Renew certificates
certbot renew --dry-run
```

### Log Analysis
```bash
# View application logs
kubectl logs -f deployment/backend-deployment -n production

# Search for errors
kubectl logs deployment/backend-deployment -n production | grep ERROR

# Monitor real-time logs
stern backend -n production
```

## Maintenance

### Regular Maintenance Tasks
1. **Weekly**: Update security patches
2. **Monthly**: Review and rotate secrets
3. **Quarterly**: Performance optimization review
4. **Annually**: Security audit and penetration testing

### Update Procedures
```bash
# Rolling update for backend
kubectl set image deployment/backend-deployment \
  backend=ayursutra-backend:v1.2.0 -n production

# Monitor rollout
kubectl rollout status deployment/backend-deployment -n production

# Rollback if needed
kubectl rollout undo deployment/backend-deployment -n production
```

## Support and Documentation

### Monitoring Dashboards
- **Application**: https://grafana.ayursutracare.com
- **Infrastructure**: https://prometheus.ayursutracare.com
- **Logs**: https://kibana.ayursutracare.com

### Documentation Links
- API Documentation: https://docs.ayursutracare.com/api
- User Manual: https://docs.ayursutracare.com/user
- Admin Guide: https://docs.ayursutracare.com/admin

### Emergency Contacts
- **DevOps Team**: devops@ayursutracare.com
- **Security Team**: security@ayursutracare.com
- **On-call Engineer**: +91-XXXX-XXXXXX