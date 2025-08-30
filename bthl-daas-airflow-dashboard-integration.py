#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-airflow-dashboard-integration.py
BTHL Healthcare DaaS - Apache Airflow Dashboard Integration
Version: 2.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Integrates Apache Airflow management into the BTHL web dashboard.
    Provides DAG management, monitoring, and control through the main dashboard.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-airflow-dashboard-integration.py

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-airflow-dashboard-integration.py

Dependencies:
    - Flask, apache-airflow-client
================================================================================
@HEREDOC
"""

from flask import Blueprint, render_template_string, jsonify, request, redirect, url_for
from flask_login import login_required, current_user
import requests
from datetime import datetime, timedelta
import json
import os
from typing import Dict, List, Any, Optional
import logging

# Airflow API client
from airflow_client.client.api_client import ApiClient
from airflow_client.client.configuration import Configuration
from airflow_client.client.api import dag_api, dag_run_api, task_instance_api

# Create Blueprint for Airflow integration
airflow_bp = Blueprint('airflow', __name__, url_prefix='/airflow')

# Airflow configuration
AIRFLOW_BASE_URL = os.getenv('AIRFLOW_BASE_URL', 'http://localhost:8080')
AIRFLOW_USERNAME = os.getenv('AIRFLOW_USERNAME', 'admin')
AIRFLOW_PASSWORD = os.getenv('AIRFLOW_PASSWORD', 'bthl_airflow_2024')

# Enhanced Airflow Dashboard Template
AIRFLOW_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BTHL - Apache Airflow Integration</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        body {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .airflow-container {
            background: white;
            border-radius: 1rem;
            padding: 2rem;
            margin: 2rem;
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .dag-card {
            background: white;
            border-radius: 0.75rem;
            padding: 1.5rem;
            margin-bottom: 1rem;
            border-left: 4px solid #667eea;
            transition: all 0.3s;
        }
        
        .dag-card:hover {
            transform: translateX(5px);
            box-shadow: 0 5px 20px rgba(0,0,0,0.1);
        }
        
        .dag-status {
            display: inline-block;
            padding: 0.25rem 0.75rem;
            border-radius: 1rem;
            font-size: 0.875rem;
            font-weight: 500;
        }
        
        .status-running {
            background: #d4edda;
            color: #155724;
        }
        
        .status-paused {
            background: #fff3cd;
            color: #856404;
        }
        
        .status-failed {
            background: #f8d7da;
            color: #721c24;
        }
        
        .dag-actions {
            display: flex;
            gap: 0.5rem;
            margin-top: 1rem;
        }
        
        .action-btn {
            padding: 0.375rem 0.75rem;
            border: none;
            border-radius: 0.375rem;
            font-size: 0.875rem;
            cursor: pointer;
            transition: all 0.2s;
        }
        
        .btn-trigger {
            background: #28a745;
            color: white;
        }
        
        .btn-pause {
            background: #ffc107;
            color: #212529;
        }
        
        .btn-view {
            background: #17a2b8;
            color: white;
        }
        
        .task-timeline {
            position: relative;
            padding: 1rem 0;
        }
        
        .task-item {
            display: flex;
            align-items: center;
            margin-bottom: 1rem;
            position: relative;
        }
        
        .task-item::before {
            content: '';
            position: absolute;
            left: 20px;
            top: 30px;
            bottom: -30px;
            width: 2px;
            background: #e9ecef;
        }
        
        .task-item:last-child::before {
            display: none;
        }
        
        .task-status-icon {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            background: white;
            border: 2px solid #e9ecef;
            z-index: 1;
        }
        
        .task-status-icon.success {
            border-color: #28a745;
            color: #28a745;
        }
        
        .task-status-icon.running {
            border-color: #007bff;
            color: #007bff;
            animation: pulse 2s infinite;
        }
        
        .task-status-icon.failed {
            border-color: #dc3545;
            color: #dc3545;
        }
        
        @keyframes pulse {
            0% { transform: scale(1); }
            50% { transform: scale(1.1); }
            100% { transform: scale(1); }
        }
        
        .dag-generator-btn {
            position: fixed;
            bottom: 2rem;
            right: 2rem;
            width: 60px;
            height: 60px;
            border-radius: 50%;
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            border: none;
            box-shadow: 0 4px 20px rgba(0,0,0,0.2);
            cursor: pointer;
            transition: transform 0.3s;
        }
        
        .dag-generator-btn:hover {
            transform: scale(1.1);
        }
        
        .metrics-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .metric-card {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 1.5rem;
            border-radius: 0.75rem;
            text-align: center;
        }
        
        .metric-value {
            font-size: 2rem;
            font-weight: bold;
        }
        
        .metric-label {
            font-size: 0.875rem;
            opacity: 0.9;
            text-transform: uppercase;
            letter-spacing: 1px;
        }
    </style>
</head>
<body>
    <div class="airflow-container">
        <div class="d-flex justify-content-between align-items-center mb-4">
            <div>
                <h1><i class="fas fa-wind"></i> Apache Airflow Integration</h1>
                <p class="text-muted">Manage and monitor your data pipelines</p>
            </div>
            <div>
                <a href="{{ airflow_url }}" target="_blank" class="btn btn-outline-primary">
                    <i class="fas fa-external-link-alt"></i> Open Airflow UI
                </a>
            </div>
        </div>
        
        <!-- Metrics Grid -->
        <div class="metrics-grid">
            <div class="metric-card">
                <div class="metric-value">{{ metrics.total_dags }}</div>
                <div class="metric-label">Total DAGs</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ metrics.running_tasks }}</div>
                <div class="metric-label">Running Tasks</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ metrics.success_rate }}%</div>
                <div class="metric-label">Success Rate</div>
            </div>
            <div class="metric-card">
                <div class="metric-value">{{ metrics.failed_tasks }}</div>
                <div class="metric-label">Failed Tasks</div>
            </div>
        </div>
        
        <!-- DAG List -->
        <h3 class="mb-3">Active DAGs</h3>
        <div id="dag-list">
            {% for dag in dags %}
            <div class="dag-card">
                <div class="d-flex justify-content-between align-items-start">
                    <div>
                        <h5>{{ dag.dag_id }}</h5>
                        <p class="text-muted mb-2">{{ dag.description }}</p>
                        <div>
                            <span class="badge bg-secondary">{{ dag.schedule_interval or 'Manual' }}</span>
                            <span class="badge bg-info">{{ dag.owners|join(', ') }}</span>
                            {% if dag.is_paused %}
                                <span class="dag-status status-paused">Paused</span>
                            {% else %}
                                <span class="dag-status status-running">Active</span>
                            {% endif %}
                        </div>
                    </div>
                    <div class="text-end">
                        <small class="text-muted">
                            Last Run: {{ dag.last_run or 'Never' }}<br>
                            Next Run: {{ dag.next_run or 'N/A' }}
                        </small>
                    </div>
                </div>
                
                <!-- Recent Runs -->
                {% if dag.recent_runs %}
                <div class="mt-3">
                    <small class="text-muted">Recent Runs:</small>
                    <div class="d-flex gap-1 mt-1">
                        {% for run in dag.recent_runs %}
                        <span class="badge bg-{{ run.status_color }}" title="{{ run.execution_date }}">
                            {{ run.status }}
                        </span>
                        {% endfor %}
                    </div>
                </div>
                {% endif %}
                
                <!-- Actions -->
                <div class="dag-actions">
                    <button class="action-btn btn-trigger" onclick="triggerDag('{{ dag.dag_id }}')">
                        <i class="fas fa-play"></i> Trigger
                    </button>
                    <button class="action-btn btn-pause" onclick="toggleDag('{{ dag.dag_id }}', {{ dag.is_paused|lower }})">
                        <i class="fas fa-{{ 'play' if dag.is_paused else 'pause' }}"></i> 
                        {{ 'Unpause' if dag.is_paused else 'Pause' }}
                    </button>
                    <button class="action-btn btn-view" onclick="viewDagDetails('{{ dag.dag_id }}')">
                        <i class="fas fa-eye"></i> View
                    </button>
                    <button class="action-btn btn-view" onclick="viewDagGraph('{{ dag.dag_id }}')">
                        <i class="fas fa-project-diagram"></i> Graph
                    </button>
                </div>
            </div>
            {% endfor %}
        </div>
        
        <!-- Running Tasks -->
        {% if running_tasks %}
        <h3 class="mt-4 mb-3">Running Tasks</h3>
        <div class="task-timeline">
            {% for task in running_tasks %}
            <div class="task-item">
                <div class="task-status-icon running">
                    <i class="fas fa-spinner fa-spin"></i>
                </div>
                <div class="ms-3">
                    <strong>{{ task.task_id }}</strong> 
                    <span class="text-muted">({{ task.dag_id }})</span>
                    <br>
                    <small class="text-muted">
                        Started: {{ task.start_date }}
                        | Duration: {{ task.duration }}s
                    </small>
                </div>
            </div>
            {% endfor %}
        </div>
        {% endif %}
    </div>
    
    <!-- DAG Generator Button -->
    <button class="dag-generator-btn" onclick="openDagGenerator()" title="Create New DAG">
        <i class="fas fa-plus fa-lg"></i>
    </button>
    
    <!-- DAG Generator Modal -->
    <div class="modal fade" id="dagGeneratorModal" tabindex="-1">
        <div class="modal-dialog modal-lg">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title">DAG Generator</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <iframe src="/airflow/generator" style="width: 100%; height: 600px; border: none;"></iframe>
                </div>
            </div>
        </div>
    </div>
    
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        function triggerDag(dagId) {
            if (confirm(`Trigger DAG: ${dagId}?`)) {
                fetch(`/airflow/api/trigger/${dagId}`, {method: 'POST'})
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            alert('DAG triggered successfully');
                            location.reload();
                        } else {
                            alert('Error: ' + data.message);
                        }
                    });
            }
        }
        
        function toggleDag(dagId, isPaused) {
            const action = isPaused ? 'unpause' : 'pause';
            fetch(`/airflow/api/${action}/${dagId}`, {method: 'POST'})
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        location.reload();
                    } else {
                        alert('Error: ' + data.message);
                    }
                });
        }
        
        function viewDagDetails(dagId) {
            window.open(`/airflow/dag/${dagId}`, '_blank');
        }
        
        function viewDagGraph(dagId) {
            window.open(`${window.AIRFLOW_URL}/graph?dag_id=${dagId}`, '_blank');
        }
        
        function openDagGenerator() {
            const modal = new bootstrap.Modal(document.getElementById('dagGeneratorModal'));
            modal.show();
        }
        
        // Auto-refresh every 30 seconds
        setInterval(() => {
            fetch('/airflow/api/metrics')
                .then(response => response.json())
                .then(data => {
                    // Update metrics
                    document.querySelectorAll('.metric-value').forEach((el, idx) => {
                        const metrics = [data.total_dags, data.running_tasks, data.success_rate, data.failed_tasks];
                        el.textContent = metrics[idx];
                    });
                });
        }, 30000);
        
        window.AIRFLOW_URL = '{{ airflow_url }}';
    </script>
</body>
</html>
"""

