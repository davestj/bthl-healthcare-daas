#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl_custom_operators.py
BTHL Healthcare DaaS - Custom Apache Airflow Operators
Version: 2.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Custom operators specifically designed for BTHL Healthcare DaaS workflows.
    These operators provide specialized functionality for healthcare data processing.

Path: 
    Linux: /home/airflow/airflow/plugins/bthl_operators/bthl_custom_operators.py
    Windows: C:\airflow\plugins\bthl_operators\bthl_custom_operators.py

Dependencies:
    - Apache Airflow 2.8.0+
    - pandas, psycopg2, redis
================================================================================
@HEREDOC
"""

from airflow.models import BaseOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.utils.decorators import apply_defaults
from airflow.exceptions import AirflowException
from typing import Any, Dict, List, Optional, Union
import pandas as pd
import json
import os
import subprocess
import redis
from datetime import datetime
from pathlib import Path
import logging

class BTHLSpreadsheetOperator(BaseOperator):
    """
    @HEREDOC
    ================================================================================
    BTHLSpreadsheetOperator
    
    Custom operator for processing healthcare spreadsheets using BTHL tools.
    Combines multiple spreadsheets and generates PostgreSQL dumps.
    ================================================================================
    @HEREDOC
    """
    
    template_fields = ['input_files', 'output_file', 'sql_dump_file']
    ui_color = '#4B7BEC'
    ui_fgcolor = '#FFFFFF'
    
    @apply_defaults
    def __init__(
        self,
        input_files: Union[str, List[str]],
        output_file: str,
        sql_dump_file: Optional[str] = None,
        config_file: str = 'db-config.yaml',
        dry_run: bool = False,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.input_files = input_files if isinstance(input_files, list) else [input_files]
        self.output_file = output_file
        self.sql_dump_file = sql_dump_file
        self.config_file = config_file
        self.dry_run = dry_run
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute spreadsheet processing"""
        self.log.info(f"Processing {len(self.input_files)} spreadsheet(s)")
        
        # Build command
        cmd = [
            'python',
            '/var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-combine-spreadsheets.py',
            f'--spreadsheets={json.dumps(self.input_files)}',
            f'--outputfilename={self.output_file}',
            f'--config={self.config_file}'
        ]
        
        if self.sql_dump_file:
            cmd.append(f'--postgresql-data-dumpfile={self.sql_dump_file}')
        
        if self.dry_run:
            cmd.append('--dry-run=true')
        
        try:
            # Execute command
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.log.info(f"Processing successful: {result.stdout}")
            
            # Parse output for metrics
            output_path = Path(self.output_file)
            if output_path.exists():
                df = pd.read_excel(output_path)
                metrics = {
                    'records_processed': len(df),
                    'columns': list(df.columns),
                    'output_file': str(output_path),
                    'sql_dump': self.sql_dump_file,
                    'execution_time': context['execution_date'].isoformat()
                }
                
                self.log.info(f"Processed {metrics['records_processed']} records")
                return metrics
            else:
                raise AirflowException(f"Output file not created: {self.output_file}")
                
        except subprocess.CalledProcessError as e:
            self.log.error(f"Processing failed: {e.stderr}")
            raise AirflowException(f"Spreadsheet processing failed: {e}")


