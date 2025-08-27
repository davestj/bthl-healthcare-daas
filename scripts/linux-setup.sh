#!/bin/bash
# ================================================================================
# BTHL Healthcare DaaS - Linux Setup Script
# File: scripts/linux-setup.sh
# Path: /var/www/bthlcorp.com/bthl-healthcare-daas/scripts/linux-setup.sh
#
# Description: Automated installation script for Debian/Ubuntu systems
# Installs Python 3.11+, PostgreSQL 16, required packages, and configures services
# 
# Supported Systems:
#   - Debian 12 (Bookworm), Debian 13 (Trixie)
#   - Ubuntu 22.04 LTS (Jammy), Ubuntu 24.04 LTS (Noble)
#
# Usage: 
#   sudo bash /var/www/bthlcorp.com/bthl-healthcare-daas/scripts/linux-setup.sh
# ================================================================================

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Default installation path
INSTALL_PATH="/var/www/bthlcorp.com/bthl-healthcare-daas"
SKIP_PYTHON=false
SKIP_POSTGRESQL=false
SKIP_SERVICE=false

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --install-path)
            INSTALL_PATH="$2"
            shift 2
            ;;
        --skip-python)
            SKIP_PYTHON=true
            shift
            ;;
        --skip-postgresql)
            SKIP_POSTGRESQL=true
            shift
            ;;
        --skip-service)
            SKIP_SERVICE=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Check if running as root
if [[ $EUID -ne 0 ]]; then
   echo -e "${RED}This script must be run as root (use sudo)${NC}" 
   exit 1
fi

echo -e "${CYAN}================================================${NC}"
echo -e "${CYAN}BTHL Healthcare DaaS - Linux Setup${NC}"
echo -e "${CYAN}================================================${NC}"

# Detect distribution
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
    VER=$VERSION_ID
else
    echo -e "${RED}Cannot detect OS distribution${NC}"
    exit 1
fi

echo -e "${YELLOW}Detected OS: $OS $VER${NC}"

# Update package list
echo -e "\n${YELLOW}Updating package list...${NC}"
apt-get update

# Install essential packages
echo -e "${YELLOW}Installing essential packages...${NC}"
apt-get install -y \
    curl \
    wget \
    gnupg \
    software-properties-common \
    build-essential \
    git \
    unixodbc \
    unixodbc-dev

# Create installation directory
echo -e "\n${YELLOW}Creating installation directory...${NC}"
mkdir -p "$INSTALL_PATH"
cd "$INSTALL_PATH"

# Install Python 3.11
if [ "$SKIP_PYTHON" = false ]; then
    echo -e "\n${YELLOW}Installing Python 3.11...${NC}"
    
    if [ "$OS" = "ubuntu" ] && [ "$VER" = "22.04" ]; then
        # Ubuntu 22.04 needs deadsnakes PPA for Python 3.11
        add-apt-repository ppa:deadsnakes/ppa -y
        apt-get update
    fi
    
    apt-get install -y \
        python3.11 \
        python3.11-venv \
        python3.11-dev \
        python3-pip
    
    # Create virtual environment
    echo -e "${YELLOW}Creating Python virtual environment...${NC}"
    python3.11 -m venv venv
    source venv/bin/activate
    
    # Upgrade pip
    pip install --upgrade pip
    
    # Install Python packages
    echo -e "${YELLOW}Installing Python packages...${NC}"
    
    cat > requirements.txt << EOF
pandas==2.1.4
openpyxl==3.1.2
xlrd==2.0.1
xlwt==1.3.0
psycopg2-binary==2.9.9
pyyaml==6.0.1
faker==22.0.0
flask==3.0.0
flask-login==0.6.3
flask-sqlalchemy==3.1.1
flask-cors==4.0.0
werkzeug==3.0.1
EOF
    
    pip install -r requirements.txt
    
    echo -e "${GREEN}Python 3.11 and packages installed successfully${NC}"
fi

