# ALH Medical Web App - Deployment Guide

## 🏥 Clinical-Grade Deployment Checklist

This deployment guide ensures the ALH Medical Web App meets all clinical safety, privacy, and compliance requirements.

## Pre-Deployment Requirements

### 1. Regulatory Compliance
- [ ] Complete ISO 14971 risk management documentation
- [ ] Finalize IEC 62304 software lifecycle documentation
- [ ] Conduct ISO 62366 usability engineering validation
- [ ] Obtain clinical supervisor approval for auto-stop thresholds
- [ ] Complete DPDP Act 2023 compliance assessment
- [ ] Prepare HIPAA/GDPR documentation for international expansion

### 2. Security Assessment
- [ ] Complete penetration testing (OWASP Top 10)
- [ ] Vulnerability assessment of all dependencies
- [ ] Security code review by certified team
- [ ] Infrastructure security hardening
- [ ] SSL/TLS certificate installation and validation
- [ ] WAF configuration and testing

### 3. Clinical Safety Validation
- [ ] Auto-stop threshold validation with clinical data
- [ ] Emergency stop response time testing (< 1 second)
- [ ] Vital monitoring accuracy validation
- [ ] Device connectivity failure testing
- [ ] Clinical workflow validation with medical staff

## Production Environment Setup

### Infrastructure Requirements

#### AWS India (ap-south-1) - Primary Region
```yaml
Compute:
  - EKS Cluster (3 AZs for HA)
  - EC2 instances: t3.large minimum
  - Auto Scaling Groups

Storage:
  - RDS PostgreSQL 16 (Multi-AZ)
  - ElastiCache Redis (Cluster mode)
  - S3 buckets (encrypted, versioned)

Networking:
  - VPC with private/public subnets
  - Application Load Balancer
  - CloudFront CDN
  - Route 53 DNS

Security:
  - AWS WAF
  - AWS Shield Advanced
  - KMS for encryption keys
  - Secrets Manager
  - CloudTrail (all regions)
```

### Environment Variables (Production)

```bash
# Security (Generate new keys!)
SECRET_KEY=<256-bit-random-key>
ENCRYPTION_KEY=<256-bit-random-key>
ALGORITHM=HS256

# Database
DATABASE_URL=postgresql+asyncpg://user:pass@rds-endpoint:5432/alh_medical
DATABASE_POOL_SIZE=20
DATABASE_MAX_OVERFLOW=40

# Redis
REDIS_URL=redis://elasticache-endpoint:6379

# Production Settings
ENVIRONMENT=production
DEBUG=false
ALLOWED_HOSTS=alh-medical.com,api.alh-medical.com
ALLOWED_ORIGINS=https://alh-medical.com

# Monitoring
SENTRY_DSN=https://your-sentry-dsn
```

### Kubernetes Deployment

#### 1. Namespace and RBAC
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: alh-medical
  labels:
    name: alh-medical
    compliance: medical-grade
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: alh-medical-sa
  namespace: alh-medical
```

#### 2. Backend Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: alh-backend
  namespace: alh-medical
spec:
  replicas: 3
  selector:
    matchLabels:
      app: alh-backend
  template:
    metadata:
      labels:
        app: alh-backend
    spec:
      serviceAccountName: alh-medical-sa
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      containers:
      - name: backend
        image: alh-medical/backend:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: alh-secrets
              key: database-url
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

#### 3. Frontend Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: alh-frontend
  namespace: alh-medical
spec:
  replicas: 2
  selector:
    matchLabels:
      app: alh-frontend
  template:
    metadata:
      labels:
        app: alh-frontend
    spec:
      containers:
      - name: frontend
        image: alh-medical/frontend:latest
        ports:
        - containerPort: 3000
        env:
        - name: NEXT_PUBLIC_API_URL
          value: "https://api.alh-medical.com"
        resources:
          requests:
            memory: "256Mi"
            cpu: "100m"
          limits:
            memory: "512Mi"
            cpu: "200m"
```

### Database Migration

```bash
# Run database migrations
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python -m alembic upgrade head

# Verify tables created
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python -c "from app.core.database import check_db_connection; print(check_db_connection())"
```

### SSL/TLS Configuration

#### 1. Certificate Manager
```yaml
apiVersion: cert-manager.io/v1
kind: Certificate
metadata:
  name: alh-medical-tls
  namespace: alh-medical
spec:
  secretName: alh-medical-tls
  issuer:
    name: letsencrypt-prod
    kind: ClusterIssuer
  dnsNames:
  - alh-medical.com
  - api.alh-medical.com
  - www.alh-medical.com
```

#### 2. Ingress Configuration
```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: alh-medical-ingress
  namespace: alh-medical
  annotations:
    kubernetes.io/ingress.class: "nginx"
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
    nginx.ingress.kubernetes.io/force-ssl-redirect: "true"
spec:
  tls:
  - hosts:
    - alh-medical.com
    - api.alh-medical.com
    secretName: alh-medical-tls
  rules:
  - host: alh-medical.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: alh-frontend
            port:
              number: 3000
  - host: api.alh-medical.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: alh-backend
            port:
              number: 8000
```

## Monitoring and Observability

