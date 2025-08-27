# ================================================================================
# BTHL Healthcare DaaS - Multi-stage Dockerfile
# File: Dockerfile
# 
# Description: Containerized deployment for all BTHL services
# Build: docker build -t bthl-healthcare-daas:latest .
# ================================================================================

# Base Python image
FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    postgresql-client \
    libpq-dev \
    curl \
    wget \
    gnupg \
    unixodbc \
    unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Create user for running application
RUN groupadd -r bthl && useradd -r -g bthl bthl

# ================================================================================
# Dependencies stage
# ================================================================================
FROM base AS dependencies

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip setuptools wheel && \
    pip install -r requirements.txt && \
    pip install \
    watchdog==3.0.0 \
    aiohttp==3.9.1 \
    aiofiles==23.2.1 \
    redis==5.0.1 \
    psutil==5.9.6 \
    schedule==1.2.0 \
    python-socketio==5.10.0 \
    flask-socketio==5.3.5 \
    flask-jwt-extended==4.5.3 \
    flask-limiter==3.5.0

# ================================================================================
# Processor service
# ================================================================================
FROM dependencies AS processor

# Copy application code
COPY bthl-daas-*.py ./
COPY db-config.yaml ./
COPY templates/ ./templates/
COPY sql/ ./sql/

# Create necessary directories
RUN mkdir -p \
    /app/data/incoming \
    /app/data/processed \
    /app/data/errors \
    /app/data/reports \
    /app/logs \
    /app/archive

# Set permissions
RUN chown -R bthl:bthl /app

# Switch to non-root user
USER bthl

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import sys; sys.exit(0)"

# Default command
CMD ["python", "bthl-daas-service-manager.py", "--mode=all"]

# ================================================================================
# Dashboard service
# ================================================================================
FROM dependencies AS dashboard

# Copy dashboard application
COPY bthl-daas-web-dashboard*.py ./
COPY db-config.yaml ./
COPY static/ ./static/

# Create necessary directories
RUN mkdir -p /app/logs /app/certs

# Set permissions
RUN chown -R bthl:bthl /app

# Switch to non-root user
USER bthl

# Expose ports
EXPOSE 8266 8267

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8266/api/stats || exit 1

# Default command
CMD ["python", "bthl-daas-web-dashboard-v2.py", "--port=8266"]

# ================================================================================
# File watcher service
# ================================================================================
FROM dependencies AS watcher

# Copy necessary scripts
COPY bthl-daas-service-manager.py ./
COPY bthl-daas-combine-spreadsheets.py ./
COPY bthl-daas-import-spreadsheets2postgres.py ./
COPY db-config.yaml ./

# Create directories
RUN mkdir -p /watch /processed /errors /app/logs

# Set permissions
RUN chown -R bthl:bthl /app /watch /processed /errors

# Switch to non-root user
USER bthl

# Default command
CMD ["python", "bthl-daas-service-manager.py", "--mode=monitor"]

# ================================================================================
# Production image (all-in-one)
# ================================================================================
FROM dependencies AS production

# Install nginx and supervisor for process management
RUN apt-get update && apt-get install -y --no-install-recommends \
    nginx \
    supervisor \
    && rm -rf /var/lib/apt/lists/*

# Copy all application code
COPY bthl-*.py ./
COPY *.yaml ./
COPY templates/ ./templates/
COPY sql/ ./sql/
COPY static/ ./static/
COPY scripts/ ./scripts/

# Copy supervisor configuration
COPY <<EOF /etc/supervisor/conf.d/bthl.conf
[supervisord]
nodaemon=true

[program:processor]
command=python /app/bthl-daas-service-manager.py --mode=all
directory=/app
autostart=true
autorestart=true
stderr_logfile=/app/logs/processor.err.log
stdout_logfile=/app/logs/processor.out.log

[program:dashboard]
command=python /app/bthl-daas-web-dashboard-v2.py --port=8266
directory=/app
autostart=true
autorestart=true
stderr_logfile=/app/logs/dashboard.err.log
stdout_logfile=/app/logs/dashboard.out.log

[program:nginx]
command=/usr/sbin/nginx -g 'daemon off;'
autostart=true
autorestart=true
stderr_logfile=/app/logs/nginx.err.log
stdout_logfile=/app/logs/nginx.out.log
EOF

# Copy nginx configuration
COPY <<'EOF' /etc/nginx/sites-enabled/default
server {
    listen 80;
    server_name _;
    
    location / {
        proxy_pass http://127.0.0.1:8266;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    location /health {
        access_log off;
        return 200 "healthy\n";
        add_header Content-Type text/plain;
    }
}

server {
    listen 443 ssl;
    server_name _;
    
    ssl_certificate /app/certs/bthl-server.crt;
    ssl_certificate_key /app/certs/bthl-server.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    
    location / {
        proxy_pass http://127.0.0.1:8266;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
EOF

# Create all necessary directories
RUN mkdir -p \
    /app/data/incoming \
    /app/data/processed \
    /app/data/errors \
    /app/data/reports \
    /app/logs \
    /app/archive \
    /app/backups \
    /app/certs

# Set permissions
RUN chown -R bthl:bthl /app && \
    chown -R www-data:www-data /var/log/nginx /var/lib/nginx

# Expose ports
EXPOSE 80 443 8266 8267 5432 6379

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost/health || exit 1

# Start supervisor
CMD ["/usr/bin/supervisord", "-c", "/etc/supervisor/supervisord.conf"]
