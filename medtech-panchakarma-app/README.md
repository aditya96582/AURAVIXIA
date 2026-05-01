# AyurSutra Care - MedTech Panchakarma System

An Android-native Kotlin app that schedules Panchakarma therapies, controls light-therapy IoT devices, streams millisecond-accurate vitals from wired sensors, offers in-app sound + AR/VR therapies, and uses AI to recommend personalized plans.

## Architecture Overview

- **Mobile**: Kotlin + Jetpack Compose (Android 12+, min SDK 24)
- **Device Firmware**: C/C++ (ESP32-S3/STM32) with USB CDC-ACM
- **Backend**: Node.js + TypeScript (NestJS), PostgreSQL + TimescaleDB
- **AI**: Python FastAPI microservices
- **AR/VR**: Unity with AR Foundation
- **Payments**: Razorpay integration

## Quick Start

### Prerequisites
- Android Studio Arctic Fox+
- Node.js 18+
- Python 3.9+
- Docker & Docker Compose
- Unity 2022.3 LTS
- ESP-IDF or STM32CubeIDE

### Build & Run

```bash
# Clone and setup
git clone <repo-url>
cd medtech-panchakarma-app

# Backend services
cd backend
docker-compose up -d
npm install && npm run dev

# AI services
cd ../ai/questionnaire
pip install -r requirements.txt
uvicorn app:app --reload

# Android app
cd ../../android
./gradlew assembleDebug

# Firmware (ESP32)
cd ../firmware/vitals-monitor
idf.py build flash monitor
```

## Demo Script (8 minutes)

1. **Auth & Profile** (1 min): Login, consent flow
2. **Questionnaire & AI** (1.5 min): Fill questionnaire, get AI recommendations
3. **Device Connection** (2 min): Connect USB vitals monitor, view live data
4. **Light Therapy** (1.5 min): Control light device via USB commands
5. **Booking & Payment** (1.5 min): Book therapy, Razorpay checkout
6. **AR/VR Integration** (0.5 min): Launch Unity scene with telemetry

## Project Structure

```
medtech-panchakarma-app/
├── android/           # Kotlin + Jetpack Compose app
├── firmware/          # C/C++ device firmware
├── backend/           # Node.js + TypeScript API
├── ai/               # Python FastAPI microservices
├── unity/            # AR/VR Unity project
├── audio-assets/     # Therapy audio files
├── docs/             # API specs, protocols, compliance
├── infra/            # CI/CD, Docker, K8s
└── tools/            # Simulators, test harness
```

## Key Features

✅ USB OTG device control (vitals + light therapy)  
✅ Real-time telemetry streaming (sub-500ms)  
✅ AI-powered therapy recommendations  
✅ Razorpay payment integration  
✅ AR/VR phobia exposure therapy  
✅ Offline-first architecture  
✅ CDSCO/SaMD compliance ready  

## Security & Compliance

- TLS everywhere, OAuth2 + JWT
- AES-256 encryption at rest
- Audit logging for all actions
- GDPR/HIPAA consent flows
- Regulatory documentation included

## Testing

```bash
# Run all tests
./scripts/run-tests.sh

# Android instrumented tests
cd android && ./gradlew connectedAndroidTest

# Backend integration tests
cd backend && npm test

# Hardware-in-the-loop simulation
cd tools/device-simulator && python simulate.py
```

## Deployment

```bash
# Build production images
docker-compose -f docker-compose.prod.yml build

# Deploy to K8s
kubectl apply -f infra/k8s/

# Release Android APK
cd android && ./gradlew assembleRelease
```

## License

Proprietary - AyurSutra Care MedTech System