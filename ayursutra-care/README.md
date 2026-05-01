# AyurSutra – Panchakarma Patient Management & Therapy Scheduling Software

## Overview
Production-grade MedTech platform for Panchakarma therapy management with AI-powered recommendations, IoT vitals monitoring, AR/VR therapy modules, and comprehensive patient care.

## Architecture
- **Android App**: Kotlin + Jetpack Compose with Golden Government theme
- **Backend**: Node.js + TypeScript + PostgreSQL/TimescaleDB
- **AI Services**: Python FastAPI for therapy recommendations
- **IoT Integration**: USB CDC for vitals monitoring (ECG, SpO₂, HR)
- **AR/VR Module**: Unity scenes for phobia treatment
- **Compliance**: CDSCO, HIPAA, GDPR ready

## Quick Start
```bash
# Clone and setup
git clone <repo-url>
cd ayursutra-care

# Start all services
docker-compose up -d

# Build Android APK
cd android-app && ./gradlew assembleDebug
```

## Features
- ✅ Real-time therapy tracking with graphs & milestones
- ✅ AI-powered pre/post therapy recommendations
- ✅ IoT vitals monitoring with millisecond accuracy
- ✅ AR/VR phobia therapy with safety monitoring
- ✅ Sound therapy (binaural beats, meditation)
- ✅ IoT light therapy device control
- ✅ Automated PDF report generation
- ✅ Razorpay payment integration
- ✅ Offline-first multilingual support

## Panchakarma Therapies Supported
### Main 5 Therapies (Shodhana)
- **Vamana**: Therapeutic vomiting (clears Kapha)
- **Virechana**: Purgation (clears Pitta)
- **Basti**: Enema (balances Vata)
- **Nasya**: Nasal therapy (clears head toxins)
- **Raktamokshana**: Bloodletting (clears impure blood)

### Preparatory & Supportive
- **Purvakarma**: Snehana (oiling), Swedana (steam)
- **Paschatkarma**: Samsarjana Krama (diet), Rasayana (rejuvenation)
- **Supportive**: Abhyanga, Shirodhara, Udvartana, Netra Tarpana

## Documentation
- [API Specification](docs/api-spec.yaml)
- [IoT Protocol](docs/iot-protocol.md)
- [Therapy Guide](docs/therapies-guide.md)
- [Compliance Notes](docs/compliance-notes.md)