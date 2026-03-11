# Quick Start Guide - Fish Guard Dashboard

Get up and running in 5 minutes!

## ⚡ Fastest Way to Get Started

### 1. **Prerequisites Check**

Ensure you have installed:
- Python 3.9+ → https://www.python.org/downloads/
- PostgreSQL 12+ → https://www.postgresql.org/download/
- Node.js 18+ → https://nodejs.org/

Verify installations:
```bash
python --version
psql --version
node --version
```

### 2. **Clone & Setup** (2 minutes)

```bash
# Clone the repository
git clone https://github.com/yourusername/fish-guard-dashboard.git
cd fish-guard-dashboard

# Copy environment template
cp .env.example .env

# Edit .env - UPDATE DATABASE CREDENTIALS!
# Windows: notepad .env
# Mac/Linux: nano .env
```

**IMPORTANT: Edit these two lines in `.env`:**
```env
DATABASE_URL=postgresql://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/fish_guard_db
JWT_SECRET_KEY=your-super-secret-key-change-this
```

### 3. **Install Dependencies** (2 minutes)

```bash
# Backend Python packages
cd backend
pip install -r requirements.txt
cd ..

# Frontend Node packages
cd frontend
npm install
cd ..
```

### 4. **Start the Application** (1 minute)

#### Option A: Automated Start (Windows/Mac/Linux)

```bash
# One command to start everything!
python start.py
```

#### Option B: Manual Start

**Terminal 1 - Backend:**
```bash
cd backend
python run.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

### 5. **Access Your Application**

- **Frontend Dashboard**: http://localhost:5173
- **API Documentation**: http://localhost:8000/api/docs
- **Backend API**: http://localhost:8000

---

## 🔑 Accessing the App

The database is created automatically when the backend starts.
Tables are created automatically.

**Default Demo Users** (if seeded from env):
- Email: `admin@example.com`
- Password: `ChangeMe123!` (see `.env`)

---

## 📁 Project Structure

```
fish-guard-dashboard/
├── backend/              # Python/FastAPI API server
│   ├── src/             # Source code
│   ├── run.py           # Start backend (auto-initializes DB)
│   ├── startup.py       # Manual DB setup script
│   └── requirements.txt # Python dependencies
├── frontend/            # React/Vite Dashboard
│   ├── src/            # React components
│   ├── package.json    # NPM dependencies
│   └── vite.config.ts  # Vite configuration
├── README.md           # Full documentation
├── .env                # Your configuration (git-ignored)
├── .env.example        # Configuration template
├── start.py            # Automated startup script
└── start.bat           # Windows quick start
```

---

## 🆘 Common Issues & Solutions

### "PostgreSQL Connection Failed"
```bash
# Start PostgreSQL (if installed locally)
# Windows: Open Services and start PostgreSQL
# Mac: brew services start postgresql
# Linux: sudo systemctl start postgresql

# Test connection
psql -U postgres -h localhost
```

### "Port 5173 or 8000 Already in Use"
```bash
# Kill process using that port
# Windows: netstat -ano | findstr :5173
# Mac/Linux: lsof -i :5173

# Or change port in .env:
SERVER_PORT=8001
```

### "Module Not Found" Error
```bash
cd backend
pip install -r requirements.txt

# Or if using virtual environment:
source venv/bin/activate  # Mac/Linux
python -m pip install -r requirements.txt
```

### "Dependencies Not Installed"
```bash
# Backend
cd backend && pip install -r requirements.txt

# Frontend
cd frontend && npm install
```

---

##  Environment Variables Cheat Sheet

| Variable | What is it? | Example |
|----------|-----------|---------|
| `DATABASE_URL` | PostgreSQL connection | `postgresql://user:pass@localhost:5432/db` |
| `JWT_SECRET_KEY` | API security key | Generate with: `python -c "import secrets; print(secrets.token_urlsafe(32))"` |
| `BACKEND_URL` | API server location | `http://localhost:8000` |
| `FRONTEND_URL` | Front-end location | `http://localhost:5173` |
| `SERVER_PORT` | API port | `8000` |
| `SERVER_RELOAD` | Dev mode (auto-reload) | `true` or `false` |

Full reference: See `.env.example`

---

## 🔄 Development Workflow

### Working on Backend
```bash
cd backend
python run.py  # Auto-reloads on code changes
```

### Working on Frontend
```bash
cd frontend
npm run dev    # Hot-reload development server
```

### Stopping the Application
Press `Ctrl+C` in the terminal

---

## 📚 Next Steps

- Read the [Full README.md](README.md) for comprehensive documentation
- Check [API Documentation](http://localhost:8000/api/docs) when app is running
- Review the source code organization in the README

---

## 🚀 Ready to Deploy?

See the **Production Deployment** section in [README.md](README.md)

---

**Questions?** Check the full [README.md](README.md) or review the troubleshooting section above.

**Happy coding! 🎉**
