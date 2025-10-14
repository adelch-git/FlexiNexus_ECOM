@echo off
REM Gift Genie Demo Dashboard Launcher (Windows)

echo ==========================================
echo   Gift Genie Showcase Dashboard
echo ==========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.11+ from https://www.python.org/
    pause
    exit /b 1
)

REM Check if dependencies are installed
echo [1/3] Checking dependencies...
python -c "import streamlit" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing demo dependencies...
    pip install -r demo/requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install dependencies
        pause
        exit /b 1
    )
)

REM Check backend dependencies
echo [2/3] Checking backend dependencies...
python -c "import sys; sys.path.insert(0, 'curateur-cadeaux/backend'); from app.config import get_settings" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing backend dependencies...
    pip install -r curateur-cadeaux/backend/requirements.txt
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install backend dependencies
        pause
        exit /b 1
    )
)

REM Check .env file
echo [3/3] Checking configuration...
if not exist ".env" (
    echo [WARNING] .env file not found
    echo Please create .env file with eBay credentials
    echo See .env.example for reference
    pause
)

echo.
echo ==========================================
echo   Launching Dashboard...
echo ==========================================
echo.
echo Dashboard will open at: http://localhost:8501
echo Press Ctrl+C to stop
echo.

REM Launch Streamlit
streamlit run demo/app.py

pause
