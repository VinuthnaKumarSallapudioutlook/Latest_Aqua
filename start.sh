#!/bin/bash

# =============================================================
# Fish Guard Dashboard - Quick Start Script (Mac/Linux)
# =============================================================

echo ""
echo "========================================================"
echo "Fish Guard Dashboard - Startup"
echo "========================================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed"
    echo "Please install Python 3.9+ from https://www.python.org/downloads/"
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "[ERROR] Node.js is not installed"
    echo "Please install Node.js 18+ from https://nodejs.org/"
    exit 1
fi

# Check PostgreSQL
echo ""
echo "Checking PostgreSQL connection..."
if command -v psql &> /dev/null; then
    psql --version
    echo "[INFO] PostgreSQL found"
else
    echo "[WARNING] PostgreSQL client not found in PATH"
    echo "[INFO] Ensure PostgreSQL server is running"
fi

# Start the application using Python script
echo ""
echo "Starting Fish Guard Dashboard..."
echo ""

python3 start.py
