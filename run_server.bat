@echo off
REM Run TpT Auto-Generator Server
REM This must be running for the Chrome Extension to work!

echo ========================================
echo TpT Auto-Generator - Server
echo ========================================
echo.
echo Server will run at: http://localhost:8765
echo.
echo IMPORTANT: Keep this window open!
echo The extension connects to this server.
echo.
echo Press Ctrl+C to stop the server.
echo.
echo ========================================

cd /d "%~dp0"
python server.py
