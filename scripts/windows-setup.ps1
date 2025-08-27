# ================================================================================
# BTHL Healthcare DaaS - Windows Setup Script
# File: scripts/windows-setup.ps1
# Path: C:\bthl-healthcare-daas\scripts\windows-setup.ps1
#
# Description: Automated installation script for Windows systems
# Installs Python 3.11+, PostgreSQL 16, required packages, and configures services
# 
# Usage: 
#   Run as Administrator:
#   powershell -ExecutionPolicy Bypass -File C:\bthl-healthcare-daas\scripts\windows-setup.ps1
# ================================================================================

param(
    [string]$InstallPath = "C:\bthl-healthcare-daas",
    [switch]$SkipPython = $false,
    [switch]$SkipPostgreSQL = $false,
    [switch]$SkipService = $false
)

# Check if running as Administrator
if (-NOT ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Host "This script requires Administrator privileges. Please run as Administrator." -ForegroundColor Red
    exit 1
}

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "BTHL Healthcare DaaS - Windows Setup" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan

# Create installation directory
Write-Host "`nCreating installation directory..." -ForegroundColor Yellow
New-Item -ItemType Directory -Force -Path $InstallPath | Out-Null
Set-Location $InstallPath

# Install Chocolatey if not present
if (!(Get-Command choco -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Chocolatey package manager..." -ForegroundColor Yellow
    Set-ExecutionPolicy Bypass -Scope Process -Force
    [System.Net.ServicePointManager]::SecurityProtocol = [System.Net.ServicePointManager]::SecurityProtocol -bor 3072
    iex ((New-Object System.Net.WebClient).DownloadString('https://chocolatey.org/install.ps1'))
}

# Install Python 3.11
if (-not $SkipPython) {
    Write-Host "`nInstalling Python 3.11..." -ForegroundColor Yellow
    choco install python311 -y --force
    
    # Refresh PATH
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
    
    # Verify Python installation
    $pythonVersion = python --version 2>&1
    Write-Host "Installed: $pythonVersion" -ForegroundColor Green
    
    # Install Python packages
    Write-Host "`nInstalling Python packages..." -ForegroundColor Yellow
    python -m pip install --upgrade pip
    
    $packages = @(
        "pandas==2.1.4",
        "openpyxl==3.1.2",
        "xlrd==2.0.1",
        "xlwt==1.3.0",
        "psycopg2-binary==2.9.9",
        "pyyaml==6.0.1",
        "faker==22.0.0",
        "flask==3.0.0",
        "flask-login==0.6.3",
        "flask-sqlalchemy==3.1.1",
        "flask-cors==4.0.0",
        "werkzeug==3.0.1",
        "pywin32==306"  # For Windows service
    )
    
    foreach ($package in $packages) {
        Write-Host "Installing $package..." -ForegroundColor Gray
        python -m pip install $package
    }
}

# Install PostgreSQL
if (-not $SkipPostgreSQL) {
    Write-Host "`nInstalling PostgreSQL 16..." -ForegroundColor Yellow
    choco install postgresql16 --params '/Password:bthl_postgres_2024' -y --force
    
    # Wait for PostgreSQL to start
    Start-Sleep -Seconds 10
    
    # Configure PostgreSQL
    Write-Host "Configuring PostgreSQL..." -ForegroundColor Yellow
    
    $pgPath = "C:\Program Files\PostgreSQL\16\bin"
    $env:Path += ";$pgPath"
    
    # Create database and user
    $sqlCommands = @"
CREATE USER bthl_user WITH PASSWORD 'bthl_password';
CREATE DATABASE bthl_healthcare OWNER bthl_user;
GRANT ALL PRIVILEGES ON DATABASE bthl_healthcare TO bthl_user;
"@
    
    $sqlCommands | psql -U postgres
    
    Write-Host "PostgreSQL configured successfully" -ForegroundColor Green
    
    # Install PostgreSQL ODBC Driver
    Write-Host "`nInstalling PostgreSQL ODBC Driver..." -ForegroundColor Yellow
    choco install psqlodbc -y --force
    
    # Configure ODBC DSN
    Write-Host "Configuring ODBC Data Source..." -ForegroundColor Yellow
    
    $dsnConfig = @"
[HKEY_LOCAL_MACHINE\SOFTWARE\ODBC\ODBC.INI\BTHL_Healthcare_DSN]
"Description"="BTHL Healthcare DaaS PostgreSQL Connection"
"Driver"="PostgreSQL Unicode"
"Server"="localhost"
"Port"="5432"
"Database"="bthl_healthcare"
"Username"="bthl_user"
"Password"="bthl_password"
"SSLMode"="disable"
"@
    
    $dsnConfig | Out-File -FilePath "$env:TEMP\bthl_dsn.reg" -Encoding ASCII
    reg import "$env:TEMP\bthl_dsn.reg"
}

# Create directory structure
Write-Host "`nCreating directory structure..." -ForegroundColor Yellow
$directories = @(
    "data\incoming",
    "data\processed",
    "data\errors",
    "data\reports",
    "logs",
    "scripts",
    "sql",
    "templates",
    "archive"
)

foreach ($dir in $directories) {
    New-Item -ItemType Directory -Force -Path "$InstallPath\$dir" | Out-Null
    Write-Host "Created: $InstallPath\$dir" -ForegroundColor Gray
}

# Install Windows Service
if (-not $SkipService) {
    Write-Host "`nInstalling BTHL Healthcare DaaS Service..." -ForegroundColor Yellow
    
    # Create service wrapper script
    $serviceScript = @'
import win32serviceutil
import win32service
import win32event
import servicemanager
import socket
import os
import sys
import time
import subprocess

class BTHLHealthcareDaaSService(win32serviceutil.ServiceFramework):
    _svc_name_ = "BTHLHealthcareDaaS"
    _svc_display_name_ = "BTHL Healthcare DaaS Service"
    _svc_description_ = "BTHL Healthcare Data as a Service Processing Engine"
    
    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.hWaitStop = win32event.CreateEvent(None, 0, 0, None)
        socket.setdefaulttimeout(60)
        self.is_running = True
    
    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        win32event.SetEvent(self.hWaitStop)
        self.is_running = False
    
    def SvcDoRun(self):
        servicemanager.LogMsg(servicemanager.EVENTLOG_INFORMATION_TYPE,
                              servicemanager.PYS_SERVICE_STARTED,
                              (self._svc_name_, ''))
        self.main()
    
    def main(self):
        # Main service loop
        script_path = r"C:\bthl-healthcare-daas\bthl-daas-monitor.py"
        while self.is_running:
            if os.path.exists(script_path):
                subprocess.call([sys.executable, script_path])
            time.sleep(60)  # Check every minute

if __name__ == '__main__':
    win32serviceutil.HandleCommandLine(BTHLHealthcareDaaSService)
'@
    
    $serviceScript | Out-File -FilePath "$InstallPath\bthl-daas-service.py" -Encoding UTF8
    
    # Install the service
    python "$InstallPath\bthl-daas-service.py" install
    Write-Host "Service installed successfully" -ForegroundColor Green
}

# Create sample configuration
Write-Host "`nCreating configuration file..." -ForegroundColor Yellow
if (-not (Test-Path "$InstallPath\db-config.yaml")) {
    Copy-Item "$PSScriptRoot\..\db-config.yaml" "$InstallPath\db-config.yaml"
}

# Generate sample data
Write-Host "`nGenerating sample data..." -ForegroundColor Yellow
python "$InstallPath\bthl-daas-generate-sample-spreadsheets.py" --output-dir="$InstallPath\data\incoming"

Write-Host "`n================================================" -ForegroundColor Green
Write-Host "Installation Complete!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Green
Write-Host "`nNext Steps:" -ForegroundColor Cyan
Write-Host "1. Review configuration: $InstallPath\db-config.yaml" -ForegroundColor White
Write-Host "2. Start the service: net start BTHLHealthcareDaaS" -ForegroundColor White
Write-Host "3. Access web dashboard: http://localhost:8266" -ForegroundColor White
Write-Host "   Default credentials: admin / bthl_admin_2024" -ForegroundColor White
Write-Host "`nTest the system:" -ForegroundColor Cyan
Write-Host "python $InstallPath\bthl-daas-combine-spreadsheets.py --spreadsheets=`"['$InstallPath\data\incoming\*.xlsx']`" --outputfilename=`"$InstallPath\data\reports\combined.xlsx`"" -ForegroundColor White

# ================================================================================
# End of Windows Setup Script
# ================================================================================
