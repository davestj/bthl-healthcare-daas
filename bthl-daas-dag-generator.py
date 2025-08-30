#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-dag-generator.py
BTHL Healthcare DaaS - Interactive DAG Generator Utility
Version: 2.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Interactive utility for generating custom Apache Airflow DAGs for the
    BTHL Healthcare DaaS platform. Supports multiple ingestion types and
    processing workflows.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-dag-generator.py

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-dag-generator.py

Dependencies:
    - Python 3.11+
    - Apache Airflow 2.8.0+
================================================================================
@HEREDOC
"""

import os
import sys
import json
import yaml
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import questionary
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.syntax import Syntax
import textwrap

console = Console()

class BTHLDAGGenerator:
    """
    @HEREDOC
    ================================================================================
    BTHLDAGGenerator Class
    
    Interactive DAG generator for creating custom Airflow workflows.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self):
        self.dag_config = {}
        self.tasks = []
        self.dependencies = []
        self.airflow_home = os.getenv('AIRFLOW_HOME', '/home/airflow/airflow')
        
        # Predefined templates
        self.templates = {
            'healthcare_invoice': self.healthcare_invoice_template,
            'hl7_message': self.hl7_message_template,
            'api_ingestion': self.api_ingestion_template,
            'batch_processing': self.batch_processing_template,
            'realtime_streaming': self.realtime_streaming_template,
            'ml_pipeline': self.ml_pipeline_template,
            'data_validation': self.data_validation_template,
            'reporting': self.reporting_template
        }
        
        self.task_types = {
            'python': 'PythonOperator',
            'bash': 'BashOperator',
            'email': 'EmailOperator',
            'postgres': 'PostgresOperator',
            'sensor': 'FileSensor',
            'branch': 'BranchPythonOperator',
            'dummy': 'DummyOperator',
            'http': 'SimpleHttpOperator',
            'custom': 'BTHLCustomOperator'
        }
    
    def run(self):
        """Main interactive flow"""
        console.print("\n[bold cyan]BTHL Healthcare DaaS - Interactive DAG Generator[/bold cyan]\n")
        
        # Choose mode
        mode = questionary.select(
            "How would you like to create your DAG?",
            choices=[
                "Use a template (Recommended for beginners)",
                "Create custom DAG (Advanced)",
                "Import from configuration file",
                "View existing DAGs"
            ]
        ).ask()
        
        if mode == "Use a template (Recommended for beginners)":
            self.create_from_template()
        elif mode == "Create custom DAG (Advanced)":
            self.create_custom_dag()
        elif mode == "Import from configuration file":
            self.import_configuration()
        else:
            self.view_existing_dags()
    
    def create_from_template(self):
        """Create DAG from predefined template"""
        console.print("\n[bold]Available Templates:[/bold]")
        
        templates_table = Table(show_header=True, header_style="bold magenta")
        templates_table.add_column("Template", style="cyan")
        templates_table.add_column("Description")
        templates_table.add_column("Use Case")
        
        templates_info = {
            'healthcare_invoice': ('Process invoice spreadsheets', 'Standard healthcare billing data'),
            'hl7_message': ('Process HL7 messages', 'Clinical messaging and EHR integration'),
            'api_ingestion': ('Fetch data from APIs', 'External system integration'),
            'batch_processing': ('Large batch processing', 'Nightly/weekly data dumps'),
            'realtime_streaming': ('Stream processing', 'Real-time data ingestion'),
            'ml_pipeline': ('Machine learning pipeline', 'Predictive analytics and AI'),
            'data_validation': ('Data quality checks', 'Compliance and validation'),
            'reporting': ('Generate reports', 'Analytics and dashboards')
        }
        
        for template, (desc, use_case) in templates_info.items():
            templates_table.add_row(template, desc, use_case)
        
        console.print(templates_table)
        
        template_choice = questionary.select(
            "\nSelect a template:",
            choices=list(self.templates.keys())
        ).ask()
        
        # Get template-specific configuration
        console.print(f"\n[bold]Configuring {template_choice} template:[/bold]")
        
        # Basic DAG configuration
        self.dag_config = {
            'dag_id': questionary.text(
                "Enter DAG ID (unique identifier):",
                default=f"bthl_{template_choice}_{datetime.now().strftime('%Y%m%d')}"
            ).ask(),
            'description': questionary.text(
                "Enter DAG description:",
                default=templates_info[template_choice][0]
            ).ask(),
            'schedule': questionary.select(
                "Select schedule interval:",
                choices=[
                    "None (Manual trigger only)",
                    "@once (Run once)",
                    "@hourly",
                    "@daily",
                    "@weekly",
                    "@monthly",
                    "*/15 * * * * (Every 15 minutes)",
                    "0 */6 * * * (Every 6 hours)",
                    "Custom cron expression"
                ]
            ).ask(),
            'start_date': questionary.text(
                "Start date (YYYY-MM-DD):",
                default=datetime.now().strftime('%Y-%m-%d')
            ).ask(),
            'owner': questionary.text(
                "Owner (responsible person/team):",
                default='bthl'
            ).ask(),
            'email': questionary.text(
                "Notification email:",
                default='admin@bthlcorp.com'
            ).ask(),
            'retries': questionary.text(
                "Number of retries on failure:",
                default='2'
            ).ask(),
            'retry_delay': questionary.text(
                "Retry delay (minutes):",
                default='5'
            ).ask()
        }
        
        if self.dag_config['schedule'] == "Custom cron expression":
            self.dag_config['schedule'] = questionary.text("Enter cron expression:").ask()
        elif self.dag_config['schedule'] == "None (Manual trigger only)":
            self.dag_config['schedule'] = None
        
        # Generate DAG from template
        dag_content = self.templates[template_choice]()
        
        # Preview and save
        self.preview_and_save(dag_content)
    
    def healthcare_invoice_template(self) -> str:
        """Generate healthcare invoice processing DAG"""
        
        # Additional configuration for this template
        config = {
            'source_directory': questionary.text(
                "Source directory for invoice files:",
                default="/data/incoming"
            ).ask(),
            'file_pattern': questionary.text(
                "File pattern to match (e.g., *.xlsx):",
                default="*.xlsx"
            ).ask(),
            'batch_size': questionary.text(
                "Batch size (files per run):",
                default="10"
            ).ask(),
            'enable_validation': questionary.confirm(
                "Enable data validation?",
                default=True
            ).ask(),
            'enable_quality_checks': questionary.confirm(
                "Enable quality checks?",
                default=True
            ).ask(),
            'archive_processed': questionary.confirm(
                "Archive processed files?",
                default=True
            ).ask()
        }
        
        template = f"""
from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.providers.postgres.operators.postgres import PostgresOperator
from airflow.utils.task_group import TaskGroup
from datetime import datetime, timedelta
import pandas as pd
from pathlib import Path

# DAG Configuration
default_args = {{
    'owner': '{self.dag_config['owner']}',
    'email': ['{self.dag_config['email']}'],
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': {self.dag_config['retries']},
    'retry_delay': timedelta(minutes={self.dag_config['retry_delay']})
}}

dag = DAG(
    '{self.dag_config['dag_id']}',
    default_args=default_args,
    description='{self.dag_config['description']}',
    schedule_interval={repr(self.dag_config['schedule'])},
    start_date=datetime.strptime('{self.dag_config['start_date']}', '%Y-%m-%d'),
    catchup=False,
    tags=['bthl', 'healthcare', 'invoice']
)

# Configuration
SOURCE_DIR = '{config['source_directory']}'
FILE_PATTERN = '{config['file_pattern']}'
BATCH_SIZE = {config['batch_size']}

def scan_for_invoices(**context):
    \"\"\"Scan directory for invoice files\"\"\"
    files = list(Path(SOURCE_DIR).glob(FILE_PATTERN))[:BATCH_SIZE]
    context['ti'].xcom_push(key='invoice_files', value=[str(f) for f in files])
    return len(files)

def process_invoice_file(file_path, **context):
    \"\"\"Process individual invoice file\"\"\"
    df = pd.read_excel(file_path)
    # Processing logic here
    return {{'file': file_path, 'records': len(df)}}

# Define tasks
with dag:
    start = BashOperator(
        task_id='start',
        bash_command='echo "Starting invoice processing"'
    )
    
    scan = PythonOperator(
        task_id='scan_for_invoices',
        python_callable=scan_for_invoices
    )
"""
        
        if config['enable_validation']:
            template += """
    
    with TaskGroup('validation') as validation:
        validate_format = PythonOperator(
            task_id='validate_format',
            python_callable=lambda: print("Validating file format")
        )
        
        validate_data = PythonOperator(
            task_id='validate_data',
            python_callable=lambda: print("Validating data integrity")
        )
"""
        
        template += """
    
    process = PythonOperator(
        task_id='process_invoices',
        python_callable=lambda: print("Processing invoices")
    )
    
    import_db = PostgresOperator(
        task_id='import_to_database',
        postgres_conn_id='bthl_postgres',
        sql=\"\"\"
            INSERT INTO invoice_processing_log (dag_id, execution_date, status)
            VALUES ('{{ dag.dag_id }}', '{{ ds }}', 'completed');
        \"\"\"
    )
"""
        
        if config['enable_quality_checks']:
            template += """
    
    quality_check = PythonOperator(
        task_id='quality_checks',
        python_callable=lambda: print("Running quality checks")
    )
"""
        
        if config['archive_processed']:
            template += """
    
    archive = BashOperator(
        task_id='archive_files',
        bash_command='mv {{ ti.xcom_pull(task_ids="scan_for_invoices", key="invoice_files") }} /data/processed/'
    )
"""
        
        template += """
    
    complete = BashOperator(
        task_id='complete',
        bash_command='echo "Invoice processing completed"'
    )
    
    # Define dependencies
    start >> scan"""
        
        if config['enable_validation']:
            template += " >> validation"
            next_task = "validation"
        else:
            next_task = "scan"
        
        template += f" >> process >> import_db"
        
        if config['enable_quality_checks']:
            template += " >> quality_check"
        
        if config['archive_processed']:
            template += " >> archive"
        
        template += " >> complete"
        
        return template
    
    def hl7_message_template(self) -> str:
        """Generate HL7 message processing DAG"""
        return f"""
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import hl7

default_args = {{
    'owner': '{self.dag_config['owner']}',
    'email': ['{self.dag_config['email']}'],
    'retries': {self.dag_config['retries']},
    'retry_delay': timedelta(minutes={self.dag_config['retry_delay']})
}}

dag = DAG(
    '{self.dag_config['dag_id']}',
    default_args=default_args,
    description='{self.dag_config['description']}',
    schedule_interval={repr(self.dag_config['schedule'])},
    start_date=datetime.strptime('{self.dag_config['start_date']}', '%Y-%m-%d'),
    catchup=False,
    tags=['bthl', 'hl7', 'clinical']
)

def process_hl7_messages(**context):
    \"\"\"Process HL7 messages from queue\"\"\"
    # HL7 processing logic
    pass

with dag:
    process = PythonOperator(
        task_id='process_hl7_messages',
        python_callable=process_hl7_messages
    )
"""
    
    def api_ingestion_template(self) -> str:
        """Generate API ingestion DAG"""
        
        api_config = {
            'api_url': questionary.text("API endpoint URL:").ask(),
            'auth_type': questionary.select(
                "Authentication type:",
                choices=['None', 'API Key', 'OAuth2', 'Basic Auth']
            ).ask(),
            'rate_limit': questionary.text("Rate limit (requests per minute):", default="60").ask()
        }
        
        return f"""
from airflow import DAG
from airflow.providers.http.operators.http import SimpleHttpOperator
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import json

default_args = {{
    'owner': '{self.dag_config['owner']}',
    'email': ['{self.dag_config['email']}'],
    'retries': {self.dag_config['retries']},
    'retry_delay': timedelta(minutes={self.dag_config['retry_delay']})
}}

dag = DAG(
    '{self.dag_config['dag_id']}',
    default_args=default_args,
    description='{self.dag_config['description']}',
    schedule_interval={repr(self.dag_config['schedule'])},
    start_date=datetime.strptime('{self.dag_config['start_date']}', '%Y-%m-%d'),
    catchup=False,
    tags=['bthl', 'api', 'ingestion']
)

def process_api_response(response, **context):
    \"\"\"Process API response data\"\"\"
    data = json.loads(response)
    # Process data
    return data

with dag:
    fetch_data = SimpleHttpOperator(
        task_id='fetch_api_data',
        method='GET',
        endpoint='{api_config['api_url']}',
        headers={{"Content-Type": "application/json"}},
        xcom_push=True
    )
    
    process = PythonOperator(
        task_id='process_data',
        python_callable=process_api_response,
        op_kwargs={{'response': '{{{{ ti.xcom_pull(task_ids="fetch_api_data") }}}}'}}
    )
    
    fetch_data >> process
"""
    
    def batch_processing_template(self) -> str:
        """Generate batch processing DAG"""
        return self.generate_basic_template("batch_processing")
    
    def realtime_streaming_template(self) -> str:
        """Generate realtime streaming DAG"""
        return self.generate_basic_template("realtime_streaming")
    
    def ml_pipeline_template(self) -> str:
        """Generate ML pipeline DAG"""
        return f"""
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
import joblib

default_args = {{
    'owner': '{self.dag_config['owner']}',
    'email': ['{self.dag_config['email']}'],
    'retries': {self.dag_config['retries']},
    'retry_delay': timedelta(minutes={self.dag_config['retry_delay']})
}}

dag = DAG(
    '{self.dag_config['dag_id']}',
    default_args=default_args,
    description='{self.dag_config['description']}',
    schedule_interval={repr(self.dag_config['schedule'])},
    start_date=datetime.strptime('{self.dag_config['start_date']}', '%Y-%m-%d'),
    catchup=False,
    tags=['bthl', 'ml', 'analytics']
)

def prepare_data(**context):
    \"\"\"Prepare data for ML model\"\"\"
    # Load and prepare data
    pass

def train_model(**context):
    \"\"\"Train ML model\"\"\"
    # Train model
    pass

def evaluate_model(**context):
    \"\"\"Evaluate model performance\"\"\"
    # Evaluate model
    pass

def deploy_model(**context):
    \"\"\"Deploy model to production\"\"\"
    # Deploy model
    pass

with dag:
    prepare = PythonOperator(
        task_id='prepare_data',
        python_callable=prepare_data
    )
    
    train = PythonOperator(
        task_id='train_model',
        python_callable=train_model
    )
    
    evaluate = PythonOperator(
        task_id='evaluate_model',
        python_callable=evaluate_model
    )
    
    deploy = PythonOperator(
        task_id='deploy_model',
        python_callable=deploy_model
    )
    
    prepare >> train >> evaluate >> deploy
"""
    
    def data_validation_template(self) -> str:
        """Generate data validation DAG"""
        return self.generate_basic_template("data_validation")
    
    def reporting_template(self) -> str:
        """Generate reporting DAG"""
        return self.generate_basic_template("reporting")
    
    def generate_basic_template(self, template_type: str) -> str:
        """Generate a basic template"""
        return f"""
from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime, timedelta

default_args = {{
    'owner': '{self.dag_config['owner']}',
    'email': ['{self.dag_config['email']}'],
    'retries': {self.dag_config['retries']},
    'retry_delay': timedelta(minutes={self.dag_config['retry_delay']})
}}

dag = DAG(
    '{self.dag_config['dag_id']}',
    default_args=default_args,
    description='{self.dag_config['description']}',
    schedule_interval={repr(self.dag_config['schedule'])},
    start_date=datetime.strptime('{self.dag_config['start_date']}', '%Y-%m-%d'),
    catchup=False,
    tags=['bthl', '{template_type}']
)

def main_task(**context):
    \"\"\"Main processing task\"\"\"
    print("Executing {template_type}")
    return "Success"

with dag:
    task = PythonOperator(
        task_id='main_task',
        python_callable=main_task
    )
"""
    
    def create_custom_dag(self):
        """Create a completely custom DAG"""
        console.print("\n[bold]Creating Custom DAG[/bold]")
        console.print("This wizard will help you build a DAG from scratch.\n")
        
        # Get basic configuration
        self.dag_config = {
            'dag_id': questionary.text("Enter DAG ID:").ask(),
            'description': questionary.text("Enter description:").ask(),
            'schedule': questionary.text("Enter schedule (cron or preset):").ask(),
            'start_date': questionary.text("Start date (YYYY-MM-DD):").ask(),
            'owner': questionary.text("Owner:", default='bthl').ask(),
            'email': questionary.text("Email:", default='admin@bthlcorp.com').ask()
        }
        
        # Add tasks
        console.print("\n[bold]Adding Tasks[/bold]")
        add_more = True
        
        while add_more:
            task = self.add_custom_task()
            self.tasks.append(task)
            add_more = questionary.confirm("Add another task?", default=True).ask()
        
        # Define dependencies
        if len(self.tasks) > 1:
            console.print("\n[bold]Defining Task Dependencies[/bold]")
            self.define_dependencies()
        
        # Generate DAG code
        dag_content = self.generate_custom_dag_code()
        
        # Preview and save
        self.preview_and_save(dag_content)
    
    def add_custom_task(self) -> Dict[str, Any]:
        """Add a custom task to the DAG"""
        task = {
            'task_id': questionary.text("Task ID:").ask(),
            'task_type': questionary.select(
                "Task type:",
                choices=list(self.task_types.keys())
            ).ask()
        }
        
        if task['task_type'] == 'python':
            task['function_name'] = questionary.text("Function name:").ask()
            task['code'] = questionary.text(
                "Python code (or 'skip' to add later):",
                multiline=True
            ).ask()
        elif task['task_type'] == 'bash':
            task['command'] = questionary.text("Bash command:").ask()
        elif task['task_type'] == 'postgres':
            task['sql'] = questionary.text("SQL query:", multiline=True).ask()
        
        return task
    
    def define_dependencies(self):
        """Define dependencies between tasks"""
        for i, task in enumerate(self.tasks):
            if i == 0:
                continue  # First task has no upstream
            
            upstream_options = [t['task_id'] for t in self.tasks[:i]]
            upstream = questionary.checkbox(
                f"Select upstream tasks for '{task['task_id']}':",
                choices=upstream_options
            ).ask()
            
            if upstream:
                self.dependencies.append({
                    'task': task['task_id'],
                    'upstream': upstream
                })
    
    def generate_custom_dag_code(self) -> str:
        """Generate code for custom DAG"""
        imports = set([
            "from airflow import DAG",
            "from datetime import datetime, timedelta"
        ])
        
        # Add necessary imports based on task types
        for task in self.tasks:
            operator = self.task_types[task['task_type']]
            if operator == 'PythonOperator':
                imports.add("from airflow.operators.python import PythonOperator")
            elif operator == 'BashOperator':
                imports.add("from airflow.operators.bash import BashOperator")
            elif operator == 'PostgresOperator':
                imports.add("from airflow.providers.postgres.operators.postgres import PostgresOperator")
        
        code = "\n".join(sorted(imports)) + "\n\n"
        
        # Add default args
        code += f"""default_args = {{
    'owner': '{self.dag_config['owner']}',
    'email': ['{self.dag_config['email']}'],
    'retries': 2,
    'retry_delay': timedelta(minutes=5)
}}

dag = DAG(
    '{self.dag_config['dag_id']}',
    default_args=default_args,
    description='{self.dag_config['description']}',
    schedule_interval='{self.dag_config['schedule']}',
    start_date=datetime.strptime('{self.dag_config['start_date']}', '%Y-%m-%d'),
    catchup=False
)

"""
        
        # Add task definitions
        code += "# Task definitions\n"
        for task in self.tasks:
            if task['task_type'] == 'python':
                code += f"""
def {task['function_name']}(**context):
    {task.get('code', 'pass')}

{task['task_id']} = PythonOperator(
    task_id='{task['task_id']}',
    python_callable={task['function_name']},
    dag=dag
)
"""
            elif task['task_type'] == 'bash':
                code += f"""
{task['task_id']} = BashOperator(
    task_id='{task['task_id']}',
    bash_command='{task['command']}',
    dag=dag
)
"""
        
        # Add dependencies
        if self.dependencies:
            code += "\n# Task dependencies\n"
            for dep in self.dependencies:
                for upstream in dep['upstream']:
                    code += f"{upstream} >> {dep['task']}\n"
        
        return code
    
    def preview_and_save(self, dag_content: str):
        """Preview generated DAG and save to file"""
        console.print("\n[bold]Generated DAG Preview:[/bold]\n")
        syntax = Syntax(dag_content, "python", theme="monokai", line_numbers=True)
        console.print(syntax)
        
        # Save options
        save = questionary.confirm("\nSave this DAG?", default=True).ask()
        
        if save:
            filename = f"{self.dag_config['dag_id']}.py"
            
            save_location = questionary.select(
                "Where to save?",
                choices=[
                    f"Airflow DAGs folder ({self.airflow_home}/dags/)",
                    "Current directory",
                    "Custom location"
                ]
            ).ask()
            
            if save_location.startswith("Airflow"):
                filepath = Path(self.airflow_home) / "dags" / filename
            elif save_location == "Current directory":
                filepath = Path.cwd() / filename
            else:
                custom_path = questionary.text("Enter path:").ask()
                filepath = Path(custom_path) / filename
            
            # Save file
            filepath.write_text(dag_content)
            console.print(f"\n[green]✓ DAG saved to: {filepath}[/green]")
            
            # Additional options
            console.print("\n[bold]Next Steps:[/bold]")
            console.print("1. Verify DAG: [cyan]airflow dags test {} 2024-01-15[/cyan]".format(self.dag_config['dag_id']))
            console.print("2. Check for errors: [cyan]python {}[/cyan]".format(filepath))
            console.print("3. Enable in Airflow UI: http://localhost:8080")
            
            # Offer to test
            if questionary.confirm("\nTest DAG now?").ask():
                os.system(f"airflow dags test {self.dag_config['dag_id']} 2024-01-15")
    
    def import_configuration(self):
        """Import DAG configuration from file"""
        config_file = questionary.path("Enter configuration file path:").ask()
        
        try:
            with open(config_file, 'r') as f:
                if config_file.endswith('.json'):
                    config = json.load(f)
                elif config_file.endswith('.yaml') or config_file.endswith('.yml'):
                    config = yaml.safe_load(f)
                else:
                    console.print("[red]Unsupported file format. Use JSON or YAML.[/red]")
                    return
            
            # Generate DAG from configuration
            self.dag_config = config.get('dag_config', {})
            self.tasks = config.get('tasks', [])
            self.dependencies = config.get('dependencies', [])
            
            dag_content = self.generate_custom_dag_code()
            self.preview_and_save(dag_content)
            
        except Exception as e:
            console.print(f"[red]Error loading configuration: {e}[/red]")
    
    def view_existing_dags(self):
        """View existing DAGs in Airflow"""
        dags_dir = Path(self.airflow_home) / "dags"
        
        if not dags_dir.exists():
            console.print(f"[red]DAGs directory not found: {dags_dir}[/red]")
            return
        
        dag_files = list(dags_dir.glob("*.py"))
        
        if not dag_files:
            console.print("[yellow]No DAG files found.[/yellow]")
            return
        
        console.print("\n[bold]Existing DAGs:[/bold]\n")
        
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("File", style="cyan")
        table.add_column("Size", justify="right")
        table.add_column("Modified")
        
        for dag_file in dag_files:
            stats = dag_file.stat()
            table.add_row(
                dag_file.name,
                f"{stats.st_size:,} bytes",
                datetime.fromtimestamp(stats.st_mtime).strftime("%Y-%m-%d %H:%M")
            )
        
        console.print(table)
        
        # Option to view DAG content
        if questionary.confirm("\nView a DAG file?").ask():
            dag_choice = questionary.select(
                "Select DAG to view:",
                choices=[f.name for f in dag_files]
            ).ask()
            
            dag_path = dags_dir / dag_choice
            content = dag_path.read_text()
            
            syntax = Syntax(content[:1000], "python", theme="monokai", line_numbers=True)
            console.print(f"\n[bold]Content of {dag_choice} (first 1000 chars):[/bold]\n")
            console.print(syntax)

def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for DAG Generator
    ================================================================================
    @HEREDOC
    """
    try:
        generator = BTHLDAGGenerator()
        generator.run()
        
        # Ask if user wants to create another DAG
        while questionary.confirm("\nCreate another DAG?", default=False).ask():
            generator = BTHLDAGGenerator()  # Reset for new DAG
            generator.run()
        
        console.print("\n[bold green]Thank you for using BTHL DAG Generator![/bold green]")
        
    except KeyboardInterrupt:
        console.print("\n[yellow]Generator interrupted by user.[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        raise

if __name__ == "__main__":
    main()
