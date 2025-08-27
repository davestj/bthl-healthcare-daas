# BTHL Healthcare DaaS - Deployment Guide v2.0

## Table of Contents

1. [Overview](#overview)
2. [Prerequisites](#prerequisites)
3. [Deployment Options](#deployment-options)
4. [Production Deployment](#production-deployment)
5. [SSL/TLS Configuration](#ssltls-configuration)
6. [Database Setup](#database-setup)
7. [Monitoring Setup](#monitoring-setup)
8. [Security Hardening](#security-hardening)
9. [Backup & Recovery](#backup--recovery)
10. [Troubleshooting](#troubleshooting)

## Overview

This guide provides comprehensive instructions for deploying the BTHL Healthcare DaaS platform in production environments. The system supports multiple deployment options including Docker, Kubernetes, and traditional server deployment.

## Prerequisites

### System Requirements

#### Minimum Requirements
- **CPU**: 4 cores
- **RAM**: 8GB
- **Storage**: 100GB SSD
- **OS**: Ubuntu 22.04 LTS, Debian 12, or Windows Server 2022

#### Recommended Production Requirements
- **CPU**: 8+ cores
- **RAM**: 32GB
- **Storage**: 500GB+ SSD (RAID 10)
- **Network**: 1Gbps connection
- **OS**: Ubuntu 22.04 LTS or RHEL 8

### Software Dependencies

```bash
# Check installed versions
python3 --version          # Required: 3.11+
docker --version           # Required: 24.0+
docker-compose --version   # Required: 2.20+
postgresql --version       # Required: 16+
redis-server --version     # Required: 7.0+
nginx --version           # Required: 1.24+
```

## Deployment Options

### Option 1: Docker Deployment (Recommended)

#### 1. Clone Repository

```bash
git clone https://github.com/davesth/bthl-healthcare-daas.git
cd bthl-healthcare-daas
```

#### 2. Generate SSL Certificates

```bash
# Linux
sudo bash scripts/setup-certs.sh

# Windows (Run as Administrator)
powershell -ExecutionPolicy Bypass -File scripts\setup-certs.ps1
```

#### 3. Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit configuration
nano .env
```

`.env` file:
```env
# Database Configuration
POSTGRES_USER=bthl_user
POSTGRES_PASSWORD=<strong-password>
POSTGRES_DB=bthl_healthcare

# Redis Configuration
REDIS_PASSWORD=<redis-password>

# Dashboard Configuration
DASHBOARD_SECRET_KEY=<random-secret-key>
JWT_SECRET_KEY=<random-jwt-secret>
ADMIN_PASSWORD=<admin-password>

# SSL Configuration
SSL_ENABLED=true
SSL_CERT_PATH=/app/certs/bthl-server.crt
SSL_KEY_PATH=/app/certs/bthl-server.key

# Monitoring
GRAFANA_ADMIN_PASSWORD=<grafana-password>
```

#### 4. Build and Deploy

```bash
# Build images
docker-compose build

# Start all services
docker-compose up -d

# With monitoring stack
docker-compose -f docker-compose.yml -f docker-compose.monitoring.yml up -d

# Check service status
docker-compose ps
```

#### 5. Verify Deployment

```bash
# Check health
curl https://localhost/api/health

# View logs
docker-compose logs -f web-dashboard
```

### Option 2: Kubernetes Deployment

#### 1. Create Namespace

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: bthl-healthcare
```

```bash
kubectl apply -f k8s/namespace.yaml
```

#### 2. Deploy with Helm

```bash
# Add Helm repository
helm repo add bthl https://charts.bthlcorp.com
helm repo update

# Install
helm install bthl-healthcare bthl/healthcare-daas \
  --namespace bthl-healthcare \
  --values values-production.yaml
```

#### 3. Configure Ingress

```yaml
# k8s/ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: bthl-healthcare-ingress
  namespace: bthl-healthcare
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  tls:
    - hosts:
        - bthl-healthcare-daas.com
      secretName: bthl-tls
  rules:
    - host: bthl-healthcare-daas.com
      http:
        paths:
          - path: /
            pathType: Prefix
            backend:
              service:
                name: bthl-dashboard
                port:
                  number: 8266
```

### Option 3: Traditional Server Deployment

#### 1. Install Dependencies

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y python3.11 python3.11-venv postgresql-16 redis nginx

# Install Python packages
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

#### 2. Configure Services

```bash
# PostgreSQL
sudo -u postgres createuser bthl_user
sudo -u postgres createdb bthl_healthcare -O bthl_user

# Configure PostgreSQL for SSL
sudo nano /etc/postgresql/16/main/postgresql.conf
# Add: ssl = on

# Redis
sudo nano /etc/redis/redis.conf
# Add: requirepass <password>

# Start services
sudo systemctl start postgresql redis nginx
sudo systemctl enable postgresql redis nginx
```

#### 3. Deploy Application

```bash
# Copy application files
sudo cp -r . /var/www/bthlcorp.com/bthl-healthcare-daas/
cd /var/www/bthlcorp.com/bthl-healthcare-daas/

# Set permissions
sudo chown -R www-data:www-data .
sudo chmod 755 scripts/*.sh

# Install as service
sudo cp systemd/bthl-healthcare-daas.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable bthl-healthcare-daas
sudo systemctl start bthl-healthcare-daas
```

## Production Deployment

### Pre-Deployment Checklist

- [ ] SSL certificates configured
- [ ] Firewall rules configured
- [ ] Backup system configured
- [ ] Monitoring configured
- [ ] Log rotation configured
- [ ] Security scanning completed
- [ ] Load testing completed
- [ ] Disaster recovery plan documented

### Production Configuration

#### 1. Update Configuration

```yaml
# db-config.yaml - Production settings
database:
  host: ${DB_HOST}
  port: 5432
  database: bthl_healthcare_prod
  pool_size: 20
  ssl:
    enabled: true
    sslmode: require

processing:
  max_workers: 8
  batch_size: 1000
  timeout: 600

web_dashboard:
  ssl_enabled: true
  debug: false
  session:
    cookie_secure: true
    cookie_httponly: true

monitoring:
  health_check_interval: 30
  alert_threshold: 3
```

#### 2. Performance Tuning

```bash
# PostgreSQL tuning
sudo nano /etc/postgresql/16/main/postgresql.conf

# Recommended settings
shared_buffers = 8GB
effective_cache_size = 24GB
maintenance_work_mem = 2GB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
work_mem = 10MB
min_wal_size = 1GB
max_wal_size = 4GB
max_worker_processes = 8
max_parallel_workers_per_gather = 4
max_parallel_workers = 8
max_parallel_maintenance_workers = 4
```

#### 3. Nginx Configuration

```nginx
# /etc/nginx/sites-available/bthl-healthcare-daas
upstream bthl_dashboard {
    least_conn;
    server 127.0.0.1:8266 weight=10 max_fails=3 fail_timeout=30s;
    server 127.0.0.1:8267 weight=10 max_fails=3 fail_timeout=30s backup;
}

server {
    listen 80;
    server_name bthl-healthcare-daas.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name bthl-healthcare-daas.com;

    ssl_certificate /etc/ssl/certs/bthl-server.crt;
    ssl_certificate_key /etc/ssl/private/bthl-server.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    ssl_stapling on;
    ssl_stapling_verify on;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header Content-Security-Policy "default-src 'self' https:; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net" always;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req zone=api burst=20 nodelay;

    location / {
        proxy_pass http://bthl_dashboard;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    location /static {
        alias /var/www/bthlcorp.com/bthl-healthcare-daas/static;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }
}
```

## SSL/TLS Configuration

### Production SSL with Let's Encrypt

```bash
# Install Certbot
sudo apt-get install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d bthl-healthcare-daas.com -d www.bthl-healthcare-daas.com

# Auto-renewal
sudo certbot renew --dry-run
```

### Update Application for SSL

```python
# bthl-daas-web-dashboard-v2.py
if __name__ == '__main__':
    ssl_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    ssl_context.load_cert_chain(
        certfile='/etc/letsencrypt/live/bthl-healthcare-daas.com/fullchain.pem',
        keyfile='/etc/letsencrypt/live/bthl-healthcare-daas.com/privkey.pem'
    )
    app.run(host='0.0.0.0', port=8266, ssl_context=ssl_context)
```

## Database Setup

### Production Database

```sql
-- Create production database
CREATE DATABASE bthl_healthcare_prod;
CREATE USER bthl_prod_user WITH ENCRYPTED PASSWORD 'strong-password';
GRANT ALL PRIVILEGES ON DATABASE bthl_healthcare_prod TO bthl_prod_user;

-- Enable extensions
\c bthl_healthcare_prod
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Create tables
\i sql/schema.sql

-- Create indexes for performance
CREATE INDEX idx_invoice_date ON bthl_healthcare_data(invoice_date);
CREATE INDEX idx_patient_id ON bthl_healthcare_data(patient_id);
CREATE INDEX idx_claim_status ON bthl_healthcare_data(claim_status);
CREATE INDEX idx_created_at ON bthl_healthcare_data(created_at);

-- Partitioning for large tables
CREATE TABLE bthl_healthcare_data_2024 PARTITION OF bthl_healthcare_data
FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');
```

### Replication Setup

```bash
# Primary server
sudo nano /etc/postgresql/16/main/postgresql.conf
# Add:
wal_level = replica
max_wal_senders = 3
wal_keep_segments = 64
hot_standby = on

# Replica server
pg_basebackup -h primary-server -D /var/lib/postgresql/16/main -U replicator -v -P -W
```

## Monitoring Setup

### 1. Deploy Monitoring Stack

```bash
docker-compose -f docker-compose.monitoring.yml up -d
```

### 2. Access Dashboards

- **Grafana**: http://localhost:3000 (admin / bthl_grafana_2024)
- **Prometheus**: http://localhost:9090
- **Alertmanager**: http://localhost:9093

### 3. Configure Alerts

```yaml
# prometheus/alerts.yml
groups:
  - name: bthl_production
    rules:
      - alert: ServiceDown
        expr: up == 0
        for: 5m
        annotations:
          summary: "Service {{ $labels.job }} is down"
```

## Security Hardening

### 1. Firewall Configuration

```bash
# UFW configuration
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw allow 8266/tcp  # Dashboard (internal only)
sudo ufw enable
```

### 2. Fail2ban Configuration

```ini
# /etc/fail2ban/jail.local
[bthl-healthcare]
enabled = true
port = https,http
filter = bthl-healthcare
logpath = /var/www/bthlcorp.com/bthl-healthcare-daas/logs/access.log
maxretry = 5
bantime = 3600
```

### 3. Security Scanning

```bash
# Run security scan
docker run --rm -v $(pwd):/app aquasec/trivy fs /app

# OWASP dependency check
dependency-check --project "BTHL Healthcare DaaS" --scan .
```

## Backup & Recovery

### Automated Backups

```bash
#!/bin/bash
# /usr/local/bin/bthl-backup.sh

BACKUP_DIR="/backup/bthl-healthcare"
DATE=$(date +%Y%m%d_%H%M%S)

# Database backup
pg_dump -h localhost -U bthl_user -d bthl_healthcare_prod | gzip > ${BACKUP_DIR}/db_${DATE}.sql.gz

# Application backup
tar -czf ${BACKUP_DIR}/app_${DATE}.tar.gz /var/www/bthlcorp.com/bthl-healthcare-daas/

# Upload to S3
aws s3 cp ${BACKUP_DIR}/db_${DATE}.sql.gz s3://bthl-backups/database/
aws s3 cp ${BACKUP_DIR}/app_${DATE}.tar.gz s3://bthl-backups/application/

# Cleanup old backups
find ${BACKUP_DIR} -name "*.gz" -mtime +30 -delete
```

### Recovery Procedure

```bash
# Restore database
gunzip < backup.sql.gz | psql -h localhost -U bthl_user -d bthl_healthcare_prod

# Restore application
tar -xzf app_backup.tar.gz -C /
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Failed

```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Check connections
psql -U bthl_user -d bthl_healthcare -c "SELECT count(*) FROM pg_stat_activity;"

# Check logs
tail -f /var/log/postgresql/postgresql-16-main.log
```

#### 2. High Memory Usage

```bash
# Check memory usage
free -h
ps aux | sort -nrk 4 | head

# Restart services
sudo systemctl restart bthl-healthcare-daas
```

#### 3. SSL Certificate Issues

```bash
# Verify certificate
openssl x509 -in /etc/ssl/certs/bthl-server.crt -text -noout

# Check certificate chain
openssl verify -CAfile bthl-ca.crt bthl-server.crt

# Test SSL connection
openssl s_client -connect localhost:443
```

### Performance Monitoring

```bash
# Database performance
psql -U bthl_user -d bthl_healthcare -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"

# Application metrics
curl https://localhost:8266/api/metrics

# System metrics
htop
iostat -x 1
```

### Log Analysis

```bash
# Application logs
tail -f /var/www/bthlcorp.com/bthl-healthcare-daas/logs/*.log

# System logs
journalctl -u bthl-healthcare-daas -f

# Nginx logs
tail -f /var/log/nginx/access.log
```

## Maintenance

### Regular Maintenance Tasks

```bash
# Weekly
- Database vacuum: vacuumdb -U bthl_user -d bthl_healthcare_prod -z
- Log rotation check
- Security updates

# Monthly
- Database reindex: reindexdb -U bthl_user -d bthl_healthcare_prod
- SSL certificate renewal check
- Backup restoration test

# Quarterly
- Performance review
- Security audit
- Capacity planning review
```

## Support

- **Documentation**: https://docs.bthl-healthcare-daas.com
- **Support Portal**: https://support.bthlcorp.com
- **Emergency Hotline**: +1-555-BTHL-911
- **Email**: support@bthlcorp.com

---

**Version**: 2.0.0  
**Last Updated**: January 2024  
**Next Review**: April 2024