class BTHLValidationOperator(BaseOperator):
    """
    @HEREDOC
    ================================================================================
    BTHLValidationOperator
    
    Custom operator for validating healthcare data against BTHL rules.
    Performs schema validation, business rule checks, and compliance validation.
    ================================================================================
    @HEREDOC
    """
    
    template_fields = ['input_file', 'report_file']
    ui_color = '#F39C12'
    ui_fgcolor = '#FFFFFF'
    
    @apply_defaults
    def __init__(
        self,
        input_file: str,
        validation_mode: str = 'standard',
        report_file: Optional[str] = None,
        config_file: str = 'validation-config.yaml',
        fail_on_error: bool = True,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.input_file = input_file
        self.validation_mode = validation_mode
        self.report_file = report_file
        self.config_file = config_file
        self.fail_on_error = fail_on_error
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute data validation"""
        self.log.info(f"Validating file: {self.input_file}")
        
        # Build validation command
        cmd = [
            'python',
            '/var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-data-validator.py',
            f'--input={self.input_file}',
            f'--mode={self.validation_mode}',
            f'--config={self.config_file}'
        ]
        
        if self.report_file:
            cmd.append(f'--report={self.report_file}')
        
        try:
            # Execute validation
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # Parse validation results
            validation_passed = result.returncode == 0
            
            if not validation_passed and self.fail_on_error:
                raise AirflowException(f"Validation failed: {result.stderr}")
            
            # Extract metrics from output
            metrics = {
                'validation_passed': validation_passed,
                'input_file': self.input_file,
                'report_file': self.report_file,
                'mode': self.validation_mode,
                'timestamp': datetime.now().isoformat()
            }
            
            self.log.info(f"Validation {'passed' if validation_passed else 'failed'}")
            return metrics
            
        except Exception as e:
            self.log.error(f"Validation error: {str(e)}")
            if self.fail_on_error:
                raise
            return {'validation_passed': False, 'error': str(e)}


class BTHLDatabaseImportOperator(BaseOperator):
    """
    @HEREDOC
    ================================================================================
    BTHLDatabaseImportOperator
    
    Custom operator for importing SQL dumps into PostgreSQL using BTHL tools.
    ================================================================================
    @HEREDOC
    """
    
    template_fields = ['sql_file']
    ui_color = '#336791'
    ui_fgcolor = '#FFFFFF'
    
    @apply_defaults
    def __init__(
        self,
        sql_file: str,
        postgres_conn_id: str = 'bthl_postgres',
        verify_import: bool = True,
        batch_mode: bool = True,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.sql_file = sql_file
        self.postgres_conn_id = postgres_conn_id
        self.verify_import = verify_import
        self.batch_mode = batch_mode
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute database import"""
        self.log.info(f"Importing SQL file: {self.sql_file}")
        
        # Build import command
        cmd = [
            'python',
            '/var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-import-spreadsheets2postgres.py',
            f'--sql-file={self.sql_file}',
            f'--batch-mode={str(self.batch_mode).lower()}'
        ]
        
        if self.verify_import:
            cmd.append('--verify')
        
        try:
            # Execute import
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            self.log.info(f"Import successful: {result.stdout}")
            
            # Get record count if verification enabled
            if self.verify_import:
                hook = PostgresHook(postgres_conn_id=self.postgres_conn_id)
                record_count = hook.get_first("SELECT COUNT(*) FROM bthl_healthcare_data")[0]
                
                metrics = {
                    'sql_file': self.sql_file,
                    'records_imported': record_count,
                    'import_time': datetime.now().isoformat(),
                    'verified': True
                }
            else:
                metrics = {
                    'sql_file': self.sql_file,
                    'import_time': datetime.now().isoformat(),
                    'verified': False
                }
            
            self.log.info(f"Database import completed: {metrics}")
            return metrics
            
        except subprocess.CalledProcessError as e:
            self.log.error(f"Import failed: {e.stderr}")
            raise AirflowException(f"Database import failed: {e}")


class BTHLHealthCheckOperator(BaseOperator):
    """
    @HEREDOC
    ================================================================================
    BTHLHealthCheckOperator
    
    Custom operator for performing health checks on BTHL system components.
    ================================================================================
    @HEREDOC
    """
    
    ui_color = '#2ECC71'
    ui_fgcolor = '#FFFFFF'
    
    @apply_defaults
    def __init__(
        self,
        components: List[str] = None,
        postgres_conn_id: str = 'bthl_postgres',
        redis_conn_id: Optional[str] = 'bthl_redis',
        fail_on_unhealthy: bool = False,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.components = components or ['database', 'redis', 'disk', 'memory']
        self.postgres_conn_id = postgres_conn_id
        self.redis_conn_id = redis_conn_id
        self.fail_on_unhealthy = fail_on_unhealthy
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute health checks"""
        self.log.info(f"Performing health checks on: {', '.join(self.components)}")
        
        health_results = {}
        overall_healthy = True
        
        # Check database
        if 'database' in self.components:
            try:
                hook = PostgresHook(postgres_conn_id=self.postgres_conn_id)
                hook.get_first("SELECT 1")
                
                # Get database metrics
                db_size = hook.get_first("""
                    SELECT pg_database_size(current_database())
                """)[0]
                
                connections = hook.get_first("""
                    SELECT count(*) FROM pg_stat_activity
                """)[0]
                
                health_results['database'] = {
                    'healthy': True,
                    'size_bytes': db_size,
                    'connections': connections
                }
                self.log.info(f"Database healthy - Size: {db_size/1024/1024:.2f} MB, Connections: {connections}")
                
            except Exception as e:
                health_results['database'] = {'healthy': False, 'error': str(e)}
                overall_healthy = False
                self.log.error(f"Database unhealthy: {e}")
        
        # Check Redis
        if 'redis' in self.components and self.redis_conn_id:
            try:
                # Simple Redis check
                r = redis.Redis(host='localhost', port=6379, decode_responses=True)
                r.ping()
                
                info = r.info()
                health_results['redis'] = {
                    'healthy': True,
                    'used_memory': info.get('used_memory_human', 'N/A'),
                    'connected_clients': info.get('connected_clients', 0)
                }
                self.log.info("Redis healthy")
                
            except Exception as e:
                health_results['redis'] = {'healthy': False, 'error': str(e)}
                overall_healthy = False
                self.log.error(f"Redis unhealthy: {e}")
        
        # Check disk space
        if 'disk' in self.components:
            import shutil
            usage = shutil.disk_usage('/')
            
            health_results['disk'] = {
                'healthy': usage.free > 1024**3,  # At least 1GB free
                'total_gb': usage.total / (1024**3),
                'free_gb': usage.free / (1024**3),
                'percent_used': (usage.used / usage.total) * 100
            }
            
            if health_results['disk']['percent_used'] > 90:
                overall_healthy = False
                self.log.warning(f"Disk usage high: {health_results['disk']['percent_used']:.1f}%")
        
        # Check memory
        if 'memory' in self.components:
            import psutil
            memory = psutil.virtual_memory()
            
            health_results['memory'] = {
                'healthy': memory.percent < 90,
                'total_gb': memory.total / (1024**3),
                'available_gb': memory.available / (1024**3),
                'percent_used': memory.percent
            }
            
            if memory.percent > 90:
                overall_healthy = False
                self.log.warning(f"Memory usage high: {memory.percent:.1f}%")
        
        # Final results
        health_results['overall'] = overall_healthy
        health_results['timestamp'] = datetime.now().isoformat()
        
        if not overall_healthy and self.fail_on_unhealthy:
            raise AirflowException(f"Health check failed: {health_results}")
        
        return health_results


class BTHLNotificationOperator(BaseOperator):
    """
    @HEREDOC
    ================================================================================
    BTHLNotificationOperator
    
    Custom operator for sending notifications through multiple channels.
    ================================================================================
    @HEREDOC
    """
    
    template_fields = ['subject', 'message', 'attachments']
    ui_color = '#E74C3C'
    ui_fgcolor = '#FFFFFF'
    
    @apply_defaults
    def __init__(
        self,
        subject: str,
        message: str,
        channels: List[str] = None,
        recipients: List[str] = None,
        attachments: List[str] = None,
        include_metrics: bool = True,
        *args,
        **kwargs
    ):
        super().__init__(*args, **kwargs)
        self.subject = subject
        self.message = message
        self.channels = channels or ['email']
        self.recipients = recipients or ['admin@bthlcorp.com']
        self.attachments = attachments or []
        self.include_metrics = include_metrics
    
    def execute(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Send notifications"""
        self.log.info(f"Sending notifications via: {', '.join(self.channels)}")
        
        # Collect metrics from upstream tasks
        if self.include_metrics:
            metrics = self._collect_metrics(context)
            self.message += f"\n\nMetrics:\n{json.dumps(metrics, indent=2)}"
        
        results = {}
        
        # Send email
        if 'email' in self.channels:
            try:
                # Use Airflow's email functionality
                from airflow.utils.email import send_email
                send_email(
                    to=self.recipients,
                    subject=self.subject,
                    html_content=self.message,
                    files=self.attachments
                )
                results['email'] = {'sent': True}
                self.log.info(f"Email sent to {', '.join(self.recipients)}")
            except Exception as e:
                results['email'] = {'sent': False, 'error': str(e)}
                self.log.error(f"Email failed: {e}")
        
        # Send Slack notification
        if 'slack' in self.channels:
            results['slack'] = self._send_slack(self.subject, self.message)
        
        # Send webhook
        if 'webhook' in self.channels:
            results['webhook'] = self._send_webhook(context)
        
        return results
    
    def _collect_metrics(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Collect metrics from previous tasks"""
        ti = context['ti']
        metrics = {}
        
        # Get XCom values from upstream tasks
        for task_id in context['task'].upstream_task_ids:
            try:
                task_metrics = ti.xcom_pull(task_ids=task_id)
                if task_metrics:
                    metrics[task_id] = task_metrics
            except:
                pass
        
        return metrics
    
    def _send_slack(self, subject: str, message: str) -> Dict[str, Any]:
        """Send Slack notification"""
        try:
            # Implement Slack webhook
            import requests
            webhook_url = os.getenv('SLACK_WEBHOOK_URL')
            if webhook_url:
                response = requests.post(webhook_url, json={
                    'text': f"*{subject}*\n{message}"
                })
                return {'sent': response.status_code == 200}
            return {'sent': False, 'error': 'No webhook URL'}
        except Exception as e:
            return {'sent': False, 'error': str(e)}
    
    def _send_webhook(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Send generic webhook"""
        try:
            import requests
            webhook_url = os.getenv('BTHL_WEBHOOK_URL')
            if webhook_url:
                payload = {
                    'dag_id': context['dag'].dag_id,
                    'execution_date': context['execution_date'].isoformat(),
                    'task_id': context['task'].task_id,
                    'subject': self.subject,
                    'message': self.message
                }
                response = requests.post(webhook_url, json=payload)
                return {'sent': response.status_code == 200}
            return {'sent': False, 'error': 'No webhook URL'}
        except Exception as e:
            return {'sent': False, 'error': str(e)}


# Register operators as plugins
from airflow.plugins_manager import AirflowPlugin

class BTHLPlugin(AirflowPlugin):
    name = "bthl_operators"
    operators = [
        BTHLSpreadsheetOperator,
        BTHLValidationOperator,
        BTHLDatabaseImportOperator,
        BTHLHealthCheckOperator,
        BTHLNotificationOperator
    ]
