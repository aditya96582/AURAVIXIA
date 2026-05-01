# 🚀 ALH Medical App - Quick Run Guide

## Prerequisites
- **Node.js 18+** - [Download here](https://nodejs.org/)
- **Python 3.8+** - [Download here](https://python.org/)

## 🎯 Quick Start (Recommended)

### Option 1: Double-click to run
1. Double-click `run-app.bat` file
2. Wait for both servers to start
3. Open http://localhost:3000 in your browser

### Option 2: PowerShell
```powershell
.\run-app.ps1
```

### Option 3: Manual Setup
```bash
# Terminal 1 - Backend
cd backend
venv\Scripts\activate
pip install fastapi uvicorn python-multipart pydantic
python simple_main.py

# Terminal 2 - Frontend  
cd frontend
npm install
npm run dev
```

## 🌐 Access Points

- **Web App**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

## 🔐 Demo Login

```
Email: demo@alh.com
Password: demo123
```

## ✨ Available Features

### ✅ Working Features
- **Authentication**: Login/logout system
- **Dashboard**: Medical dashboard with vital signs
- **Vital Monitoring**: Real-time heart rate, SpO2, blood pressure (simulated)
- **Safety Systems**: Emergency stop functionality
- **Wallet**: Mock wallet with balance display
- **Therapy Plans**: Sample light therapy recommendations
- **Responsive Design**: Works on mobile and desktop

### 🔄 Mock Data
- All vital signs are simulated for testing
- Safety thresholds and alerts work
- Emergency stop protocols functional
- Session management active
- Audit logging enabled

## 🛠️ Troubleshooting

### Backend Issues
- Ensure Python 3.8+ is installed
- Check if port 8000 is free
- Virtual environment should activate automatically

### Frontend Issues  
- Ensure Node.js 18+ is installed
- If npm install fails, try: `npm cache clean --force`
- Delete node_modules and reinstall if needed

### Port Conflicts
- Backend runs on port 8000
- Frontend runs on port 3000
- Make sure these ports are available

## 🔧 Development Notes

- Backend uses FastAPI with mock data (no database required)
- Frontend uses Next.js 14 with React 18
- Styling with Tailwind CSS and Radix UI
- Mock vital data updates every 2 seconds
- All authentication is mocked for testing

## 🛑 Stopping the App

Press `Ctrl+C` in the terminal or close the command window.

## 📱 Testing Scenarios

1. **Login Flow**: Try invalid credentials, then use demo login
2. **Vital Monitoring**: Watch real-time updates and safety status
3. **Emergency Stop**: Test the emergency stop button
4. **Responsive Design**: Test on different screen sizes
5. **Safety Features**: Check safety bar and critical alerts

---

**Need help?** Check the logs in the terminal for any error messages.