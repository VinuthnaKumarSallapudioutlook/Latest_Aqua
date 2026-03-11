#!/usr/bin/env python
"""
Complete application startup script for Fish Guard Dashboard.
This script manages both frontend and backend startup with proper initialization.

Usage:
    python start.py              # Start both backend and frontend
    python start.py --backend    # Start only backend
    python start.py --frontend   # Start only frontend
"""

import os
import sys
import subprocess
import time
import platform
import argparse
from pathlib import Path

# Platform detection
IS_WINDOWS = platform.system() == "Windows"

class AppStarter:
    def __init__(self):
        self.root_dir = Path(__file__).parent
        self.backend_dir = self.root_dir / "backend"
        self.frontend_dir = self.root_dir / "frontend"
    
    def run_command(self, cmd, cwd=None, shell=False):
        """Execute a command and return the process."""
        print(f"\n{'='*60}")
        print(f"Running: {' '.join(cmd) if isinstance(cmd, list) else cmd}")
        print(f"Location: {cwd or 'current directory'}")
        print(f"{'='*60}\n")
        
        try:
            if IS_WINDOWS:
                process = subprocess.Popen(
                    cmd,
                    cwd=cwd,
                    shell=shell,
                    creationflags=subprocess.CREATE_NEW_CONSOLE
                )
            else:
                process = subprocess.Popen(
                    cmd,
                    cwd=cwd,
                    shell=shell,
                )
            return process
        except Exception as e:
            print(f"✗ Error running command: {e}")
            return None
    
    def verify_environment(self):
        """Verify required tools and environment."""
        print("\n" + "="*60)
        print("Verifying environment...")
        print("="*60)
        
        # Check Python
        try:
            result = subprocess.run(
                ["python", "--version"],
                capture_output=True,
                text=True
            )
            print(f"✓ Python: {result.stdout.strip()}")
        except:
            print("✗ Python not found")
            return False
        
        # Check Node.js
        try:
            result = subprocess.run(
                ["node", "--version"],
                capture_output=True,
                text=True
            )
            print(f"✓ Node.js: {result.stdout.strip()}")
        except:
            print("✗ Node.js not found")
            return False
        
        # Check npm
        try:
            result = subprocess.run(
                ["npm", "--version"],
                capture_output=True,
                text=True
            )
            print(f"✓ npm: {result.stdout.strip()}")
        except:
            print("✗ npm not found")
            return False
        
        return True
    
    def verify_dependencies(self):
        """Verify dependencies are installed."""
        print("\n" + "="*60)
        print("Checking dependencies...")
        print("="*60)
        
        # Check backend dependencies
        backend_venv = self.backend_dir / "venv"
        if not backend_venv.exists():
            print("✗ Backend venv not found")
            print("  Run: cd backend && pip install -r requirements.txt")
            return False
        print("✓ Backend dependencies installed")
        
        # Check frontend dependencies
        frontend_node = self.frontend_dir / "node_modules"
        if not frontend_node.exists():
            print("✗ Frontend node_modules not found")
            print("  Run: cd frontend && npm install")
            return False
        print("✓ Frontend dependencies installed")
        
        return True
    
    def verify_environment_file(self):
        """Verify .env file exists."""
        env_file = self.root_dir / ".env"
        if not env_file.exists():
            print("\n✗ .env file not found")
            print("  Creating from .env.example...")
            env_example = self.root_dir / ".env.example"
            if env_example.exists():
                import shutil
                shutil.copy(env_example, env_file)
                print("✓ .env created from .env.example")
                print("  Please edit .env with your database credentials")
                return False
        print("✓ .env file exists")
        return True
    
    def start_backend(self):
        """Start the backend server."""
        print("\n" + "="*60)
        print("Starting Backend Server (FastAPI)")
        print("="*60)
        
        activate_cmd = (
            self.backend_dir / "venv" / "Scripts" / "activate.bat"
            if IS_WINDOWS
            else self.backend_dir / "venv" / "bin" / "activate"
        )
        
        if IS_WINDOWS:
            cmd = [
                str(activate_cmd),
                "&&",
                "python",
                "run.py"
            ]
        else:
            cmd = f"source {activate_cmd} && python run.py"
        
        return self.run_command(cmd, cwd=self.backend_dir, shell=True)
    
    def start_frontend(self):
        """Start the frontend development server."""
        print("\n" + "="*60)
        print("Starting Frontend Server (Vite)")
        print("="*60)
        
        if IS_WINDOWS:
            cmd = ["npm", "run", "dev"]
        else:
            cmd = ["npm", "run", "dev"]
        
        return self.run_command(cmd, cwd=self.frontend_dir)
    
    def start_all(self):
        """Start both backend and frontend."""
        print("\n" + "="*60)
        print("Fish Guard Dashboard - Complete Startup")
        print("="*60)
        
        # Verify environment
        if not self.verify_environment():
            print("\n✗ Environment verification failed")
            return False
        
        # Verify dependencies
        if not self.verify_dependencies():
            print("\n✗ Dependency verification failed")
            print("Please install dependencies using:")
            print("  cd backend && pip install -r requirements.txt")
            print("  cd frontend && npm install")
            return False
        
        # Verify .env
        if not self.verify_environment_file():
            print("\n⚠ Please update .env with your database credentials")
        
        # Start backend
        backend_process = self.start_backend()
        if not backend_process:
            print("✗ Failed to start backend")
            return False
        
        # Wait for backend to initialize
        print("\n⏳ Waiting for backend to initialize (5 seconds)...")
        time.sleep(5)
        
        # Start frontend
        frontend_process = self.start_frontend()
        if not frontend_process:
            print("✗ Failed to start frontend")
            backend_process.terminate()
            return False
        
        print("\n" + "="*60)
        print("✓ Both servers started successfully!")
        print("="*60)
        print("\nAccess your application:")
        print("  Frontend: http://localhost:5173")
        print("  Backend:  http://localhost:8000")
        print("  API Docs: http://localhost:8000/api/docs")
        print("\nPress Ctrl+C to stop both servers")
        print("="*60)
        
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\nShutting down...")
            backend_process.terminate()
            frontend_process.terminate()
            backend_process.wait(timeout=5)
            frontend_process.wait(timeout=5)
            print("✓ All servers stopped")
        
        return True


def main():
    parser = argparse.ArgumentParser(description="Fish Guard Dashboard Startup")
    parser.add_argument(
        "--backend",
        action="store_true",
        help="Start only backend server"
    )
    parser.add_argument(
        "--frontend",
        action="store_true",
        help="Start only frontend server"
    )
    
    args = parser.parse_args()
    
    starter = AppStarter()
    
    if args.backend:
        starter.start_backend()
    elif args.frontend:
        starter.start_frontend()
    else:
        starter.start_all()


if __name__ == "__main__":
    main()
