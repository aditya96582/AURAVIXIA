# ALH Medical - Quick Start Guide

## Prerequisites
- Node.js 18+ 
- Python 3.8+
- PowerShell (Windows)

## Quick Setup

### Option 1: Automated Setup (Recommended)
```powershell
# Run the automated setup script
.\start-dev.ps1
```

### Option 2: Manual Setup

#### 1. Start Backend (Terminal 1)
```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
pip install fastapi uvicorn python-multipart pydantic
python simple_main.py
```

#### 2. Start Frontend (Terminal 2)
```bash
cd frontend
npm install
npm run dev
```

## Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## Demo Credentials

```
Email: demo@alh.com
Password: demo123
```

## Features Available for Testing

### ✅ Working Features
- **Authentication**: Login/logout with demo credentials
- **Dashboard**: Personalized medical dashboard
- **Mock Vital Monitoring**: Simulated heart rate, SpO2, blood pressure
- **Safety Systems**: Emergency stop functionality
- **Wallet Integration**: Mock wallet with balance display
- **Therapy Recommendations**: Sample light therapy plans
- **Responsive Design**: Mobile and desktop optimized

### 🔄 Mock Data Features
- Real-time vital signs (simulated)
- Safety threshold monitoring
- Emergency stop protocols
- Session management
- Audit logging

### 🎯 Key Testing Scenarios

1. **Login Flow**
   - Try invalid credentials
   - Use demo login button
   - Test logout functionality

2. **Vital Monitoring**
   - Watch real-time vital updates
   - Observe safety status changes
   - Test emergency stop button

3. **Responsive Design**
   - Test on different screen sizes
   - Check mobile navigation
   - Verify accessibility features

4. **Safety Features**
   - Emergency stop dialog
   - Safety bar status indicators
   - Critical vital alerts

## Troubleshooting

### Backend Issues
- Ensure Python 3.8+ is installed
- Check if port 8000 is available
- Verify virtual environment activation

### Frontend Issues
- Ensure Node.js 18+ is installed
- Clear npm cache: `npm cache clean --force`
- Delete node_modules and reinstall: `rm -rf node_modules && npm install`

### CORS Issues
- Backend is configured for localhost:3000
- Check browser console for CORS errors
- Ensure both servers are running

## Development Notes

- Backend uses FastAPI with mock data (no database required)
- Frontend uses Next.js 14 with React 18
- Styling with Tailwind CSS and Radix UI components
- Mock vital data updates every 2 seconds
- All authentication is mocked for testing

## Next Steps

1. Test all authentication flows
2. Explore the dashboard features
3. Test vital monitoring and safety systems
4. Check responsive design on different devices
5. Verify accessibility features work correctly

For production deployment, see `DEPLOYMENT.md`.