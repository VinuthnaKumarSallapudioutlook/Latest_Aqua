# Installation & Deployment Guide

Complete guide for installing and deploying the Fish Guard Dashboard.

---

## 🖥️ Local Development Setup

### Step 1: Install Required Software

#### Python 3.9+
1. Download from https://www.python.org/downloads/
2. **Important**: Check "Add Python to PATH" during installation
3. Verify: `python --version`

#### PostgreSQL 12+
1. Download from https://www.postgresql.org/download/
2. Install with default settings
3. Remember the postgres password you set
4. Verify: `psql --version`

#### Node.js 18+
1. Download from https://nodejs.org/ (LTS version)
2. Install with default settings
3. Verify: `node --version` and `npm --version`

### Step 2: Clone & Configure

```bash
# Clone repository
git clone https://github.com/yourusername/fish-guard-dashboard.git
cd fish-guard-dashboard

# Copy environment template
cp .env.example .env
```

### Step 3: Configure Database Connection

Edit `.env` and update:

```env
DATABASE_URL=postgresql://postgres:YOUR_POSTGRES_PASSWORD@localhost:5432/fish_guard_db
JWT_SECRET_KEY=your-generated-secret-key
```

Generate a secure JWT key:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Step 4: Install Dependencies

```bash
# Backend
cd backend
pip install -r requirements.txt

# Frontend
cd frontend
npm install
```

### Step 5: Run Application

**Option A: Automatic (Recommended)**
```bash
python start.py
```

**Option B: Manual**

Terminal 1:
```bash
cd backend
python run.py
```

Terminal 2:
```bash
cd frontend
npm run dev
```

---

## 📱 Production Deployment

### Pre-Deployment Checklist

- [ ] Environment variables configured
- [ ] JWT_SECRET_KEY is strong and unique
- [ ] Database is backed up
- [ ] Frontend build is optimized
- [ ] Backend is tested
- [ ] SSL/TLS certificates obtained (if using HTTPS)

### Frontend Deployment

#### Build for Production

```bash
cd frontend
npm run build
```

This creates an optimized `dist/` folder with static files.

#### Deploy Static Files

Upload the `frontend/dist/` folder to:
- **Vercel** (easiest for Next.js-like apps)
- **AWS S3 + CloudFront**
- **Netlify**
- **GitHub Pages**
- **Any web server** (nginx, Apache)

Example with nginx:
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    
    root /var/www/fish-guard-dashboard/frontend/dist;
    index index.html;
    
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # Proxy API requests to backend
    location /api {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Backend Deployment

#### Using Docker (Recommended)

Create `backend/Dockerfile`:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "run.py"]
```

Build and run:
```bash
docker build -t fish-guard-api:latest .
docker run -p 8000:8000 \
  --env-file .env \
  fish-guard-api:latest
```

#### Using Gunicorn + Systemd (Linux)

```bash
# Install Gunicorn
pip install gunicorn

# Create systemd service
sudo tee /etc/systemd/system/fish-guard-api.service << EOF
[Unit]
Description=Fish Guard API
After=network.target postgresql.service

[Service]
Type=notify
User=www-data
WorkingDirectory=/var/www/fish-guard-dashboard/backend
Environment="PATH=/var/www/fish-guard-dashboard/backend/venv/bin"
EnvironmentFile=/var/www/fish-guard-dashboard/backend/.env
ExecStart=/var/www/fish-guard-dashboard/backend/venv/bin/gunicorn \\
    --workers 4 \\
    --worker-class uvicorn.workers.UvicornWorker \\
    --bind 0.0.0.0:8000 \\
    src.main:app
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Enable and start
sudo systemctl enable fish-guard-api
sudo systemctl start fish-guard-api
```

### Database Deployment

#### PostgreSQL on Cloud

Options:
- **AWS RDS** - Managed PostgreSQL
- **Google Cloud SQL** - Managed PostgreSQL
- **Azure Database** - Managed PostgreSQL
- **DigitalOcean App Platform** - Managed databases

Example AWS RDS Setup:

```env
DATABASE_URL=postgresql://admin:PASSWORD@your-db-instance.c1234567.us-east-1.rds.amazonaws.com:5432/fish_guard_db
```

#### Initialize Remote Database

```bash
# From your local machine
export DATABASE_URL="postgresql://admin:password@remote-host.com:5432/fish_guard_db"
cd backend
python startup.py  # Creates database and tables
```

---

## 🔒 Security for Production

### Essential Security Steps

1. **Change Default Credentials**
   ```env
   JWT_SECRET_KEY=your-unique-generated-key
   POSTGRES_PASSWORD=very-strong-password
   ```

2. **Enable HTTPS**
   - Use Let's Encrypt for free SSL certificates
   - Configure reverse proxy (nginx/Apache)

3. **Update CORS Settings**
   ```env
   ALLOWED_ORIGINS=https://yourdomain.com
   ```

4. **Disable Debug Mode**
   ```env
   SERVER_RELOAD=false
   AUTH_BYPASS=false
   DEBUG=false
   ```

5. **Set Strong JWT Secret**
   ```bash
   python -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

