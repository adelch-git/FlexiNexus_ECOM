#!/bin/bash
# Gift Genie Demo Dashboard Launcher (Unix/Linux/Mac)

set -e

echo "=========================================="
echo "  Gift Genie Showcase Dashboard"
echo "=========================================="
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed"
    echo "Please install Python 3.11+ from https://www.python.org/"
    exit 1
fi

# Check Python version
PYTHON_VERSION=$(python3 --version | cut -d' ' -f2 | cut -d'.' -f1,2)
REQUIRED_VERSION="3.11"

if [ "$(printf '%s\n' "$REQUIRED_VERSION" "$PYTHON_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "[WARNING] Python $PYTHON_VERSION detected. Python 3.11+ recommended."
fi

# Check if dependencies are installed
echo "[1/3] Checking dependencies..."
if ! python3 -c "import streamlit" 2>/dev/null; then
    echo "[INFO] Installing demo dependencies..."
    pip3 install -r demo/requirements.txt
fi

# Check backend dependencies
echo "[2/3] Checking backend dependencies..."
if ! python3 -c "import sys; sys.path.insert(0, 'curateur-cadeaux/backend'); from app.config import get_settings" 2>/dev/null; then
    echo "[INFO] Installing backend dependencies..."
    pip3 install -r curateur-cadeaux/backend/requirements.txt
fi

# Check .env file
echo "[3/3] Checking configuration..."
if [ ! -f ".env" ]; then
    echo "[WARNING] .env file not found"
    echo "Please create .env file with eBay credentials"
    echo "See .env.example for reference"
    read -p "Press Enter to continue anyway (Ctrl+C to abort)..."
fi

echo
echo "=========================================="
echo "  Launching Dashboard..."
echo "=========================================="
echo
echo "Dashboard will open at: http://localhost:8501"
echo "Press Ctrl+C to stop"
echo

# Launch Streamlit
streamlit run demo/app.py
