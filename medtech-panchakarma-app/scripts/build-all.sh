#!/bin/bash

# AyurSutra Care - Complete Build Script
# Builds all components of the MedTech system

set -e

echo "🚀 Starting AyurSutra Care complete build process..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Node.js
    if ! command -v node &> /dev/null; then
        print_error "Node.js is not installed"
        exit 1
    fi
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed"
        exit 1
    fi
    
    # Check Docker
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed"
        exit 1
    fi
    
    # Check Java (for Android)
    if ! command -v java &> /dev/null; then
        print_error "Java is not installed"
        exit 1
    fi
    
    print_success "All prerequisites are installed"
}

# Build Android app
build_android() {
    print_status "Building Android application..."
    
    cd android
    
    # Clean previous builds
    ./gradlew clean
    
    # Run tests
    print_status "Running Android tests..."
    ./gradlew test
    
    # Run lint
    print_status "Running Android lint..."
    ./gradlew lint
    
    # Build debug APK
    print_status "Building debug APK..."
    ./gradlew assembleDebug
    
    # Build release APK (if keystore is available)
    if [ -f "app/keystore.jks" ]; then
        print_status "Building release APK..."
        ./gradlew assembleRelease
    else
        print_warning "Keystore not found, skipping release build"
    fi
    
    cd ..
    print_success "Android build completed"
}

# Build backend services
build_backend() {
    print_status "Building backend services..."
    
    cd backend
    
    # Install dependencies
    print_status "Installing backend dependencies..."
    npm ci
    
    # Run linting
    print_status "Running backend linting..."
    npm run lint
    
    # Run tests
    print_status "Running backend tests..."
    npm test
    
    # Build TypeScript
    print_status "Building backend TypeScript..."
    npm run build
    
    cd ..
    print_success "Backend build completed"
}

# Build AI services
build_ai_services() {
    print_status "Building AI services..."
    
    # Build questionnaire service
    print_status "Building AI questionnaire service..."
    cd ai/questionnaire
    
    # Create virtual environment if it doesn't exist
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Install dependencies
    pip install -r requirements.txt
    
    # Run tests
    python -m pytest tests/ -v
    
    # Run linting
    flake8 . --max-line-length=100
    
    deactivate
    cd ../..
    
    # Build vitals service
    print_status "Building AI vitals service..."
    cd ai/vitals
    
    # Create virtual environment if it doesn't exist
    if [ ! -d "venv" ]; then
        python3 -m venv venv
    fi
    
    # Activate virtual environment
    source venv/bin/activate
    
    # Install dependencies
    pip install -r requirements.txt
    
    # Run tests
    python -m pytest tests/ -v
    
    # Run linting
    flake8 . --max-line-length=100
    
    deactivate
    cd ../..
    
    print_success "AI services build completed"
}

# Build firmware
build_firmware() {
    print_status "Building firmware..."
    
    # Check if ESP-IDF is available
    if [ -z "$IDF_PATH" ]; then
        print_warning "ESP-IDF not found, skipping firmware build"
        return
    fi
    
    # Build vitals monitor firmware
    print_status "Building vitals monitor firmware..."
    cd firmware/vitals-monitor
    
    # Clean previous build
    idf.py clean
    
    # Build firmware
    idf.py build
    
    cd ../..
    
    # Build light therapy firmware
    print_status "Building light therapy firmware..."
    cd firmware/light-therapy-device
    
    # Clean previous build
    idf.py clean
    
    # Build firmware
    idf.py build
    
    cd ../..
    
    print_success "Firmware build completed"
}

# Build Docker images
build_docker_images() {
    print_status "Building Docker images..."
    
    # Build backend image
    print_status "Building backend Docker image..."
    docker build -t ayursutra-backend:latest -f infra/docker/Dockerfile.backend backend/
    
    # Build AI questionnaire image
    print_status "Building AI questionnaire Docker image..."
    docker build -t ayursutra-ai-questionnaire:latest -f infra/docker/Dockerfile.ai ai/questionnaire/
    
    # Build AI vitals image
    print_status "Building AI vitals Docker image..."
    docker build -t ayursutra-ai-vitals:latest -f infra/docker/Dockerfile.ai ai/vitals/
    
    print_success "Docker images build completed"
}

# Generate documentation
generate_docs() {
    print_status "Generating documentation..."
    
    # Generate API documentation
    if command -v swagger-codegen &> /dev/null; then
        print_status "Generating API client documentation..."
        swagger-codegen generate -i docs/api/openapi.yaml -l html2 -o docs/api/generated/
    else
        print_warning "swagger-codegen not found, skipping API docs generation"
    fi
    
    # Generate firmware documentation
    if command -v doxygen &> /dev/null; then
        print_status "Generating firmware documentation..."
        cd firmware/vitals-monitor
        doxygen Doxyfile 2>/dev/null || true
        cd ../..
    else
        print_warning "Doxygen not found, skipping firmware docs generation"
    fi
    
    print_success "Documentation generation completed"
}

