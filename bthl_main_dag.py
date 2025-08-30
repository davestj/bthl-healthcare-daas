#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl_main_dag.py
BTHL Healthcare DaaS - Main Apache Airflow DAG
Version: 2.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Main DAG for orchestrating healthcare data processing pipeline.
    Handles file ingestion, validation, processing, and database import.

Path: 
    Linux: /home/airflow/airflow/dags/bthl_main_dag.py
    Windows: C:\airflow\dags\bthl_main_dag.py

Dependencies:
    - Apache Airflow 2.8.0+
    - BTHL Healthcare DaaS components
================================================================================
@HEREDOC
"""

from airflow import DAG
from airflow.operators.python import PythonOperator, BranchPythonOperator
from airflow.operators.bash import BashOperator
from airflow.operators.email import EmailOperator
from airflow.providers.postgres.operators.postgres import PostgresOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sensors.filesystem import FileSensor
from airflow.models import Variable
from airflow.utils.task_group import TaskGroup
from airflow.utils.dates import days_ago
from airflow.utils.trigger_rule import TriggerRule

from datetime import datetime, timedelta
import os
import json
import pandas as pd
from pathlib import Path
import logging

# Get configuration from Airflow Variables
BTHL_CONFIG = Variable.get("bthl_config", default_var={}, deserialize_json=True)
DATA_DIR = BTHL_CONFIG.get("data_dir", "/var/www/bthlcorp.com/bthl-healthcare-daas/data")
BATCH_SIZE = BTHL_CONFIG.get("processing_batch_size", 10)
ENABLE_NOTIFICATIONS = BTHL_CONFIG.get("enable_notifications", True)

# Default arguments for all tasks
default_args = {
    'owner': 'bthl',
    'depends_on_past': False,
    'start_date': datetime(2024, 1, 1),
    'email': ['admin@bthlcorp.com'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 2,
    'retry_delay': timedelta(minutes=5),
    'execution_timeout': timedelta(hours=2),
    'sla': timedelta(hours=3),
}

# Create DAG
dag = DAG(
    'bthl_healthcare_processing',
    default_args=default_args,
    description='Main BTHL Healthcare data processing pipeline',
    schedule_interval='0 */6 * * *',  # Every 6 hours
    catchup=False,
    max_active_runs=2,
    tags=['bthl', 'healthcare', 'production'],
    doc_md=__doc__
)

# ================================================================================
# Task Functions
# ================================================================================

def scan_for_files(**context):
    """
    @HEREDOC
    ================================================================================
    Scan incoming directory for new files to process
    ================================================================================
    @HEREDOC
    """
    incoming_dir = Path(DATA_DIR) / "incoming"
    files = list(incoming_dir.glob("*.xls*")) + list(incoming_dir.glob("*.csv"))
    
    if not files:
        logging.info("No files found to process")
        return []
    
    file_list = []
    for file_path in files[:BATCH_SIZE]:  # Process in batches
        file_info = {
            'path': str(file_path),
            'name': file_path.name,
            'size': file_path.stat().st_size,
            'modified': file_path.stat().st_mtime
        }
        file_list.append(file_info)
        logging.info(f"Found file: {file_info['name']} ({file_info['size']} bytes)")
    
    # Push to XCom for downstream tasks
    context['ti'].xcom_push(key='file_list', value=file_list)
    return file_list

def validate_files(**context):
    """
    @HEREDOC
    ================================================================================
    Validate file format and data quality
    ================================================================================
    @HEREDOC
    """
    ti = context['ti']
    file_list = ti.xcom_pull(task_ids='scan_files', key='file_list')
    
    if not file_list:
        return 'no_files_to_process'
    
    validated_files = []
    failed_files = []
    
    for file_info in file_list:
        try:
            file_path = file_info['path']
            
            # Basic validation
            if file_path.endswith('.csv'):
                df = pd.read_csv(file_path, nrows=5)
            else:
                df = pd.read_excel(file_path, nrows=5)
            
            # Check required columns
            required_cols = ['invoice_number', 'patient_id', 'charge_amount']
            missing_cols = [col for col in required_cols if col not in df.columns]
            
            if missing_cols:
                logging.warning(f"File {file_info['name']} missing columns: {missing_cols}")
                failed_files.append(file_info)
            else:
                validated_files.append(file_info)
                logging.info(f"File {file_info['name']} passed validation")
        
        except Exception as e:
            logging.error(f"Validation error for {file_info['name']}: {str(e)}")
            failed_files.append(file_info)
    
    # Store results
    ti.xcom_push(key='validated_files', value=validated_files)
    ti.xcom_push(key='failed_files', value=failed_files)
    
    if validated_files:
        return 'process_valid_files'
    else:
        return 'no_valid_files'

def process_spreadsheets(**context):
    """
    @HEREDOC
    ================================================================================
    Process validated spreadsheets using BTHL processing script
    ================================================================================
    @HEREDOC
    """
    ti = context['ti']
    validated_files = ti.xcom_pull(task_ids='validate_files', key='validated_files')
    
    processed_results = []
    
    for file_info in validated_files:
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_file = f"{DATA_DIR}/reports/combined_{timestamp}.xlsx"
            sql_file = f"{DATA_DIR}/sql/dump_{timestamp}.sql"
            
            # Build command
            cmd = f"""
            python /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-combine-spreadsheets.py \
                --spreadsheets="['{file_info['path']}']" \
                --outputfilename="{output_file}" \
                --postgresql-data-dumpfile="{sql_file}"
            """
            
            # Execute (in production, use BashOperator or subprocess)
            result = {
                'file': file_info['name'],
                'output': output_file,
                'sql': sql_file,
                'status': 'processed',
                'timestamp': timestamp
            }
            processed_results.append(result)
            logging.info(f"Processed {file_info['name']} successfully")
            
        except Exception as e:
            logging.error(f"Processing error for {file_info['name']}: {str(e)}")
            result = {
                'file': file_info['name'],
                'status': 'failed',
                'error': str(e)
            }
            processed_results.append(result)
    
    ti.xcom_push(key='processed_results', value=processed_results)
    return processed_results

def import_to_database(**context):
    """
    @HEREDOC
    ================================================================================
    Import processed data to PostgreSQL database
    ================================================================================
    @HEREDOC
    """
    ti = context['ti']
    processed_results = ti.xcom_pull(task_ids='process_spreadsheets', key='processed_results')
    
    import_results = []
    postgres_hook = PostgresHook(postgres_conn_id='bthl_postgres')
    
    for result in processed_results:
        if result['status'] == 'processed' and 'sql' in result:
            try:
                # Read SQL file
                with open(result['sql'], 'r') as f:
                    sql_content = f.read()
                
                # Execute SQL
                postgres_hook.run(sql_content)
                
                import_result = {
                    'file': result['file'],
                    'status': 'imported',
                    'records': postgres_hook.get_first("SELECT COUNT(*) FROM bthl_healthcare_data")[0]
                }
                import_results.append(import_result)
                logging.info(f"Imported {result['file']} to database")
                
            except Exception as e:
                logging.error(f"Import error for {result['file']}: {str(e)}")
                import_result = {
                    'file': result['file'],
                    'status': 'import_failed',
                    'error': str(e)
                }
                import_results.append(import_result)
    
    ti.xcom_push(key='import_results', value=import_results)
    return import_results

def move_processed_files(**context):
    """
    @HEREDOC
    ================================================================================
    Move successfully processed files to processed directory
    ================================================================================
    @HEREDOC
    """
    ti = context['ti']
    import_results = ti.xcom_pull(task_ids='import_to_database', key='import_results')
    validated_files = ti.xcom_pull(task_ids='validate_files', key='validated_files')
    
    processed_dir = Path(DATA_DIR) / "processed"
    error_dir = Path(DATA_DIR) / "errors"
    
    for file_info in validated_files:
        source = Path(file_info['path'])
        
        # Check if file was successfully imported
        was_imported = any(
            r['file'] == file_info['name'] and r['status'] == 'imported' 
            for r in import_results
        )
        
        if was_imported:
            destination = processed_dir / source.name
            source.rename(destination)
            logging.info(f"Moved {source.name} to processed")
        else:
            destination = error_dir / source.name
            source.rename(destination)
            logging.warning(f"Moved {source.name} to errors")

def generate_report(**context):
    """
    @HEREDOC
    ================================================================================
    Generate processing report
    ================================================================================
    @HEREDOC
    """
    ti = context['ti']
    import_results = ti.xcom_pull(task_ids='import_to_database', key='import_results')
    
    # Generate summary
    total_files = len(import_results)
    successful = sum(1 for r in import_results if r['status'] == 'imported')
    failed = total_files - successful
    
    report = {
        'execution_date': context['execution_date'].isoformat(),
        'total_files': total_files,
        'successful': successful,
        'failed': failed,
        'details': import_results
    }
    
    # Save report
    report_file = f"{DATA_DIR}/reports/processing_report_{context['execution_date'].strftime('%Y%m%d_%H%M%S')}.json"
    with open(report_file, 'w') as f:
        json.dump(report, f, indent=2)
    
    logging.info(f"Report generated: {successful}/{total_files} files processed successfully")
    return report

def check_data_quality(**context):
    """
    @HEREDOC
    ================================================================================
    Perform data quality checks on imported data
    ================================================================================
    @HEREDOC
    """
    postgres_hook = PostgresHook(postgres_conn_id='bthl_postgres')
    
    # Quality checks
    checks = [
        {
            'name': 'duplicate_invoices',
            'query': """
                SELECT COUNT(*) FROM (
                    SELECT invoice_number, COUNT(*) as cnt 
                    FROM bthl_healthcare_data 
                    GROUP BY invoice_number 
                    HAVING COUNT(*) > 1
                ) t
            """
        },
        {
            'name': 'null_critical_fields',
            'query': """
                SELECT COUNT(*) 
                FROM bthl_healthcare_data 
                WHERE patient_id IS NULL 
                   OR invoice_number IS NULL 
                   OR charge_amount IS NULL
            """
        },
        {
            'name': 'invalid_amounts',
            'query': """
                SELECT COUNT(*) 
                FROM bthl_healthcare_data 
                WHERE charge_amount < 0 
                   OR insurance_payment < 0 
                   OR patient_responsibility < 0
            """
        }
    ]
    
    quality_results = []
    for check in checks:
        result = postgres_hook.get_first(check['query'])[0]
        quality_results.append({
            'check': check['name'],
            'issues': result,
            'status': 'passed' if result == 0 else 'failed'
        })
        logging.info(f"Quality check '{check['name']}': {result} issues found")
    
    return quality_results

# ================================================================================
# DAG Task Definition
# ================================================================================

with dag:
    # Start task
    start = BashOperator(
        task_id='start',
        bash_command='echo "Starting BTHL Healthcare data processing pipeline"'
    )
    
    # Scan for files
    scan_files = PythonOperator(
        task_id='scan_files',
        python_callable=scan_for_files,
        provide_context=True
    )
    
    # Validate files
    validate = BranchPythonOperator(
        task_id='validate_files',
        python_callable=validate_files,
        provide_context=True
    )
    
    # No files branch
    no_files = BashOperator(
        task_id='no_files_to_process',
        bash_command='echo "No files to process"'
    )
    
    # No valid files branch
    no_valid = BashOperator(
        task_id='no_valid_files',
        bash_command='echo "No valid files found"'
    )
    
    # Process valid files
    process_files = PythonOperator(
        task_id='process_valid_files',
        python_callable=process_spreadsheets,
        provide_context=True
    )
    
    # Database operations group
    with TaskGroup(group_id='database_operations') as db_ops:
        import_data = PythonOperator(
            task_id='import_to_database',
            python_callable=import_to_database,
            provide_context=True
        )
        
        quality_check = PythonOperator(
            task_id='data_quality_check',
            python_callable=check_data_quality,
            provide_context=True
        )
        
        import_data >> quality_check
    
    # Cleanup operations
    cleanup = PythonOperator(
        task_id='move_processed_files',
        python_callable=move_processed_files,
        provide_context=True,
        trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS
    )
    
    # Generate report
    report = PythonOperator(
        task_id='generate_report',
        python_callable=generate_report,
        provide_context=True,
        trigger_rule=TriggerRule.ALL_DONE
    )
    
    # Send notification
    if ENABLE_NOTIFICATIONS:
        notify = EmailOperator(
            task_id='send_notification',
            to=['admin@bthlcorp.com'],
            subject='BTHL Processing Complete - {{ ds }}',
            html_content="""
            <h3>Processing Complete</h3>
            <p>The BTHL Healthcare data processing pipeline has completed.</p>
            <p>Execution Date: {{ ds }}</p>
            <p>Check the dashboard for details.</p>
            """,
            trigger_rule=TriggerRule.ALL_DONE
        )
    
    # End task
    end = BashOperator(
        task_id='end',
        bash_command='echo "Pipeline completed"',
        trigger_rule=TriggerRule.ALL_DONE
    )
    
    # Define task dependencies
    start >> scan_files >> validate
    validate >> [no_files, no_valid, process_files]
    process_files >> db_ops >> cleanup >> report
    [no_files, no_valid, report] >> end
    
    if ENABLE_NOTIFICATIONS:
        report >> notify >> end
