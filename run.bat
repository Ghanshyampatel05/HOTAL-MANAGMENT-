@echo off
REM ============================================
REM  Hotel Tulsi - Hotel Management System
REM  Double-click this file to start the website
REM ============================================
cd /d "%~dp0"
echo Starting Hotel Tulsi Management System...
echo Open http://127.0.0.1:5000 in your browser
echo Press CTRL+C to stop the server
python app.py
pause
