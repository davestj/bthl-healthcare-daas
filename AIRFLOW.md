# Apache Airflow Integration - BTHL Healthcare DaaS

## Table of Contents
1. [What is Apache Airflow?](#what-is-apache-airflow)
2. [Installation Guide](#installation-guide)
3. [Understanding DAGs](#understanding-dags)
4. [BTHL Healthcare Data Flow](#bthl-healthcare-data-flow)
5. [Configuration](#configuration)
6. [Creating Your First DAG](#creating-your-first-dag)
7. [Web UI Guide](#web-ui-guide)
8. [Monitoring & Troubleshooting](#monitoring--troubleshooting)

## What is Apache Airflow?

Apache Airflow is an open-source workflow orchestration platform that helps you programmatically author, schedule, and monitor data pipelines. Think of it as a sophisticated scheduler that ensures your data processing tasks run in the right order, at the right time, with proper error handling.

### Key Concepts for Beginners

- **DAG (Directed Acyclic Graph)**: A collection of tasks organized to reflect their relationships and dependencies. It's like a recipe that tells Airflow what to do and in what order.
- **Task**: A single unit of work (e.g., "process spreadsheet", "import to database")
- **Operator**: A template for a specific type of task (e.g., PythonOperator runs Python code)
- **Scheduler**: The component that triggers tasks when their dependencies are met
- **Executor**: The component that actually runs the tasks
- **Web UI**: Visual interface to monitor and manage your workflows

### Why Use Airflow for BTHL Healthcare DaaS?

- **Reliability**: Automatic retries, error handling, and monitoring
- **Scalability**: Process thousands of files in parallel
- **Visibility**: See exactly what's happening with your data
- **Flexibility**: Easy to add new data sources and processing steps
- **Compliance**: Built-in audit logging for healthcare regulations

## Installation Guide

### Linux Installation (Debian 12/13, Ubuntu 24)

#### Step 1: System Preparation

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Python 3.11 and dependencies
sudo apt install -y python3.11 python3.11-venv python3.11-dev \
    build-essential libssl-dev libffi-dev libpq-dev \
    postgresql redis-server

# Create dedicated user for Airflow
sudo useradd -m -s /bin/bash airflow
sudo usermod -aG sudo airflow
```

#### Step 2: Install Airflow

```bash
# Switch to airflow user
sudo su - airflow

# Set Airflow home
export AIRFLOW_HOME=/home/airflow/airflow
echo 'export AIRFLOW_HOME=/home/airflow/airflow' >> ~/.bashrc
source ~/.bashrc

# Create virtual environment
python3.11 -m venv airflow_env
source airflow_env/bin/activate

# Install Airflow with extras for BTHL
AIRFLOW_VERSION=2.8.0
PYTHON_VERSION="$(python --version | cut -d " " -f 2 | cut -d "." -f 1-2)"
CONSTRAINT_URL="https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"

pip install --upgrade pip
pip install "apache-airflow[postgres,redis,celery]==${AIRFLOW_VERSION}" --constraint "${CONSTRAINT_URL}"
pip install pandas openpyxl psycopg2-binary redis

# Initialize database
airflow db init

# Create admin user
airflow users create \
    --username admin \
    --firstname BTHL \
    --lastname Admin \
    --role Admin \
    --email admin@bthlcorp.com \
    --password bthl_airflow_2024
```

#### Step 3: Configure PostgreSQL for Airflow

```bash
# Create Airflow database
sudo -u postgres psql << EOF
CREATE DATABASE airflow_db;
CREATE USER airflow_user WITH PASSWORD 'airflow_pass_2024';
GRANT ALL PRIVILEGES ON DATABASE airflow_db TO airflow_user;
EOF

# Update Airflow configuration
nano $AIRFLOW_HOME/airflow.cfg

# Change these settings:
# sql_alchemy_conn = postgresql+psycopg2://airflow_user:airflow_pass_2024@localhost/airflow_db
# executor = CeleryExecutor
# broker_url = redis://localhost:6379/0
# result_backend = db+postgresql://airflow_user:airflow_pass_2024@localhost/airflow_db
```

#### Step 4: Create Systemd Services

```bash
# Create webserver service
sudo nano /etc/systemd/system/airflow-webserver.service
```

```ini
[Unit]
Description=Airflow Webserver
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=airflow
Group=airflow
Environment="AIRFLOW_HOME=/home/airflow/airflow"
ExecStart=/home/airflow/airflow_env/bin/airflow webserver --port 8080
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Create scheduler service
sudo nano /etc/systemd/system/airflow-scheduler.service
```

```ini
[Unit]
Description=Airflow Scheduler
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=airflow
Group=airflow
Environment="AIRFLOW_HOME=/home/airflow/airflow"
ExecStart=/home/airflow/airflow_env/bin/airflow scheduler
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Create worker service
sudo nano /etc/systemd/system/airflow-worker.service
```

```ini
[Unit]
Description=Airflow Worker
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=airflow
Group=airflow
Environment="AIRFLOW_HOME=/home/airflow/airflow"
ExecStart=/home/airflow/airflow_env/bin/airflow celery worker
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start services
sudo systemctl daemon-reload
sudo systemctl enable --now airflow-webserver airflow-scheduler airflow-worker
sudo systemctl status airflow-*
```

### Windows Installation

#### Step 1: Install WSL2 (Recommended)

```powershell
# Run as Administrator
wsl --install
wsl --set-default-version 2
wsl --install -d Ubuntu-22.04

# Restart computer, then continue in WSL2 Ubuntu
```

#### Step 2: Install in WSL2

Follow the Linux installation steps above within WSL2.

#### Alternative: Native Windows Installation

```powershell
# Install Python 3.11
choco install python311 -y

# Set environment variable
$env:AIRFLOW_HOME = "C:\airflow"
[Environment]::SetEnvironmentVariable("AIRFLOW_HOME", "C:\airflow", "User")

# Create virtual environment
python -m venv C:\airflow\airflow_env
C:\airflow\airflow_env\Scripts\activate

# Install Airflow (limited functionality on Windows)
pip install apache-airflow==2.8.0
pip install pandas openpyxl psycopg2-binary

# Initialize database (SQLite only on Windows)
airflow db init

# Create user
airflow users create --username admin --firstname BTHL --lastname Admin --role Admin --email admin@bthlcorp.com

# Start services (run in separate terminals)
airflow webserver --port 8080
airflow scheduler
```

**Note**: Native Windows has limitations. WSL2 is strongly recommended for production use.

## Understanding DAGs

### What is a DAG?

A DAG defines your data pipeline as code. Each node is a task, and edges show dependencies.

```
[Scan Files] → [Validate Data] → [Process Spreadsheet] → [Import to DB] → [Send Report]
```

### BTHL Healthcare DAG Structure

```python
# Example: Healthcare invoice processing pipeline
from airflow import DAG
from datetime import datetime, timedelta

default_args = {
    'owner': 'bthl',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email': ['admin@bthlcorp.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5)
}

dag = DAG(
    'bthl_healthcare_invoice_processing',
    default_args=default_args,
    description='Process healthcare invoices',
    schedule_interval='0 */6 * * *',  # Every 6 hours
    catchup=False
)

# Tasks defined here...
```

## BTHL Healthcare Data Flow

### Current Data Pipeline

1. **File Ingestion**: Monitor directories for new spreadsheets
2. **Validation**: Check data format and compliance
3. **Processing**: Combine and transform data
4. **Database Import**: Load into PostgreSQL
5. **Reporting**: Generate analytics and reports
6. **Notification**: Alert on completion/errors

### Future-Proof Architecture

The system supports adding:
- HL7/FHIR message processing
- API data ingestion
- Real-time streaming data
- Machine learning pipelines
- External system integrations

## Configuration

### Connect Airflow to BTHL Systems

```bash
# Create connections in Airflow
airflow connections add 'bthl_postgres' \
    --conn-type 'postgres' \
    --conn-host 'localhost' \
    --conn-schema 'bthl_healthcare' \
    --conn-login 'bthl_user' \
    --conn-password 'bthl_password' \
    --conn-port 5432

airflow connections add 'bthl_redis' \
    --conn-type 'redis' \
    --conn-host 'localhost' \
    --conn-port 6379

# Create variables
airflow variables set bthl_config --json '{
    "data_dir": "/var/www/bthlcorp.com/bthl-healthcare-daas/data",
    "processing_batch_size": 10,
    "enable_notifications": true
}'
```

### Directory Structure

```bash
$AIRFLOW_HOME/
├── dags/
│   ├── bthl_main_dag.py           # Main processing DAG
│   ├── bthl_validation_dag.py     # Data validation DAG
│   ├── bthl_reporting_dag.py      # Reporting DAG
│   └── bthl_dag_factory.py        # DAG generator utility
├── plugins/
│   └── bthl_operators/
│       ├── __init__.py
│       ├── spreadsheet_operator.py
│       └── validation_operator.py
└── logs/
```

## Creating Your First DAG

### Step 1: Create DAG File

```bash
nano $AIRFLOW_HOME/dags/bthl_simple_dag.py
```

```python
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

def process_file(**context):
    """Process a healthcare data file"""
    print(f"Processing file at {datetime.now()}")
    # Your processing logic here
    return "Success"

default_args = {
    'owner': 'bthl',
    'start_date': datetime(2024, 1, 1),
    'retries': 1
}

dag = DAG(
    'bthl_simple_processing',
    default_args=default_args,
    description='Simple BTHL processing DAG',
    schedule_interval=timedelta(hours=1),
    catchup=False
)

process_task = PythonOperator(
    task_id='process_healthcare_file',
    python_callable=process_file,
    dag=dag
)
```

### Step 2: Verify DAG

```bash
# Check for errors
airflow dags test bthl_simple_processing

# List all DAGs
airflow dags list

# Trigger manually
airflow dags trigger bthl_simple_processing
```

## Web UI Guide

### Access Airflow UI

1. Open browser: http://localhost:8080
2. Login: admin / bthl_airflow_2024

### Key Features

#### DAGs View
- **Toggle ON/OFF**: Enable/disable DAG execution
- **Refresh**: Update DAG from file
- **Trigger**: Manual execution
- **Graph View**: Visual pipeline representation

#### Task Management
- Click any task to:
  - View logs
  - Mark success/failed
  - Clear for retry
  - View task instance details

#### Monitoring
- **Gantt Chart**: Task timeline visualization
- **Tree View**: Historical runs
- **Calendar View**: Scheduled runs
- **Task Duration**: Performance metrics

### Best Practices

1. **Always test locally**: `airflow dags test <dag_id>`
2. **Use pools** for resource management
3. **Set proper retries** and timeouts
4. **Monitor task duration** trends
5. **Clean up old logs** regularly

## Monitoring & Troubleshooting

### Common Issues

#### DAG Not Appearing
```bash
# Check for syntax errors
python $AIRFLOW_HOME/dags/your_dag.py

# Check Airflow can find it
airflow dags list-import-errors
```

#### Task Stuck in Running
```bash
# Check worker logs
journalctl -u airflow-worker -f

# Clear task state
airflow tasks clear <dag_id> -t <task_id>
```

#### Database Connection Issues
```bash
# Test connection
airflow connections test bthl_postgres

# Check configuration
airflow config get-value database sql_alchemy_conn
```

### Performance Tuning

```bash
# Edit airflow.cfg
nano $AIRFLOW_HOME/airflow.cfg

# Key settings:
parallelism = 32                    # Total task instances
dag_concurrency = 16                # Per-DAG limit
max_active_runs_per_dag = 2         # Concurrent DAG runs
worker_concurrency = 16              # Celery worker threads
```

### Monitoring Commands

```bash
# DAG statistics
airflow dags show <dag_id>

# Task instances
airflow tasks list <dag_id>

# Recent runs
airflow dags list-runs -d <dag_id>

# Worker status
airflow celery inspect active
```

## Integration with BTHL Dashboard

The BTHL web dashboard includes Airflow integration:

1. **DAG Management**: Create/edit DAGs from UI
2. **Status Monitoring**: Real-time pipeline status
3. **Trigger Workflows**: Manual execution
4. **View Logs**: Integrated log viewer

Access at: https://localhost:8266/airflow

## Quick Reference

### Essential Commands

```bash
# Service management
systemctl start/stop/restart airflow-scheduler
systemctl status airflow-*

# DAG operations
airflow dags pause/unpause <dag_id>
airflow dags trigger <dag_id>
airflow dags backfill <dag_id> -s 2024-01-01 -e 2024-01-31

# Maintenance
airflow db clean -y --clean-before-timestamp '2024-01-01'
airflow dags reserialize

# Testing
airflow tasks test <dag_id> <task_id> 2024-01-15
airflow dags test <dag_id> 2024-01-15
```

### Useful SQL Queries

```sql
-- Check running tasks
SELECT * FROM task_instance WHERE state = 'running';

-- Failed tasks last 24h
SELECT * FROM task_instance 
WHERE state = 'failed' 
AND start_date > NOW() - INTERVAL '24 hours';

-- DAG run history
SELECT dag_id, execution_date, state, end_date 
FROM dag_run 
ORDER BY execution_date DESC 
LIMIT 20;
```

## Next Steps

1. Review example DAGs in `/dags/examples/`
2. Use the DAG generator utility
3. Set up email notifications
4. Configure Slack alerts
5. Implement custom operators

## Support

- **Airflow Documentation**: https://airflow.apache.org/docs/
- **BTHL Support**: support@bthlcorp.com
- **Community Forum**: https://forum.bthlcorp.com/airflow

---

**Version**: 1.0.0  
**Updated**: January 2024
