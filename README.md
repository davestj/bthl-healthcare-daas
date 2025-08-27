# BTHL Healthcare DaaS

## Overview

BTHL Healthcare DaaS (Data as a Service) is a comprehensive healthcare data processing system designed to automate the ingestion, processing, and analysis of healthcare invoice spreadsheets. The system combines multiple Excel/CSV files, imports data into PostgreSQL, and provides a modern web dashboard for monitoring and management.

## Features

- **Automated Data Ingestion**: Monitor directories for new spreadsheet files
- **Multi-format Support**: Process Excel (xlsx, xls) and CSV files
- **Database Integration**: Automatic PostgreSQL schema generation and data import
- **Web Dashboard**: Modern, responsive admin interface on port 8266
- **Service Management**: Runs as Windows Service or Linux systemd service
- **Apache Airflow Compatible**: DAG-ready configuration for workflow orchestration
- **Enterprise-grade**: Production-ready with logging, error handling, and monitoring

## System Requirements

### Windows
- Windows 11 (Family, Pro, Enterprise)
- Administrator privileges
- 4GB RAM minimum
- 10GB free disk space

### Linux
- Debian 12/13 or Ubuntu 22.04/24.04 LTS
- Root/sudo access
- 4GB RAM minimum
- 10GB free disk space

## Quick Start

### Windows Installation

```powershell
# Run as Administrator
powershell -ExecutionPolicy Bypass -File C:\bthl-healthcare-daas\scripts\windows-setup.ps1

# Start the service
net start BTHLHealthcareDaaS

# Access web dashboard
# http://localhost:8266
```

### Linux Installation

```bash
# Run as root or with sudo
sudo bash /var/www/bthlcorp.com/bthl-healthcare-daas/scripts/linux-setup.sh

# Start the service
sudo systemctl start bthl-healthcare-daas

# Start web dashboard
./start-web-dashboard.sh
```

### Default Credentials
- **Web Dashboard**: admin / bthl_admin_2024
- **PostgreSQL**: bthl_user / bthl_password

## Architecture

```
bthl-healthcare-daas/
├── data/
│   ├── incoming/       # Monitor for new files
│   ├── processed/      # Completed files
│   ├── errors/         # Failed processing
│   └── reports/        # Generated reports
├── scripts/
│   ├── windows-setup.ps1
│   └── linux-setup.sh
├── sql/                # SQL schemas
├── templates/          # Data templates
├── logs/               # Application logs
└── db-config.yaml      # Main configuration
```

## Core Components

### 1. Spreadsheet Combiner
```bash
# Windows
C:\bthl-healthcare-daas\bthl-daas-combine-spreadsheets.py \
  --spreadsheets="['file1.xls','file2.xls']" \
  --outputfilename="output.xls" \
  --postgresql-data-dumpfile="dump.sql"

# Linux  
./bthl-daas-combine-spreadsheets.py \
  --spreadsheets="['file1.xls','file2.xls']" \
  --outputfilename="output.xls"
```

### 2. PostgreSQL Importer
```bash
# Windows
C:\bthl-healthcare-daas\bthl-daas-import-spreadsheets2postgres.py \
  --sql-file="C:\data\dump.sql"

# Linux
./bthl-daas-import-spreadsheets2postgres.py \
  --sql-file="/var/data/dump.sql"
```

### 3. Sample Data Generator
```bash
# Generate 7 sample spreadsheets with 13 rows each
./bthl-daas-generate-sample-spreadsheets.py \
  --output-dir="./data/incoming" \
  --num-files=7 \
  --rows-per-file=13
```

### 4. Web Dashboard
- **URL**: http://localhost:8266
- **Features**: Service control, real-time monitoring, statistics, activity logs
- **Technology**: Flask, Bootstrap 5, responsive design

## Configuration

Edit `db-config.yaml` to customize:

- Database connections
- Processing parameters  
- Service settings
- Apache Airflow DAG configuration
- Web dashboard authentication
- Logging levels

## PostgreSQL Setup

### Windows ODBC Driver Setup

1. Install PostgreSQL ODBC driver via Chocolatey:
```powershell
choco install psqlodbc -y
```

2. Configure DSN in ODBC Data Source Administrator:
- System DSN: BTHL_Healthcare_DSN
- Driver: PostgreSQL Unicode
- Server: localhost
- Database: bthl_healthcare

### Linux ODBC Setup

1. Install ODBC driver:
```bash
sudo apt-get install odbc-postgresql
```

2. Configure `/etc/odbc.ini` (automatically done by setup script)

## Service Management

### Windows Service

```powershell
# Start service
net start BTHLHealthcareDaaS

# Stop service
net stop BTHLHealthcareDaaS

# Check status
sc query BTHLHealthcareDaaS
```

### Linux systemd Service

```bash
# Start service
sudo systemctl start bthl-healthcare-daas

# Stop service
sudo systemctl stop bthl-healthcare-daas

# Status
sudo systemctl status bthl-healthcare-daas

# View logs
journalctl -u bthl-healthcare-daas -f
```

## API Endpoints

The web dashboard provides REST API endpoints:

- `GET /api/stats` - System statistics
- `POST /api/toggle-service` - Start/stop services
- `GET /api/recent-activity` - Recent processing activity

## Data Schema

Healthcare invoice spreadsheets include:

- Invoice details (number, date)
- Patient information (ID, name, DOB, contact)
- Insurance details (plan, member ID, group)
- Provider information (name, NPI)
- Procedure details (codes, descriptions)
- Financial data (charges, payments, responsibility)
- Claim status and authorization

## Troubleshooting

### Common Issues

1. **PostgreSQL Connection Failed**
   - Verify PostgreSQL is running
   - Check credentials in db-config.yaml
   - Ensure database exists: `psql -U bthl_user -d bthl_healthcare`

2. **Web Dashboard Won't Start**
   - Check port 8266 is available
   - Verify Python packages installed
   - Check logs in ./logs/

3. **Files Not Processing**
   - Verify service is running
   - Check data/incoming directory permissions
   - Review logs for errors

### Log Locations

- **Windows**: `C:\bthl-healthcare-daas\logs\`
- **Linux**: `/var/www/bthlcorp.com/bthl-healthcare-daas/logs/`

## Development

### Running Tests
```bash
python -m pytest tests/
```

### Contributing
See CONTRIBUTING.md for guidelines.

## Security Considerations

1. **Change default passwords** immediately in production
2. **Enable SSL/TLS** for PostgreSQL connections
3. **Configure firewall** to restrict dashboard access
4. **Implement RBAC** for multi-user environments
5. **Enable audit logging** for compliance

## Performance Tuning

Adjust in `db-config.yaml`:

- `batch_size`: Records per transaction (default: 1000)
- `max_workers`: Parallel processing threads (default: 4)
- `chunk_size`: Memory management (default: 10000)

## Apache Airflow Integration

Enable in configuration:
```yaml
airflow:
  enabled: true
  dag_id: "bthl_healthcare_daas"
  schedule_interval: "0 */6 * * *"
```

## Support

- **Documentation**: This README
- **Configuration**: db-config.yaml
- **Logs**: Check application logs for detailed errors
- **Web Dashboard**: http://localhost:8266

## License

MIT License - See LICENSE.md

## Version

1.0.0 - Initial Release

---

**BTHL - Beyond The Horizon Labs**  
*Healthcare Data as a Service*