### 1. Prometheus Configuration
```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: prometheus-config
  namespace: alh-medical
data:
  prometheus.yml: |
    global:
      scrape_interval: 15s
      evaluation_interval: 15s
    
    rule_files:
      - "medical_alerts.yml"
    
    scrape_configs:
    - job_name: 'alh-backend'
      kubernetes_sd_configs:
      - role: pod
        namespaces:
          names:
          - alh-medical
      relabel_configs:
      - source_labels: [__meta_kubernetes_pod_label_app]
        action: keep
        regex: alh-backend
```

### 2. Critical Alerts
```yaml
# medical_alerts.yml
groups:
- name: medical_critical
  rules:
  - alert: VitalMonitoringDown
    expr: up{job="alh-backend"} == 0
    for: 10s
    labels:
      severity: critical
      category: medical_safety
    annotations:
      summary: "CRITICAL: Vital monitoring system is down"
      description: "The vital monitoring system has been down for {{ $value }} seconds"
  
  - alert: EmergencyStopFailure
    expr: increase(emergency_stop_failures_total[1m]) > 0
    for: 0s
    labels:
      severity: critical
      category: medical_safety
    annotations:
      summary: "CRITICAL: Emergency stop system failure detected"
  
  - alert: DatabaseConnectionLoss
    expr: database_connections_active == 0
    for: 30s
    labels:
      severity: critical
    annotations:
      summary: "CRITICAL: Database connection lost"
```

### 3. Grafana Dashboards

Create dashboards for:
- Real-time vital monitoring
- Session safety metrics
- System performance
- Audit trail visualization
- Compliance reporting

## Security Hardening

### 1. Network Policies
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: alh-medical-netpol
  namespace: alh-medical
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: ingress-nginx
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          name: kube-system
  - to: []
    ports:
    - protocol: TCP
      port: 5432  # PostgreSQL
    - protocol: TCP
      port: 6379  # Redis
```

### 2. Pod Security Standards
```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: alh-medical
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

## Backup and Disaster Recovery

### 1. Database Backups
```bash
# Automated daily backups
kubectl create cronjob alh-db-backup \
  --image=postgres:16 \
  --schedule="0 2 * * *" \
  --restart=OnFailure \
  -- /bin/sh -c "pg_dump $DATABASE_URL | gzip > /backup/alh-$(date +%Y%m%d).sql.gz"
```

### 2. Application Data Backup
```bash
# Backup user data, sessions, and audit logs
kubectl create cronjob alh-data-backup \
  --image=alh-medical/backup:latest \
  --schedule="0 3 * * *" \
  --restart=OnFailure
```

## Compliance Monitoring

### 1. Audit Log Monitoring
- Real-time audit log analysis
- Automated compliance reporting
- Anomaly detection for unauthorized access
- Data retention policy enforcement

### 2. Performance SLOs
```yaml
# Service Level Objectives
objectives:
  - name: "vital_monitoring_latency"
    target: "95% < 300ms"
    window: "1h"
  
  - name: "session_start_time"
    target: "95% < 2s"
    window: "1h"
  
  - name: "emergency_stop_response"
    target: "100% < 1s"
    window: "24h"
  
  - name: "system_availability"
    target: "99.9%"
    window: "30d"
```

## Post-Deployment Validation

### 1. Clinical Safety Tests
```bash
# Run automated safety tests
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python -m pytest tests/safety/ -v

# Validate emergency stop response times
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python scripts/validate_emergency_stop.py
```

### 2. Security Validation
```bash
# Run security tests
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python -m pytest tests/security/ -v

# Validate encryption
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python scripts/validate_encryption.py
```

### 3. Performance Testing
```bash
# Load testing with medical scenarios
k6 run --vus 100 --duration 10m tests/load/medical_scenarios.js

# Stress test vital monitoring
k6 run --vus 50 --duration 5m tests/load/vital_monitoring.js
```

## Maintenance and Updates

### 1. Rolling Updates
```bash
# Update backend with zero downtime
kubectl set image deployment/alh-backend backend=alh-medical/backend:v1.1.0 -n alh-medical
kubectl rollout status deployment/alh-backend -n alh-medical

# Update frontend
kubectl set image deployment/alh-frontend frontend=alh-medical/frontend:v1.1.0 -n alh-medical
kubectl rollout status deployment/alh-frontend -n alh-medical
```

### 2. Database Migrations
```bash
# Run migrations with backup
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python scripts/backup_before_migration.py

kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python -m alembic upgrade head
```

## Emergency Procedures

### 1. Emergency Stop All Sessions
```bash
# Trigger global emergency stop
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python scripts/emergency_stop_all.py --reason "System maintenance"
```

### 2. Rollback Procedure
```bash
# Rollback to previous version
kubectl rollout undo deployment/alh-backend -n alh-medical
kubectl rollout undo deployment/alh-frontend -n alh-medical

# Rollback database if needed
kubectl exec -it deployment/alh-backend -n alh-medical -- \
  python -m alembic downgrade -1
```

## Compliance Documentation

Maintain these documents for regulatory compliance:
- Deployment validation report
- Security assessment results
- Performance test results
- Clinical safety validation
- Change control documentation
- Incident response procedures

## Support and Monitoring

### 24/7 Monitoring Setup
- PagerDuty integration for critical alerts
- Slack notifications for warnings
- Email reports for daily summaries
- SMS alerts for emergency stops

### Log Aggregation
- Centralized logging with ELK stack
- Structured logging for audit trails
- Real-time log analysis
- Automated anomaly detection

This deployment guide ensures the ALH Medical Web App meets the highest standards for clinical safety, security, and compliance.