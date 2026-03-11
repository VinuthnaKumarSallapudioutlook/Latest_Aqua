# Fish Guard Dashboard

An Aquaculture IoT Monitoring Dashboard for real-time sensor data collection, analysis, and alert management.

---

## 📋 Prerequisites

Before getting started, ensure you have the following installed:

- **Python 3.9+** - [Download](https://www.python.org/downloads/)
- **PostgreSQL 12+** - [Download](https://www.postgresql.org/download/)
- **Node.js 18+** - [Download](https://nodejs.org/)
- **npm** or **bun** - Comes with Node.js

### Verify Installations

```bash
python --version      # Should be 3.9 or higher
psql --version        # Should be 12 or higher
node --version        # Should be 18 or higher
npm --version         # Should be 9 or higher
```

---

## ⚡ Quick Start (Recommended)

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/fish-guard-dashboard.git
cd fish-guard-dashboard
```

### 2. Setup Environment Variables

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your PostgreSQL credentials
# On Windows: notepad .env
# On Mac/Linux: nano .env
```

**Critical: Update these in `.env`:**
```
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/fish_guard_db
JWT_SECRET_KEY=your-very-secure-secret-key-change-this
```

### 3. Install Backend Dependencies

```bash
cd backend
pip install -r requirements.txt
cd ..
```

### 4. Install Frontend Dependencies

```bash
cd frontend
npm install
cd ..
```

### 5. Initialize Database

```bash
# This will create the database and tables automatically
cd backend
python startup.py
cd ..
```

### 6. Start the Application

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

### 7. Access the Application

- **Frontend**: http://localhost:5173
- **API Docs**: http://localhost:8000/api/docs

---

## 📊 Application Features

### Backend API
- **Authentication**: JWT-based user authentication
- **User Management**: Admin, Manager, and User roles
- **Device Management**: IoT sensor device tracking
- **Sensor Data**: Real-time data collection and storage
- **Alerts**: Threshold-based alert system with SMS/Email notifications
- **Analytics**: Historical data analysis and reporting
- **Logs**: Activity and audit logging

### Frontend Dashboard
- **Real-time Monitoring**: Live sensor data visualization
- **Device Management**: Create and manage IoT devices
- **Alert Dashboard**: View and manage system alerts
- **User Management**: Administrative user controls
- **Settings**: Application configuration and preferences

---

## 🔧 Detailed Setup Guide

### Backend Setup

#### 1. Python Environment

```bash
cd backend

# Create virtual environment (optional but recommended)
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Mac/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. Database Configuration

Edit `backend/.env`:
```env
# PostgreSQL connection
DATABASE_URL=postgresql://postgres:YOUR_PASSWORD@localhost:5432/fish_guard_db

# JWT configuration
JWT_SECRET_KEY=change-this-to-a-secure-random-key

# Server configuration
SERVER_HOST=127.0.0.1
SERVER_PORT=8000
SERVER_RELOAD=true  # Auto-reload on code changes

# Frontend URL for CORS
FRONTEND_URL=http://localhost:5173
```

#### 3. Database Initialization

```bash
# Option A: Automatic (Recommended)
# This will create database and tables automatically when you run the app
python run.py

# Option B: Manual Setup
python startup.py          # Creates database and tables
python run.py              # Start the server
```

### Frontend Setup

#### 1. Install Dependencies

```bash
cd frontend
npm install
```

#### 2. Environment Configuration

The frontend automatically detects the backend at `http://localhost:8000`. 

To use a different backend URL, create `frontend/.env`:
```env
VITE_API_URL=http://your-backend-url:8000/api/v1
```

#### 3. Development Server

```bash
npm run dev      # Start with hot reload
npm run build    # Production build
npm run preview  # Preview production build
npm run lint     # Check code quality
```

---

## 🚀 Running the Application

### Development Mode (Automatic Database Setup)

```bash
# Terminal 1: Backend
cd backend
python run.py

# Terminal 2: Frontend  
cd frontend
npm run dev
```

**That's it!** The backend will automatically:
- ✓ Create the PostgreSQL database if it doesn't exist
- ✓ Create all required tables
- ✓ Apply any schema migrations
- ✓ Start the API server

### Production Mode

```bash
# Backend
cd backend
pip install -r requirements.txt
python startup.py    # One-time setup
python run.py        # Start server

# Frontend
cd frontend
npm install
npm run build        # Create optimized build
npm run preview      # Test production build
```

---

## 🌐 API Endpoints

### Authentication
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/refresh` - Refresh access token
- `POST /api/v1/auth/logout` - User logout

### Users
- `GET /api/v1/users/me` - Get current user
- `GET /api/v1/users` - List users (admin only)
- `PUT /api/v1/users/{id}` - Update user profile

### Devices
- `GET /api/v1/devices` - List devices
- `POST /api/v1/devices` - Create device
- `PUT /api/v1/devices/{id}` - Update device
- `DELETE /api/v1/devices/{id}` - Delete device

### Sensor Readings
- `GET /api/v1/sensors/{device_id}` - Get sensor data
- `POST /api/v1/sensors/readings` - Submit sensor reading

### Full documentation available at: `http://localhost:8000/api/docs`

---

## 🔐 Security Configuration

### For Development

The `.env` file has development defaults. In development mode, you can bypass authentication:

```env
AUTH_BYPASS=true  # Only for development!
```

### For Production

**IMPORTANT**: Never commit sensitive information!

1. Generate a strong JWT secret:
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

2. Update production `.env`:
   ```env
   JWT_SECRET_KEY=your-generated-secret-key
   BACKEND_URL=https://your-production-domain.com
   FRONTEND_URL=https://your-production-domain.com
   SERVER_RELOAD=false
   AUTH_BYPASS=false
   ```

3. Use environment-specific variables and secrets management.

---

## 📦 Project Structure

```
fish-guard-dashboard/
├── backend/
│   ├── src/
│   │   ├── main.py                 # FastAPI app entry point
│   │   ├── config.py               # Configuration
│   │   ├── database.py             # Database setup
│   │   ├── models.py               # SQLAlchemy models
│   │   ├── routes/                 # API route handlers
│   │   ├── controllers/            # Business logic
│   │   └── utils/                  # Helper utilities
│   ├── run.py                      # Server launcher with auto DB setup
│   ├── startup.py                  # Database initialization script
│   ├── setup_db.py                 # PostgreSQL database creation
│   ├── init_db.py                  # Table initialization
│   ├── requirements.txt            # Python dependencies
│   └── .env                        # Environment variables (ignored in git)
│
├── frontend/
│   ├── src/
│   │   ├── pages/                  # Page components
│   │   ├── components/             # Reusable components
│   │   ├── services/               # API client services
│   │   ├── contexts/               # React contexts
│   │   ├── layouts/                # Layout components
│   │   └── App.tsx                 # Main app component
│   ├── index.html                  # HTML entry point
│   ├── vite.config.ts              # Vite configuration
│   ├── package.json                # NPM dependencies
│   └── tsconfig.json               # TypeScript configuration
│
├── .env.example                    # Environment template
├── .gitignore                      # Git ignore patterns
├── README.md                       # This file
```

---

## 🐛 Troubleshooting

### Issue: PostgreSQL Connection Failed

**Problem**: `Could not connect to PostgreSQL server`

**Solution**:
```bash
# Check PostgreSQL is running
# Windows: Services > PostgreSQL
# Mac: brew services list
# Linux: sudo systemctl status postgresql

# Verify connection
psql -U postgres -h localhost -d postgres
```

### Issue: Port Already in Use

**Problem**: `Address already in use` on port 8000 or 5173

**Solution**:
```bash
# Change port in .env
SERVER_PORT=8001

# Or kill process using the port
# Windows: netstat -ano | findstr :8000
# Mac/Linux: lsof -i :8000
```

### Issue: Module Not Found Error

**Problem**: `ModuleNotFoundError: No module named 'fastapi'`

**Solution**:
```bash
cd backend
pip install -r requirements.txt
# Or if in virtual env:
source venv/bin/activate  # Mac/Linux
pip install -r requirements.txt
```

### Issue: Database Already Exists Error

**Problem**: `Database already exists`

**Solution**: The error is expected on subsequent runs. The app will connect to the existing database.

### Issue: Frontend Cannot Connect to Backend

**Problem**: `Network Error: Failed to fetch` at `http://localhost:8000`

**Solution**:
1. Verify backend is running: http://localhost:8000/health
2. Check CORS settings in `backend/.env`:
   ```env
   ALLOWED_ORIGINS=http://localhost:5173
   ```
3. If using different hostname, update frontend `.env`:
   ```env
   VITE_API_URL=http://your-backend-host:8000/api/v1
   ```

### Issue: Tables Not Created

**Problem**: `relation does not exist` SQL errors

**Solution**:
```bash
cd backend
# Force database recreation
python startup.py
python run.py
```

---

## 📝 Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | ✓ Required | PostgreSQL connection string |
| `JWT_SECRET_KEY` | ✓ Required | Secret key for JWT signing |
| `BACKEND_URL` | `http://localhost:8000` | Backend server URL |
| `FRONTEND_URL` | `http://localhost:5173` | Frontend application URL |
| `SERVER_HOST` | `127.0.0.1` | Server bind address |
| `SERVER_PORT` | `8000` | Server port |
| `SERVER_RELOAD` | `true` | Auto-reload on code changes |
| `AUTH_BYPASS` | `false` | Bypass authentication (dev only) |
| `ALLOWED_ORIGINS` | FRONTEND_URL | CORS allowed origins |
| `TWILIO_ACCOUNT_SID` | Optional | Twilio SMS service |
| `TWILIO_AUTH_TOKEN` | Optional | Twilio authentication |
| `TWILIO_PHONE_NUMBER` | Optional | Sender phone number |

---

## 🔄 Development Workflow

### Adding a New Feature

1. **Backend**:
   ```bash
   cd backend
   # Create route file in src/routes/
   # Create controller in src/controllers/
   # Add models to src/models.py
   ```

2. **Frontend**:
   ```bash
   cd frontend
   # Create page/component in src/pages/ or src/components/
   # Add API service in src/services/api.ts
   ```

### Running Tests

```bash
# Backend unit tests
cd backend
pytest

# Frontend tests
cd frontend
npm run test
```

---

## 📚 API Documentation

Interactive API documentation is available at:

**Swagger UI**: http://localhost:8000/api/docs
**ReDoc**: http://localhost:8000/api/redoc

Browse the endpoints, try them out, and generate code examples.

---

## 🤝 Contributing

1. Create a feature branch
2. Make your changes
3. Commit with descriptive messages
4. Push and create a pull request

---

## 📄 License

This project is licensed under the MIT License - see LICENSE file for details.

---

## 💡 Tips & Best Practices

1. **Always use virtual environments** for Python to avoid dependency conflicts
2. **Keep secrets in `.env`** - never commit sensitive data
3. **Test locally before pushing** to ensure everything works
4. **Use `.env.example`** as a template for new environment setups
5. **Enable RELOAD in development** but disable in production
6. **Backup your database** regularly if using persistent data

---

## 🆘 Support

For issues and questions:
1. Check the Troubleshooting section
2. Review the `.env.example` file
3. Check the API documentation at `/api/docs`
4. Review application logs for error messages

---

**Happy coding! 🚀**
