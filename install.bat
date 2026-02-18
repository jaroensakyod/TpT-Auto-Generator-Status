@echo off
REM TpT Auto-Generator - Installation Script

echo ========================================
echo TpT Auto-Generator - Setup
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found! Please install Python 3.8+
    pause
    exit /b 1
)
echo [OK] Python found

REM Install dependencies
echo.
echo [1/3] Installing Python dependencies...
pip install -r requirements.txt

REM Install Playwright
echo.
echo [2/3] Installing Playwright browsers...
playwright install chromium

REM Create directories
echo.
echo [3/3] Creating directories...
mkdir output\worksheets 2>nul
mkdir data 2>nul
mkdir logs 2>nul

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo NEXT STEPS:
echo 1. Start the server: run_server.bat
echo 2. Load extension: chrome://extensions
echo 3. Click "Start Automation" in the extension
echo.
echo IMPORTANT: Keep the server window open!
echo.
pause