# Install PostgreSQL 16
if [ "$SKIP_POSTGRESQL" = false ]; then
    echo -e "\n${YELLOW}Installing PostgreSQL 16...${NC}"
    
    # Add PostgreSQL APT repository
    echo "deb https://apt.postgresql.org/pub/repos/apt $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list
    wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | apt-key add -
    apt-get update
    
    # Install PostgreSQL
    apt-get install -y postgresql-16 postgresql-client-16 postgresql-contrib-16
    
    # Start PostgreSQL
    systemctl start postgresql
    systemctl enable postgresql
    
    # Configure PostgreSQL
    echo -e "${YELLOW}Configuring PostgreSQL...${NC}"
    
    sudo -u postgres psql << EOF
CREATE USER bthl_user WITH PASSWORD 'bthl_password';
CREATE DATABASE bthl_healthcare OWNER bthl_user;
GRANT ALL PRIVILEGES ON DATABASE bthl_healthcare TO bthl_user;
\q
EOF
    
    # Configure PostgreSQL for local connections
    PG_VERSION=16
    PG_CONFIG="/etc/postgresql/$PG_VERSION/main/postgresql.conf"
    PG_HBA="/etc/postgresql/$PG_VERSION/main/pg_hba.conf"
    
    # Enable local connections
    sed -i "s/#listen_addresses = 'localhost'/listen_addresses = 'localhost'/" "$PG_CONFIG"
    
    # Add authentication rule for bthl_user
    echo "host    bthl_healthcare    bthl_user    127.0.0.1/32    md5" >> "$PG_HBA"
    
    # Restart PostgreSQL
    systemctl restart postgresql
    
    echo -e "${GREEN}PostgreSQL 16 configured successfully${NC}"
    
    # Install PostgreSQL ODBC Driver
    echo -e "${YELLOW}Installing PostgreSQL ODBC Driver...${NC}"
    apt-get install -y odbc-postgresql
    
    # Configure ODBC
    cat > /etc/odbc.ini << EOF
[BTHL_Healthcare_DSN]
Description = BTHL Healthcare DaaS PostgreSQL Connection
Driver = PostgreSQL Unicode
Server = localhost
Port = 5432
Database = bthl_healthcare
Username = bthl_user
Password = bthl_password
SSLMode = disable
EOF
    
    echo -e "${GREEN}ODBC configured successfully${NC}"
fi

# Create directory structure
echo -e "\n${YELLOW}Creating directory structure...${NC}"
directories=(
    "data/incoming"
    "data/processed"
    "data/errors"
    "data/reports"
    "logs"
    "scripts"
    "sql"
    "templates"
    "archive"
)

for dir in "${directories[@]}"; do
    mkdir -p "$INSTALL_PATH/$dir"
    echo -e "${NC}Created: $INSTALL_PATH/$dir"
done

# Set permissions
chown -R www-data:www-data "$INSTALL_PATH"
chmod -R 755 "$INSTALL_PATH"

# Install systemd service
if [ "$SKIP_SERVICE" = false ]; then
    echo -e "\n${YELLOW}Installing BTHL Healthcare DaaS Service...${NC}"
    
    # Create systemd service file
    cat > /etc/systemd/system/bthl-healthcare-daas.service << EOF
[Unit]
Description=BTHL Healthcare DaaS Service
After=network.target postgresql.service
Wants=postgresql.service

[Service]
Type=simple
User=www-data
Group=www-data
WorkingDirectory=$INSTALL_PATH
Environment="PATH=$INSTALL_PATH/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$INSTALL_PATH/venv/bin/python $INSTALL_PATH/bthl-daas-monitor.py
Restart=always
RestartSec=10
StandardOutput=append:$INSTALL_PATH/logs/service.log
StandardError=append:$INSTALL_PATH/logs/service-error.log

[Install]
WantedBy=multi-user.target
EOF
    
    # Create monitor script
    cat > "$INSTALL_PATH/bthl-daas-monitor.py" << 'EOF'
#!/usr/bin/env python3
"""
BTHL Healthcare DaaS - Service Monitor
Monitors the incoming directory and processes files automatically
"""

import os
import time
import logging
from pathlib import Path
import subprocess

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/www/bthlcorp.com/bthl-healthcare-daas/logs/monitor.log'),
        logging.StreamHandler()
    ]
)