class AirflowIntegration:
    """
    @HEREDOC
    ================================================================================
    AirflowIntegration Class
    
    Integrates Apache Airflow with BTHL web dashboard.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, app=None):
        self.app = app
        self.api_client = None
        self.setup_api_client()
        
        if app:
            self.init_app(app)
    
    def init_app(self, app):
        """Initialize Flask application"""
        app.register_blueprint(airflow_bp)
        self.setup_routes()
    
    def setup_api_client(self):
        """Setup Airflow API client"""
        configuration = Configuration()
        configuration.host = f"{AIRFLOW_BASE_URL}/api/v1"
        configuration.username = AIRFLOW_USERNAME
        configuration.password = AIRFLOW_PASSWORD
        self.api_client = ApiClient(configuration)
    
    def setup_routes(self):
        """Setup Airflow routes"""
        
        @airflow_bp.route('/')
        @login_required
        def dashboard():
            """Main Airflow dashboard"""
            try:
                # Get DAGs
                dag_api_instance = dag_api.DAGApi(self.api_client)
                dags_response = dag_api_instance.get_dags(limit=100)
                
                # Get metrics
                metrics = self.get_metrics()
                
                # Get running tasks
                running_tasks = self.get_running_tasks()
                
                # Process DAG data
                dags = []
                for dag in dags_response.dags:
                    dag_info = {
                        'dag_id': dag.dag_id,
                        'description': dag.description or 'No description',
                        'is_paused': dag.is_paused,
                        'schedule_interval': dag.schedule_interval.value if dag.schedule_interval else None,
                        'owners': dag.owners,
                        'last_run': self.get_last_run(dag.dag_id),
                        'next_run': dag.next_dagrun,
                        'recent_runs': self.get_recent_runs(dag.dag_id)
                    }
                    dags.append(dag_info)
                
                return render_template_string(
                    AIRFLOW_DASHBOARD_TEMPLATE,
                    dags=dags,
                    metrics=metrics,
                    running_tasks=running_tasks,
                    airflow_url=AIRFLOW_BASE_URL
                )
                
            except Exception as e:
                logging.error(f"Error loading Airflow dashboard: {e}")
                return f"Error: {str(e)}", 500
        
        @airflow_bp.route('/api/trigger/<dag_id>', methods=['POST'])
        @login_required
        def trigger_dag(dag_id):
            """Trigger a DAG run"""
            try:
                dag_run_api_instance = dag_run_api.DAGRunApi(self.api_client)
                
                # Create DAG run
                from airflow_client.client.model.dag_run import DAGRun
                dag_run = DAGRun(
                    dag_run_id=f"manual__{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                    logical_date=datetime.now()
                )
                
                result = dag_run_api_instance.post_dag_run(dag_id, dag_run)
                
                return jsonify({'success': True, 'run_id': result.dag_run_id})
                
            except Exception as e:
                return jsonify({'success': False, 'message': str(e)}), 500
        
        @airflow_bp.route('/api/pause/<dag_id>', methods=['POST'])
        @login_required
        def pause_dag(dag_id):
            """Pause a DAG"""
            return self._update_dag_state(dag_id, True)
        
        @airflow_bp.route('/api/unpause/<dag_id>', methods=['POST'])
        @login_required
        def unpause_dag(dag_id):
            """Unpause a DAG"""
            return self._update_dag_state(dag_id, False)
        
        @airflow_bp.route('/api/metrics')
        @login_required
        def get_metrics_api():
            """Get Airflow metrics"""
            return jsonify(self.get_metrics())
        
        @airflow_bp.route('/generator')
        @login_required
        def dag_generator():
            """DAG generator interface"""
            # Embed the DAG generator in an iframe or inline
            return """
            <html>
            <body style="margin: 0; padding: 20px; font-family: Arial;">
                <h3>Quick DAG Generator</h3>
                <form id="dagForm">
                    <div style="margin-bottom: 15px;">
                        <label>DAG ID:</label><br>
                        <input type="text" name="dag_id" required style="width: 100%; padding: 8px;">
                    </div>
                    <div style="margin-bottom: 15px;">
                        <label>Description:</label><br>
                        <textarea name="description" style="width: 100%; padding: 8px;" rows="3"></textarea>
                    </div>
                    <div style="margin-bottom: 15px;">
                        <label>Schedule:</label><br>
                        <select name="schedule" style="width: 100%; padding: 8px;">
                            <option value="@daily">Daily</option>
                            <option value="@hourly">Hourly</option>
                            <option value="@weekly">Weekly</option>
                            <option value="None">Manual</option>
                        </select>
                    </div>
                    <button type="submit" style="background: #667eea; color: white; padding: 10px 20px; border: none; border-radius: 5px; cursor: pointer;">
                        Generate DAG
                    </button>
                </form>
                <script>
                    document.getElementById('dagForm').onsubmit = function(e) {
                        e.preventDefault();
                        // Call DAG generator API
                        alert('DAG generation would be triggered here');
                        return false;
                    };
                </script>
            </body>
            </html>
            """
        
        @airflow_bp.route('/dag/<dag_id>')
        @login_required
        def dag_details(dag_id):
            """DAG details page"""
            try:
                dag_api_instance = dag_api.DAGApi(self.api_client)
                dag = dag_api_instance.get_dag(dag_id)
                
                # Get task instances
                task_api_instance = task_instance_api.TaskInstanceApi(self.api_client)
                tasks = task_api_instance.get_task_instances(
                    dag_id=dag_id,
                    limit=100
                )
                
                return render_template_string("""
                <html>
                <head>
                    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
                </head>
                <body>
                    <div class="container mt-4">
                        <h2>{{ dag.dag_id }}</h2>
                        <p>{{ dag.description }}</p>
                        
                        <h4>Tasks</h4>
                        <table class="table">
                            <thead>
                                <tr>
                                    <th>Task ID</th>
                                    <th>State</th>
                                    <th>Start Date</th>
                                    <th>End Date</th>
                                    <th>Duration</th>
                                </tr>
                            </thead>
                            <tbody>
                                {% for task in tasks.task_instances %}
                                <tr>
                                    <td>{{ task.task_id }}</td>
                                    <td>
                                        <span class="badge bg-{{ 'success' if task.state == 'success' else 'danger' if task.state == 'failed' else 'warning' }}">
                                            {{ task.state }}
                                        </span>
                                    </td>
                                    <td>{{ task.start_date }}</td>
                                    <td>{{ task.end_date }}</td>
                                    <td>{{ task.duration }}</td>
                                </tr>
                                {% endfor %}
                            </tbody>
                        </table>
                    </div>
                </body>
                </html>
                """, dag=dag, tasks=tasks)
                
            except Exception as e:
                return f"Error: {str(e)}", 500
    
    def _update_dag_state(self, dag_id: str, is_paused: bool) -> Dict[str, Any]:
        """Update DAG pause state"""
        try:
            dag_api_instance = dag_api.DAGApi(self.api_client)
            
            from airflow_client.client.model.dag import DAG
            dag_update = DAG(is_paused=is_paused)
            
            dag_api_instance.patch_dag(dag_id, dag_update)
            
            return jsonify({'success': True})
            
        except Exception as e:
            return jsonify({'success': False, 'message': str(e)}), 500
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get Airflow metrics"""
        try:
            dag_api_instance = dag_api.DAGApi(self.api_client)
            dags = dag_api_instance.get_dags()
            
            # Calculate metrics
            total_dags = dags.total_entries
            active_dags = sum(1 for d in dags.dags if not d.is_paused)
            
            # Get task instances
            task_api_instance = task_instance_api.TaskInstanceApi(self.api_client)
            tasks = task_api_instance.get_task_instances(
                state=['running', 'success', 'failed'],
                limit=1000
            )
            
            running_tasks = sum(1 for t in tasks.task_instances if t.state == 'running')
            failed_tasks = sum(1 for t in tasks.task_instances if t.state == 'failed')
            success_tasks = sum(1 for t in tasks.task_instances if t.state == 'success')
            
            total_tasks = success_tasks + failed_tasks
            success_rate = round((success_tasks / total_tasks * 100) if total_tasks > 0 else 100, 1)
            
            return {
                'total_dags': total_dags,
                'active_dags': active_dags,
                'running_tasks': running_tasks,
                'failed_tasks': failed_tasks,
                'success_rate': success_rate
            }
            
        except Exception as e:
            logging.error(f"Error getting metrics: {e}")
            return {
                'total_dags': 0,
                'active_dags': 0,
                'running_tasks': 0,
                'failed_tasks': 0,
                'success_rate': 0
            }
    
    def get_running_tasks(self) -> List[Dict[str, Any]]:
        """Get currently running tasks"""
        try:
            task_api_instance = task_instance_api.TaskInstanceApi(self.api_client)
            tasks = task_api_instance.get_task_instances(
                state=['running'],
                limit=50
            )
            
            running = []
            for task in tasks.task_instances:
                running.append({
                    'dag_id': task.dag_id,
                    'task_id': task.task_id,
                    'start_date': task.start_date.strftime('%H:%M:%S') if task.start_date else 'N/A',
                    'duration': int((datetime.now() - task.start_date).total_seconds()) if task.start_date else 0
                })
            
            return running
            
        except Exception as e:
            logging.error(f"Error getting running tasks: {e}")
            return []
    
    def get_last_run(self, dag_id: str) -> Optional[str]:
        """Get last run time for DAG"""
        try:
            dag_run_api_instance = dag_run_api.DAGRunApi(self.api_client)
            runs = dag_run_api_instance.get_dag_runs(
                dag_id=dag_id,
                limit=1,
                order_by='-execution_date'
            )
            
            if runs.dag_runs:
                return runs.dag_runs[0].execution_date.strftime('%Y-%m-%d %H:%M')
            return None
            
        except:
            return None
    
    def get_recent_runs(self, dag_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get recent runs for a DAG"""
        try:
            dag_run_api_instance = dag_run_api.DAGRunApi(self.api_client)
            runs = dag_run_api_instance.get_dag_runs(
                dag_id=dag_id,
                limit=limit,
                order_by='-execution_date'
            )
            
            recent = []
            for run in runs.dag_runs:
                status_colors = {
                    'success': 'success',
                    'failed': 'danger',
                    'running': 'primary',
                    'queued': 'warning'
                }
                
                recent.append({
                    'status': run.state,
                    'status_color': status_colors.get(run.state, 'secondary'),
                    'execution_date': run.execution_date.strftime('%m/%d %H:%M')
                })
            
            return recent
            
        except:
            return []

# Initialize integration when imported
airflow_integration = AirflowIntegration()

def init_airflow_integration(app):
    """Initialize Airflow integration with Flask app"""
    airflow_integration.init_app(app)