6. **Database Security**
   - Use strong passwords
   - Enable SSL for database connections
   - Regular backups
   - Restrict access to PostgreSQL port

7. **Backend Security**
   - Run behind reverse proxy
   - Enable HTTPS only
   - Rate limiting
   - Input validation
   - SQL injection prevention (already handled by SQLAlchemy)

### Environment Template for Production

```env
# Security
DATABASE_URL=postgresql://username:secure_password@prod-db-host:5432/fish_guard_db
JWT_SECRET_KEY=generate-this-securely
3_SECRET_KEY=another-secure-key

# URLs
BACKEND_URL=https://api.yourdomain.com
FRONTEND_URL=https://yourdomain.com
ALLOWED_ORIGINS=https://yourdomain.com

# Server Configuration
SERVER_HOST=0.0.0.0
SERVER_PORT=8000
SERVER_RELOAD=false
AUTH_BYPASS=false

# Database
POSTGRES_ADMIN_DB=postgres

# Email Configuration (Optional)
SMTP_SERVER=your-smtp-host
SMTP_PORT=587
SENDER_EMAIL=alerts@yourdomain.com
SENDER_PASSWORD=app-specific-password

# SMS (Optional)
TWILIO_ACCOUNT_SID=your-account-sid
TWILIO_AUTH_TOKEN=your-auth-token
TWILIO_PHONE_NUMBER=your-twilio-number
```

---

## 🚀 Deployment to Popular Platforms

### Heroku Deployment

```bash
# Install Heroku CLI
# Login
heroku login

# Create app
heroku create fish-guard-app
heroku addons:create heroku-postgresql:standard-0

# Set environment variables
heroku config:set JWT_SECRET_KEY=your-secret
heroku config:set DATABASE_URL=<postgresql-url-from-addon>

# Deploy
git push heroku main
```

### DigitalOcean App Platform

1. Push code to GitHub
2. Connect repository to DigitalOcean
3. Configure environment
4. Deploy

### AWS Elastic Beanstalk

```bash
# Install EB CLI
pip install awsebcli

# Initialize
eb init -p python-3.11 fish-guard-app

# Deploy
eb create fish-guard-env
eb deploy
```

---

## 📊 Monitoring & Maintenance

### Health Check Endpoint

```bash
curl http://localhost:8000/health
# Response: {"status": "healthy"}
```

### Database Maintenance

```bash
# Backup PostgreSQL
pg_dump -U postgres -h localhost fish_guard_db > backup.sql

# Restore PostgreSQL
psql -U postgres -h localhost fish_guard_db < backup.sql
```

### Log Monitoring

Backend logs:
```bash
# From backend directory
tail -f logs/app.log
```

### Performance Monitoring

- **Frontend**: Use browser DevTools
- **Backend**: Add APM tools like Sentry, New Relic
- **Database**: Use PostgreSQL tools

---

## 🔄 Continuous Integration/Deployment

### GitHub Actions Example

Create `.github/workflows/deploy.yml`:

```yaml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      
      - name: Backend Tests
        run: |
          cd backend
          pip install -r requirements.txt
          pytest
      
      - name: Frontend Build
        run: |
          cd frontend
          npm install
          npm run build
      
      - name: Deploy
        run: |
          # Your deployment script here
          echo "Deploying to production..."
```

---

## 📝 Troubleshooting Production Issues

### Issue: Application Won't Start

Check logs:
```bash
# Backend
docker logs fish-guard-api
# or
systemctl status fish-guard-api

# Frontend
check browser console
```

### Issue: Database Connection Failed

```bash
# Verify PostgreSQL is accessible
psql -U username -h database-host -d fish_guard_db

# Check DATABASE_URL format:
# postgresql://user:password@host:port/database
```

### Issue: CORS Errors

In `.env`:
```env
ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

### Issue: Memory Issues

- Increase server resources
- Optimize database queries
- Enable caching
- Use CDN for frontend assets

---

## 📚 Additional Resources

- [FastAPI Deployment](https://fastapi.tiangolo.com/deployment/)
- [Vite Production Build](https://vitejs.dev/guide/build.html)
- [PostgreSQL Administration](https://www.postgresql.org/docs/)
- [Docker Best Practices](https://docs.docker.com/develop/dev-best-practices/)

---

**Ready to go live? 🚀**