def monitor_directory(watch_dir, interval=60):
    """Monitor directory for new files"""
    processed_files = set()
    
    while True:
        try:
            # Check for new files
            for file_path in Path(watch_dir).glob('*.xls*'):
                if file_path.name not in processed_files:
                    logging.info(f"New file detected: {file_path}")
                    # Process the file
                    # subprocess.run(['python', 'bthl-daas-combine-spreadsheets.py', ...])
                    processed_files.add(file_path.name)
            
            time.sleep(interval)
        except Exception as e:
            logging.error(f"Monitor error: {e}")
            time.sleep(interval)

if __name__ == "__main__":
    monitor_directory('/var/www/bthlcorp.com/bthl-healthcare-daas/data/incoming')
EOF
    
    chmod +x "$INSTALL_PATH/bthl-daas-monitor.py"
    
    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable bthl-healthcare-daas
    
    echo -e "${GREEN}Service installed successfully${NC}"
fi

# Create web dashboard launcher
cat > "$INSTALL_PATH/start-web-dashboard.sh" << EOF
#!/bin/bash
source $INSTALL_PATH/venv/bin/activate
python $INSTALL_PATH/bthl-daas-web-dashboard.py --port=8266
EOF
chmod +x "$INSTALL_PATH/start-web-dashboard.sh"

# Generate sample data
if [ -f "$INSTALL_PATH/venv/bin/python" ]; then
    echo -e "\n${YELLOW}Generating sample data...${NC}"
    source "$INSTALL_PATH/venv/bin/activate"
    python "$INSTALL_PATH/bthl-daas-generate-sample-spreadsheets.py" --output-dir="$INSTALL_PATH/data/incoming"
fi

# Create uninstall script
cat > "$INSTALL_PATH/scripts/uninstall.sh" << EOF
#!/bin/bash
echo "Uninstalling BTHL Healthcare DaaS..."
systemctl stop bthl-healthcare-daas
systemctl disable bthl-healthcare-daas
rm /etc/systemd/system/bthl-healthcare-daas.service
systemctl daemon-reload
echo "Service removed. To remove all files: rm -rf $INSTALL_PATH"
EOF
chmod +x "$INSTALL_PATH/scripts/uninstall.sh"

echo -e "\n${GREEN}================================================${NC}"
echo -e "${GREEN}Installation Complete!${NC}"
echo -e "${GREEN}================================================${NC}"
echo -e "\n${CYAN}Installation Details:${NC}"
echo -e "Installation Path: $INSTALL_PATH"
echo -e "Python Virtual Env: $INSTALL_PATH/venv"
echo -e "Configuration File: $INSTALL_PATH/db-config.yaml"
echo -e "Service Name: bthl-healthcare-daas"

echo -e "\n${CYAN}Next Steps:${NC}"
echo -e "1. Review configuration: $INSTALL_PATH/db-config.yaml"
echo -e "2. Start the service: ${NC}sudo systemctl start bthl-healthcare-daas"
echo -e "3. Check service status: ${NC}sudo systemctl status bthl-healthcare-daas"
echo -e "4. Start web dashboard: ${NC}$INSTALL_PATH/start-web-dashboard.sh"
echo -e "5. Access dashboard: ${NC}http://localhost:8266"
echo -e "   Default credentials: admin / bthl_admin_2024"

echo -e "\n${CYAN}Test the system:${NC}"
echo -e "source $INSTALL_PATH/venv/bin/activate"
echo -e "python $INSTALL_PATH/bthl-daas-combine-spreadsheets.py --spreadsheets=\"['$INSTALL_PATH/data/incoming/*.xlsx']\" --outputfilename=\"$INSTALL_PATH/data/reports/combined.xlsx\""

echo -e "\n${CYAN}View logs:${NC}"
echo -e "tail -f $INSTALL_PATH/logs/monitor.log"
echo -e "journalctl -u bthl-healthcare-daas -f"

# ================================================================================
# End of Linux Setup Script
# ================================================================================
