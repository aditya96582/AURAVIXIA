# ALH Medical Web App

A clinically-safe, privacy-preserving medical web application for light therapy and vital monitoring.

## 🏥 Clinical Safety First
- Hard interlocks for emergency stop
- Fail-closed design principles
- Real-time vital monitoring with auto-stop
- Tamper-evident audit logs

## 🔒 Privacy by Design
- End-to-end encryption for medical reports
- Minimal data collection
- DPDP Act 2023 compliant
- Granular consent management

## 🚀 Tech Stack
- **Frontend**: Next.js 15 + React 19 + TypeScript + Tailwind
- **Backend**: FastAPI + Python 3.12 + PostgreSQL 16
- **Mobile**: React Native for BLE device integration
- **Infrastructure**: Kubernetes + AWS (ap-south-1)

## 📋 Compliance
- ISO 14971 (Risk Management)
- IEC 62304 (Software Lifecycle)
- WCAG 2.2 AA (Accessibility)
- DPDP Act 2023 (India Privacy)
- HIPAA/GDPR Ready

## 🏗️ Project Structure
```
alh-medical-app/
├── frontend/          # Next.js web application
├── backend/           # FastAPI backend services
├── mobile/            # React Native BLE companion
├── infrastructure/    # Terraform + K8s configs
├── docs/             # Clinical documentation
└── tests/            # E2E and integration tests
```

## 🚦 Getting Started
See individual README files in each directory for setup instructions.

## 📊 Monitoring & Observability
- 100% SLO coverage for critical workflows
- Real-time vital telemetry (P95 < 300ms)
- Session start TTFT < 2s
- Page load P95 < 2.5s on 3G