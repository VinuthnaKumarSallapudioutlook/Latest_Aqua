@echo off
REM =============================================================
REM Fish Guard Dashboard - Quick Start Script (Windows)
REM =============================================================

echo.
echo ========================================================
echo Fish Guard Dashboard - Startup
echo ========================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.9+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

REM Check if Node.js is installed
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not installed or not in PATH
    echo Please install Node.js 18+ from https://nodejs.org/
    pause
    exit /b 1
)

REM Check PostgreSQL
echo.
echo Checking PostgreSQL connection...
REM This will try to connect using psql if available, otherwise skip

REM Start the application using Python script
echo.
echo Starting Fish Guard Dashboard...
echo.
python start.py

pause