# Run security checks
run_security_checks() {
    print_status "Running security checks..."
    
    # Check for secrets in code
    if command -v truffleHog &> /dev/null; then
        print_status "Scanning for secrets..."
        truffleHog --regex --entropy=False . || true
    fi
    
    # Run npm audit for backend
    print_status "Running npm security audit..."
    cd backend
    npm audit --audit-level moderate || true
    cd ..
    
    # Run pip safety check for AI services
    if command -v safety &> /dev/null; then
        print_status "Running Python security audit..."
        cd ai/questionnaire
        source venv/bin/activate 2>/dev/null || true
        safety check || true
        deactivate 2>/dev/null || true
        cd ../..
    fi
    
    print_success "Security checks completed"
}

# Create build artifacts
create_artifacts() {
    print_status "Creating build artifacts..."
    
    # Create artifacts directory
    mkdir -p build-artifacts
    
    # Copy Android APKs
    if [ -f "android/app/build/outputs/apk/debug/app-debug.apk" ]; then
        cp android/app/build/outputs/apk/debug/app-debug.apk build-artifacts/
        print_success "Copied debug APK to artifacts"
    fi
    
    if [ -f "android/app/build/outputs/apk/release/app-release.apk" ]; then
        cp android/app/build/outputs/apk/release/app-release.apk build-artifacts/
        print_success "Copied release APK to artifacts"
    fi
    
    # Copy firmware binaries
    if [ -f "firmware/vitals-monitor/build/vitals-monitor.bin" ]; then
        cp firmware/vitals-monitor/build/vitals-monitor.bin build-artifacts/
        print_success "Copied vitals monitor firmware to artifacts"
    fi
    
    if [ -f "firmware/light-therapy-device/build/light-therapy.bin" ]; then
        cp firmware/light-therapy-device/build/light-therapy.bin build-artifacts/
        print_success "Copied light therapy firmware to artifacts"
    fi
    
    # Create version info
    cat > build-artifacts/build-info.txt << EOF
AyurSutra Care Build Information
================================
Build Date: $(date)
Git Commit: $(git rev-parse HEAD 2>/dev/null || echo "N/A")
Git Branch: $(git branch --show-current 2>/dev/null || echo "N/A")
Build Host: $(hostname)
Build User: $(whoami)

Components Built:
- Android App: $([ -f "build-artifacts/app-debug.apk" ] && echo "✓" || echo "✗")
- Backend Services: ✓
- AI Services: ✓
- Firmware: $([ -f "build-artifacts/vitals-monitor.bin" ] && echo "✓" || echo "✗")
- Docker Images: ✓
EOF
    
    print_success "Build artifacts created in build-artifacts/"
}

# Main build process
main() {
    echo "🏥 AyurSutra Care - Complete Build Script"
    echo "========================================"
    
    # Parse command line arguments
    SKIP_ANDROID=false
    SKIP_BACKEND=false
    SKIP_AI=false
    SKIP_FIRMWARE=false
    SKIP_DOCKER=false
    SKIP_DOCS=false
    SKIP_SECURITY=false
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            --skip-android)
                SKIP_ANDROID=true
                shift
                ;;
            --skip-backend)
                SKIP_BACKEND=true
                shift
                ;;
            --skip-ai)
                SKIP_AI=true
                shift
                ;;
            --skip-firmware)
                SKIP_FIRMWARE=true
                shift
                ;;
            --skip-docker)
                SKIP_DOCKER=true
                shift
                ;;
            --skip-docs)
                SKIP_DOCS=true
                shift
                ;;
            --skip-security)
                SKIP_SECURITY=true
                shift
                ;;
            --help)
                echo "Usage: $0 [options]"
                echo "Options:"
                echo "  --skip-android    Skip Android app build"
                echo "  --skip-backend    Skip backend services build"
                echo "  --skip-ai         Skip AI services build"
                echo "  --skip-firmware   Skip firmware build"
                echo "  --skip-docker     Skip Docker images build"
                echo "  --skip-docs       Skip documentation generation"
                echo "  --skip-security   Skip security checks"
                echo "  --help            Show this help message"
                exit 0
                ;;
            *)
                print_error "Unknown option: $1"
                exit 1
                ;;
        esac
    done
    
    # Start build process
    START_TIME=$(date +%s)
    
    check_prerequisites
    
    if [ "$SKIP_BACKEND" = false ]; then
        build_backend
    fi
    
    if [ "$SKIP_AI" = false ]; then
        build_ai_services
    fi
    
    if [ "$SKIP_ANDROID" = false ]; then
        build_android
    fi
    
    if [ "$SKIP_FIRMWARE" = false ]; then
        build_firmware
    fi
    
    if [ "$SKIP_DOCKER" = false ]; then
        build_docker_images
    fi
    
    if [ "$SKIP_DOCS" = false ]; then
        generate_docs
    fi
    
    if [ "$SKIP_SECURITY" = false ]; then
        run_security_checks
    fi
    
    create_artifacts
    
    # Calculate build time
    END_TIME=$(date +%s)
    BUILD_TIME=$((END_TIME - START_TIME))
    
    echo ""
    echo "🎉 Build completed successfully!"
    echo "⏱️  Total build time: ${BUILD_TIME} seconds"
    echo "📦 Artifacts available in: build-artifacts/"
    echo ""
    echo "Next steps:"
    echo "1. Review build artifacts in build-artifacts/"
    echo "2. Test the Android APK on a device"
    echo "3. Deploy Docker images to staging environment"
    echo "4. Flash firmware to development boards"
    echo "5. Run integration tests"
}

# Run main function with all arguments
main "$@"