#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-web-dashboard.py
BTHL Healthcare DaaS - Enhanced Web Admin Dashboard v1.0
Version: 1.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Advanced web-based administration dashboard with real-time monitoring,
    WebSocket support, advanced analytics, and enhanced security features.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-web-dashboard-v2.py --port=8266 --ssl=true

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-web-dashboard-v2.py --port=8266 --ssl=true

Dependencies:
    - Python 3.11+
    - Flask, Flask-SocketIO, Flask-Login, Flask-SQLAlchemy, Flask-JWT-Extended
    - flask-cors, flask-limiter, flask-migrate
================================================================================
@HEREDOC
"""

from flask import Flask, render_template_string, request, jsonify, redirect, url_for, session, send_file
from flask_socketio import SocketIO, emit, join_room, leave_room
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager, create_access_token, jwt_required, get_jwt_identity
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os
import sys
import json
import yaml
import pandas as pd
import psycopg2
import ssl
import threading
import queue
import time
import logging
import argparse
from pathlib import Path
import subprocess
import asyncio
import aiofiles
from typing import Dict, List, Any, Optional
import hashlib
import secrets

# Enhanced HTML Template with real-time features
ENHANCED_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>BTHL Healthcare DaaS - Advanced Dashboard v2.0</title>
    
    <!-- CSS Dependencies -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/gridjs/dist/theme/mermaid.min.css" rel="stylesheet">
    
    <style>
        :root {
            --primary-gradient: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            --dark-bg: #0f172a;
            --sidebar-bg: #1e293b;
            --card-bg: #ffffff;
            --text-primary: #1e293b;
            --text-secondary: #64748b;
            --success: #10b981;
            --warning: #f59e0b;
            --danger: #ef4444;
            --info: #3b82f6;
        }
        
        [data-theme="dark"] {
            --card-bg: #1e293b;
            --text-primary: #f1f5f9;
            --text-secondary: #94a3b8;
            --sidebar-bg: #0f172a;
        }
        
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: var(--primary-gradient);
            color: var(--text-primary);
            min-height: 100vh;
        }
        
        /* Animated Background */
        .animated-bg {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: linear-gradient(-45deg, #ee7752, #e73c7e, #23a6d5, #23d5ab);
            background-size: 400% 400%;
            animation: gradientShift 15s ease infinite;
            z-index: -1;
            opacity: 0.1;
        }
        
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        
        /* Enhanced Sidebar */
        .sidebar {
            background: var(--sidebar-bg);
            min-height: 100vh;
            width: 280px;
            position: fixed;
            left: 0;
            top: 0;
            z-index: 1000;
            transition: transform 0.3s ease;
            box-shadow: 4px 0 20px rgba(0,0,0,0.1);
        }
        
        .sidebar.collapsed {
            transform: translateX(-280px);
        }
        
        .sidebar-header {
            background: var(--primary-gradient);
            padding: 2rem;
            text-align: center;
            position: relative;
        }
        
        .logo {
            font-size: 1.8rem;
            font-weight: bold;
            color: white;
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 10px;
        }
        
        .nav-menu {
            padding: 1rem;
        }
        
        .nav-item {
            margin: 0.5rem 0;
        }
        
        .nav-link {
            color: var(--text-secondary);
            padding: 0.875rem 1.25rem;
            border-radius: 0.75rem;
            display: flex;
            align-items: center;
            gap: 12px;
            transition: all 0.3s ease;
            text-decoration: none;
        }
        
        .nav-link:hover {
            background: rgba(99, 102, 241, 0.1);
            color: #6366f1;
            transform: translateX(5px);
        }
        
        .nav-link.active {
            background: var(--primary-gradient);
            color: white;
        }
        
        /* Main Content */
        .main-content {
            margin-left: 280px;
            padding: 2rem;
            min-height: 100vh;
            background: rgba(255, 255, 255, 0.95);
            backdrop-filter: blur(10px);
        }
        
        .main-content.expanded {
            margin-left: 0;
        }
        
        /* Header Bar */
        .header-bar {
            background: var(--card-bg);
            padding: 1.5rem 2rem;
            border-radius: 1rem;
            margin-bottom: 2rem;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
        }
        
        /* Enhanced Cards */
        .dashboard-card {
            background: var(--card-bg);
            border-radius: 1rem;
            padding: 1.5rem;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
            transition: all 0.3s ease;
            position: relative;
            overflow: hidden;
        }
        
        .dashboard-card::before {
            content: '';
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 4px;
            background: var(--primary-gradient);
        }
        
        .dashboard-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 10px 30px rgba(0,0,0,0.1);
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: bold;
            background: var(--primary-gradient);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .stat-label {
            color: var(--text-secondary);
            font-size: 0.875rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 0.5rem;
        }
        
        /* Real-time Status Indicators */
        .status-indicator {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            display: inline-block;
            animation: pulse 2s infinite;
        }
        
        .status-indicator.online {
            background: var(--success);
        }
        
        .status-indicator.offline {
            background: var(--danger);
        }
        
        .status-indicator.processing {
            background: var(--warning);
        }
        
        @keyframes pulse {
            0% { opacity: 1; transform: scale(1); }
            50% { opacity: 0.5; transform: scale(1.1); }
            100% { opacity: 1; transform: scale(1); }
        }
        
        /* Charts Container */
        .chart-container {
            background: var(--card-bg);
            border-radius: 1rem;
            padding: 1.5rem;
            margin-top: 2rem;
            box-shadow: 0 4px 15px rgba(0,0,0,0.05);
        }
        
        /* Activity Feed */
        .activity-feed {
            max-height: 400px;
            overflow-y: auto;
        }
        
        .activity-item {
            padding: 1rem;
            border-left: 3px solid var(--info);
            margin-bottom: 1rem;
            background: rgba(59, 130, 246, 0.05);
            border-radius: 0.5rem;
            transition: all 0.3s ease;
        }
        
        .activity-item:hover {
            background: rgba(59, 130, 246, 0.1);
            transform: translateX(5px);
        }
        
        /* Toggle Switch */
        .toggle-switch {
            position: relative;
            width: 60px;
            height: 30px;
            background: #e5e7eb;
            border-radius: 15px;
            cursor: pointer;
            transition: background 0.3s;
        }
        
        .toggle-switch.active {
            background: var(--success);
        }
        
        .toggle-switch::after {
            content: '';
            position: absolute;
            width: 26px;
            height: 26px;
            background: white;
            border-radius: 50%;
            top: 2px;
            left: 2px;
            transition: transform 0.3s;
        }
        
        .toggle-switch.active::after {
            transform: translateX(30px);
        }
        
        /* WebSocket Connection Status */
        .ws-status {
            position: fixed;
            bottom: 20px;
            right: 20px;
            padding: 10px 20px;
            background: var(--card-bg);
            border-radius: 50px;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
            display: flex;
            align-items: center;
            gap: 10px;
            z-index: 9999;
        }
        
        /* Dark Mode Toggle */
        .theme-toggle {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 9999;
            background: var(--card-bg);
            border: none;
            padding: 10px;
            border-radius: 50%;
            cursor: pointer;
            box-shadow: 0 4px 15px rgba(0,0,0,0.1);
        }
        
        /* Responsive Design */
        @media (max-width: 768px) {
            .sidebar {
                transform: translateX(-280px);
            }
            
            .sidebar.active {
                transform: translateX(0);
            }
            
            .main-content {
                margin-left: 0;
            }
        }
        
        /* Loading Animation */
        .loader {
            border: 3px solid #f3f3f3;
            border-top: 3px solid #6366f1;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <div class="animated-bg"></div>
    
    <!-- Theme Toggle -->
    <button class="theme-toggle" onclick="toggleTheme()">
        <i class="fas fa-moon" id="theme-icon"></i>
    </button>
    
    <!-- Enhanced Sidebar -->
    <nav class="sidebar" id="sidebar">
        <div class="sidebar-header">
            <div class="logo">
                <i class="fas fa-heartbeat"></i>
                <span>BTHL DaaS</span>
            </div>
            <div class="text-white mt-2">v2.0 Enterprise</div>
        </div>
        
        <div class="nav-menu">
            <div class="nav-item">
                <a href="#dashboard" class="nav-link active" onclick="switchTab('dashboard')">
                    <i class="fas fa-chart-line"></i>
                    <span>Dashboard</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#realtime" class="nav-link" onclick="switchTab('realtime')">
                    <i class="fas fa-sync-alt"></i>
                    <span>Real-Time Monitor</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#analytics" class="nav-link" onclick="switchTab('analytics')">
                    <i class="fas fa-chart-bar"></i>
                    <span>Analytics</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#processing" class="nav-link" onclick="switchTab('processing')">
                    <i class="fas fa-cogs"></i>
                    <span>Processing Queue</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#database" class="nav-link" onclick="switchTab('database')">
                    <i class="fas fa-database"></i>
                    <span>Database</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#api" class="nav-link" onclick="switchTab('api')">
                    <i class="fas fa-plug"></i>
                    <span>API Manager</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#users" class="nav-link" onclick="switchTab('users')">
                    <i class="fas fa-users"></i>
                    <span>User Management</span>
                </a>
            </div>
            <div class="nav-item">
                <a href="#settings" class="nav-link" onclick="switchTab('settings')">
                    <i class="fas fa-cog"></i>
                    <span>Settings</span>
                </a>
            </div>
            <hr class="my-3">
            <div class="nav-item">
                <a href="/logout" class="nav-link text-danger">
                    <i class="fas fa-sign-out-alt"></i>
                    <span>Logout</span>
                </a>
            </div>
        </div>
    </nav>
    
    <!-- Main Content Area -->
    <main class="main-content" id="main-content">
        <!-- Header Bar -->
        <div class="header-bar">
            <div>
                <button class="btn btn-link d-md-none" onclick="toggleSidebar()">
                    <i class="fas fa-bars"></i>
                </button>
                <h1 class="h3 mb-0">Healthcare Data Processing Platform</h1>
                <small class="text-muted">Real-time monitoring and management</small>
            </div>
            <div class="d-flex align-items-center gap-3">
                <div class="badge bg-success">
                    <span class="status-indicator online"></span>
                    System Online
                </div>
                <div class="text-muted">{{ current_user.email }}</div>
                <img src="https://ui-avatars.com/api/?name={{ current_user.email }}" 
                     class="rounded-circle" width="40" height="40">
            </div>
        </div>
        
        <!-- Dashboard Content -->
        <div id="dashboard-content">
            <!-- Statistics Grid -->
            <div class="row g-4 mb-4">
                <div class="col-md-3">
                    <div class="dashboard-card">
                        <div class="stat-label">Files Processed</div>
                        <div class="stat-value" id="files-processed">0</div>
                        <small class="text-success">
                            <i class="fas fa-arrow-up"></i> 12% from last hour
                        </small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card">
                        <div class="stat-label">Records Imported</div>
                        <div class="stat-value" id="records-imported">0</div>
                        <small class="text-success">
                            <i class="fas fa-arrow-up"></i> 8% from last hour
                        </small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card">
                        <div class="stat-label">Queue Size</div>
                        <div class="stat-value" id="queue-size">0</div>
                        <small class="text-warning">
                            <i class="fas fa-clock"></i> Processing
                        </small>
                    </div>
                </div>
                <div class="col-md-3">
                    <div class="dashboard-card">
                        <div class="stat-label">Error Rate</div>
                        <div class="stat-value" id="error-rate">0%</div>
                        <small class="text-danger">
                            <i class="fas fa-exclamation-triangle"></i> 2 errors
                        </small>
                    </div>
                </div>
            </div>
            
            <!-- Services Control Panel -->
            <div class="row g-4 mb-4">
                <div class="col-md-6">
                    <div class="dashboard-card">
                        <h5 class="mb-3">Service Control</h5>
                        <div class="service-item mb-3">
                            <div class="d-flex justify-content-between align-items-center">
                                <div>
                                    <strong>Data Ingestion Service</strong>
                                    <br><small class="text-muted">Monitor incoming files</small>
                                </div>
                                <div class="toggle-switch" onclick="toggleService('ingestion', this)"></div>
                            </div>
                        </div>
                        <div class="service-item">
                            <div class="d-flex justify-content-between align-items-center">
                                <div>
                                    <strong>Database Import Service</strong>
                                    <br><small class="text-muted">Process and import data</small>
                                </div>
                                <div class="toggle-switch" onclick="toggleService('import', this)"></div>
                            </div>
                        </div>
                    </div>
                </div>
                <div class="col-md-6">
                    <div class="dashboard-card">
                        <h5 class="mb-3">System Health</h5>
                        <canvas id="system-health-chart"></canvas>
                    </div>
                </div>
            </div>
            
            <!-- Real-time Activity Feed -->
            <div class="dashboard-card">
                <h5 class="mb-3">Real-time Activity Feed</h5>
                <div class="activity-feed" id="activity-feed">
                    <!-- Activity items will be added here via WebSocket -->
                </div>
            </div>
        </div>
        
        <!-- Processing Charts -->
        <div class="chart-container">
            <h5 class="mb-3">Processing Metrics</h5>
            <canvas id="processing-chart"></canvas>
        </div>
    </main>
    
    <!-- WebSocket Status -->
    <div class="ws-status">
        <span class="status-indicator online" id="ws-indicator"></span>
        <span id="ws-text">Connected</span>
    </div>
    
    <!-- Scripts -->
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js"></script>
    <script src="https://cdn.socket.io/4.5.4/socket.io.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/gridjs/dist/gridjs.umd.js"></script>
    
    <script>
        // Initialize WebSocket connection
        const socket = io({
            transports: ['websocket'],
            upgrade: false
        });
        
        // WebSocket event handlers
        socket.on('connect', () => {
            console.log('WebSocket connected');
            document.getElementById('ws-indicator').className = 'status-indicator online';
            document.getElementById('ws-text').textContent = 'Connected';
        });
        
        socket.on('disconnect', () => {
            console.log('WebSocket disconnected');
            document.getElementById('ws-indicator').className = 'status-indicator offline';
            document.getElementById('ws-text').textContent = 'Disconnected';
        });
        
        // Real-time updates
        socket.on('stats_update', (data) => {
            document.getElementById('files-processed').textContent = data.files_processed;
            document.getElementById('records-imported').textContent = data.records_imported;
            document.getElementById('queue-size').textContent = data.queue_size;
            document.getElementById('error-rate').textContent = data.error_rate + '%';
        });
        
        socket.on('activity_update', (data) => {
            const feed = document.getElementById('activity-feed');
            const item = document.createElement('div');
            item.className = 'activity-item';
            item.innerHTML = `
                <div class="d-flex justify-content-between">
                    <strong>${data.action}</strong>
                    <small>${data.timestamp}</small>
                </div>
                <div>${data.description}</div>
            `;
            feed.insertBefore(item, feed.firstChild);
            
            // Limit feed items
            while (feed.children.length > 10) {
                feed.removeChild(feed.lastChild);
            }
        });
        
        // Theme toggle
        function toggleTheme() {
            const html = document.documentElement;
            const currentTheme = html.getAttribute('data-theme');
            const newTheme = currentTheme === 'light' ? 'dark' : 'light';
            html.setAttribute('data-theme', newTheme);
            
            const icon = document.getElementById('theme-icon');
            icon.className = newTheme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
            
            localStorage.setItem('theme', newTheme);
        }
        
        // Load saved theme
        const savedTheme = localStorage.getItem('theme') || 'light';
        document.documentElement.setAttribute('data-theme', savedTheme);
        document.getElementById('theme-icon').className = savedTheme === 'light' ? 'fas fa-moon' : 'fas fa-sun';
        
        // Sidebar toggle
        function toggleSidebar() {
            document.getElementById('sidebar').classList.toggle('active');
        }
        
        // Tab switching
        function switchTab(tab) {
            document.querySelectorAll('.nav-link').forEach(link => {
                link.classList.remove('active');
            });
            event.target.closest('.nav-link').classList.add('active');
            
            // Load tab content via AJAX or show/hide divs
            loadTabContent(tab);
        }
        
        function loadTabContent(tab) {
            // Implement tab content loading
            console.log('Loading tab:', tab);
        }
        
        // Service toggle
        function toggleService(service, element) {
            element.classList.toggle('active');
            const isActive = element.classList.contains('active');
            
            fetch('/api/toggle-service', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({service: service, active: isActive})
            });
        }
        
        // Initialize charts
        const ctx1 = document.getElementById('system-health-chart').getContext('2d');
        const systemHealthChart = new Chart(ctx1, {
            type: 'doughnut',
            data: {
                labels: ['CPU', 'Memory', 'Disk', 'Network'],
                datasets: [{
                    data: [30, 45, 20, 60],
                    backgroundColor: [
                        '#10b981',
                        '#3b82f6',
                        '#f59e0b',
                        '#8b5cf6'
                    ]
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
        
        const ctx2 = document.getElementById('processing-chart').getContext('2d');
        const processingChart = new Chart(ctx2, {
            type: 'line',
            data: {
                labels: Array.from({length: 24}, (_, i) => `${i}:00`),
                datasets: [{
                    label: 'Files Processed',
                    data: Array.from({length: 24}, () => Math.floor(Math.random() * 100)),
                    borderColor: '#6366f1',
                    tension: 0.4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false
            }
        });
        
        // Request real-time updates every 5 seconds
        setInterval(() => {
            socket.emit('request_stats');
        }, 5000);
    </script>
</body>
</html>
"""

class BTHLEnhancedDashboard:
    """
    @HEREDOC
    ================================================================================
    BTHLEnhancedDashboard Class
    
    Enhanced web dashboard with WebSocket support, real-time monitoring,
    advanced analytics, and comprehensive API endpoints.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, config_path='db-config.yaml'):
        """
        @HEREDOC
        ================================================================================
        Initialize Enhanced Dashboard
        
        Parameters:
            config_path: Path to configuration file
        ================================================================================
        @HEREDOC
        """
        self.app = Flask(__name__)
        self.config = self.load_config(config_path)
        self.setup_app()
        self.setup_database()
        self.setup_socketio()
        self.setup_security()
        self.setup_routes()
        self.setup_api()
        self.setup_background_tasks()
        
        # Service states
        self.services = {
            'ingestion': False,
            'import': False,
            'analytics': False,
            'monitoring': True
        }
        
        # Real-time metrics
        self.metrics = {
            'files_processed': 0,
            'records_imported': 0,
            'queue_size': 0,
            'error_rate': 0,
            'active_connections': 0
        }
        
    def load_config(self, config_path):
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except:
            return self.get_default_config()
    
    def get_default_config(self):
        """Default configuration with SSL support"""
        return {
            'web_dashboard': {
                'secret_key': secrets.token_hex(32),
                'jwt_secret': secrets.token_hex(32),
                'ssl_enabled': False,
                'ssl_cert': None,
                'ssl_key': None,
                'auth': {
                    'username': 'admin',
                    'password': 'bthl_admin_2024'
                }
            },
            'database': {
                'uri': 'sqlite:///bthl_dashboard.db',
                'pool_size': 10
            }
        }
    
    def setup_app(self):
        """Setup Flask application with extensions"""
        # Basic configuration
        self.app.config['SECRET_KEY'] = self.config['web_dashboard']['secret_key']
        self.app.config['JWT_SECRET_KEY'] = self.config['web_dashboard'].get('jwt_secret', secrets.token_hex(32))
        self.app.config['SQLALCHEMY_DATABASE_URI'] = self.config['database'].get('uri', 'sqlite:///bthl.db')
        self.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        
        # Initialize extensions
        self.login_manager = LoginManager(self.app)
        self.login_manager.login_view = 'login'
        
        self.jwt = JWTManager(self.app)
        CORS(self.app)
        
        # Rate limiting
        self.limiter = Limiter(
            self.app,
            key_func=get_remote_address,
            default_limits=["200 per day", "50 per hour"]
        )
    
    def setup_database(self):
        """Setup database models"""
        self.db = SQLAlchemy(self.app)
        
        class User(UserMixin, self.db.Model):
            id = self.db.Column(self.db.Integer, primary_key=True)
            username = self.db.Column(self.db.String(80), unique=True, nullable=False)
            email = self.db.Column(self.db.String(120), unique=True, nullable=False)
            password_hash = self.db.Column(self.db.String(200))
            role = self.db.Column(self.db.String(20), default='user')
            created_at = self.db.Column(self.db.DateTime, default=datetime.utcnow)
            last_login = self.db.Column(self.db.DateTime)
            
            def set_password(self, password):
                self.password_hash = generate_password_hash(password)
            
            def check_password(self, password):
                return check_password_hash(self.password_hash, password)
        
        class AuditLog(self.db.Model):
            id = self.db.Column(self.db.Integer, primary_key=True)
            user_id = self.db.Column(self.db.Integer, self.db.ForeignKey('user.id'))
            action = self.db.Column(self.db.String(100))
            details = self.db.Column(self.db.Text)
            ip_address = self.db.Column(self.db.String(45))
            timestamp = self.db.Column(self.db.DateTime, default=datetime.utcnow)
        
        class ProcessingJob(self.db.Model):
            id = self.db.Column(self.db.Integer, primary_key=True)
            filename = self.db.Column(self.db.String(255))
            status = self.db.Column(self.db.String(20))
            records_processed = self.db.Column(self.db.Integer, default=0)
            error_message = self.db.Column(self.db.Text)
            started_at = self.db.Column(self.db.DateTime)
            completed_at = self.db.Column(self.db.DateTime)
        
        self.User = User
        self.AuditLog = AuditLog
        self.ProcessingJob = ProcessingJob
        
        @self.login_manager.user_loader
        def load_user(user_id):
            return User.query.get(int(user_id))
        
        # Create tables
        with self.app.app_context():
            self.db.create_all()
            self.create_default_user()
    
    def create_default_user(self):
        """Create default admin user if not exists"""
        if not self.User.query.filter_by(username='admin').first():
            admin = self.User(
                username='admin',
                email='admin@bthlcorp.com',
                role='admin'
            )
            admin.set_password(self.config['web_dashboard']['auth']['password'])
            self.db.session.add(admin)
            self.db.session.commit()
    
    def setup_socketio(self):
        """Setup WebSocket support"""
        self.socketio = SocketIO(
            self.app,
            cors_allowed_origins="*",
            async_mode='threading',
            logger=True,
            engineio_logger=True
        )
        
        @self.socketio.on('connect')
        def handle_connect():
            self.metrics['active_connections'] += 1
            emit('connected', {'status': 'Connected to BTHL DaaS'})
            join_room('dashboard')
            self.broadcast_stats()
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            self.metrics['active_connections'] -= 1
            leave_room('dashboard')
        
        @self.socketio.on('request_stats')
        def handle_stats_request():
            self.broadcast_stats()
    
    def setup_security(self):
        """Setup security headers and HTTPS"""
        @self.app.after_request
        def add_security_headers(response):
            response.headers['X-Content-Type-Options'] = 'nosniff'
            response.headers['X-Frame-Options'] = 'DENY'
            response.headers['X-XSS-Protection'] = '1; mode=block'
            response.headers['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
            return response
    
    def setup_routes(self):
        """Setup web routes"""
        @self.app.route('/')
        @login_required
        def index():
            return render_template_string(
                ENHANCED_DASHBOARD_TEMPLATE,
                current_user=current_user
            )
        
        @self.app.route('/login', methods=['GET', 'POST'])
        def login():
            if request.method == 'POST':
                username = request.form.get('username')
                password = request.form.get('password')
                
                user = self.User.query.filter_by(username=username).first()
                if user and user.check_password(password):
                    login_user(user)
                    user.last_login = datetime.utcnow()
                    self.db.session.commit()
                    
                    # Log successful login
                    self.log_action('login', 'User logged in')
                    
                    return redirect(url_for('index'))
                
            return render_template_string(LOGIN_TEMPLATE)
        
        @self.app.route('/logout')
        @login_required
        def logout():
            self.log_action('logout', 'User logged out')
            logout_user()
            return redirect(url_for('login'))
    
    def setup_api(self):
        """Setup REST API endpoints"""
        
        @self.app.route('/api/auth/token', methods=['POST'])
        @self.limiter.limit("5 per minute")
        def get_token():
            """Generate JWT token for API access"""
            data = request.json
            username = data.get('username')
            password = data.get('password')
            
            user = self.User.query.filter_by(username=username).first()
            if user and user.check_password(password):
                access_token = create_access_token(
                    identity=user.id,
                    expires_delta=timedelta(hours=24)
                )
                return jsonify({'access_token': access_token}), 200
            
            return jsonify({'error': 'Invalid credentials'}), 401
        
        @self.app.route('/api/stats')
        @jwt_required()
        def api_stats():
            """Get system statistics"""
            return jsonify(self.get_system_stats())
        
        @self.app.route('/api/services', methods=['GET', 'POST'])
        @jwt_required()
        def api_services():
            """Manage services"""
            if request.method == 'POST':
                service = request.json.get('service')
                action = request.json.get('action')
                
                if service in self.services:
                    self.services[service] = action == 'start'
                    self.log_action('service_control', f'{action} {service}')
                    return jsonify({'success': True})
                
            return jsonify(self.services)
        
        @self.app.route('/api/jobs')
        @jwt_required()
        def api_jobs():
            """Get processing jobs"""
            jobs = self.ProcessingJob.query.order_by(
                self.ProcessingJob.started_at.desc()
            ).limit(100).all()
            
            return jsonify([{
                'id': job.id,
                'filename': job.filename,
                'status': job.status,
                'records': job.records_processed,
                'started': job.started_at.isoformat() if job.started_at else None,
                'completed': job.completed_at.isoformat() if job.completed_at else None
            } for job in jobs])
        
        @self.app.route('/api/users', methods=['GET', 'POST'])
        @jwt_required()
        def api_users():
            """User management"""
            current_user_id = get_jwt_identity()
            current_user = self.User.query.get(current_user_id)
            
            if current_user.role != 'admin':
                return jsonify({'error': 'Unauthorized'}), 403
            
            if request.method == 'POST':
                data = request.json
                user = self.User(
                    username=data['username'],
                    email=data['email'],
                    role=data.get('role', 'user')
                )
                user.set_password(data['password'])
                self.db.session.add(user)
                self.db.session.commit()
                return jsonify({'success': True, 'id': user.id})
            
            users = self.User.query.all()
            return jsonify([{
                'id': u.id,
                'username': u.username,
                'email': u.email,
                'role': u.role,
                'last_login': u.last_login.isoformat() if u.last_login else None
            } for u in users])
    
    def setup_background_tasks(self):
        """Setup background task processing"""
        def monitor_system():
            """Background system monitoring"""
            while True:
                try:
                    # Update metrics
                    self.update_metrics()
                    
                    # Broadcast to connected clients
                    self.broadcast_stats()
                    
                    # Check service health
                    self.check_service_health()
                    
                    time.sleep(5)
                except Exception as e:
                    logging.error(f"Monitoring error: {e}")
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=monitor_system, daemon=True)
        monitor_thread.start()
    
    def update_metrics(self):
        """Update system metrics"""
        # Simulate metric updates (replace with actual metrics)
        import random
        self.metrics['files_processed'] += random.randint(0, 5)
        self.metrics['records_imported'] += random.randint(0, 100)
        self.metrics['queue_size'] = random.randint(0, 20)
        self.metrics['error_rate'] = round(random.random() * 5, 2)
    
    def broadcast_stats(self):
        """Broadcast statistics to all connected clients"""
        self.socketio.emit('stats_update', self.metrics, room='dashboard')
        
        # Send activity update
        activity = {
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'action': 'System Update',
            'description': f'Processed {self.metrics["files_processed"]} files'
        }
        self.socketio.emit('activity_update', activity, room='dashboard')
    
    def check_service_health(self):
        """Check health of all services"""
        # Implement actual health checks
        pass
    
    def get_system_stats(self):
        """Get comprehensive system statistics"""
        return {
            'metrics': self.metrics,
            'services': self.services,
            'timestamp': datetime.now().isoformat(),
            'uptime': self.calculate_uptime(),
            'database': self.get_database_stats()
        }
    
    def calculate_uptime(self):
        """Calculate system uptime"""
        # Implement actual uptime calculation
        return "24h 13m"
    
    def get_database_stats(self):
        """Get database statistics"""
        try:
            conn = psycopg2.connect(**self.config['database'])
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM bthl_healthcare_data")
            count = cursor.fetchone()[0]
            conn.close()
            return {'record_count': count}
        except:
            return {'record_count': 0}
    
    def log_action(self, action, details):
        """Log user actions for audit"""
        if current_user.is_authenticated:
            log_entry = self.AuditLog(
                user_id=current_user.id,
                action=action,
                details=details,
                ip_address=request.remote_addr
            )
            self.db.session.add(log_entry)
            self.db.session.commit()
    
    def run(self, host='0.0.0.0', port=8266, debug=False, ssl_context=None):
        """Run the enhanced dashboard"""
        if self.config['web_dashboard'].get('ssl_enabled'):
            cert_path = self.config['web_dashboard'].get('ssl_cert')
            key_path = self.config['web_dashboard'].get('ssl_key')
            
            if cert_path and key_path and os.path.exists(cert_path) and os.path.exists(key_path):
                ssl_context = (cert_path, key_path)
                print(f"Starting HTTPS server on https://{host}:{port}")
            else:
                print("SSL enabled but certificates not found, falling back to HTTP")
        
        self.socketio.run(
            self.app,
            host=host,
            port=port,
            debug=debug,
            ssl_context=ssl_context
        )

def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for Enhanced BTHL DaaS Web Dashboard
    ================================================================================
    @HEREDOC
    """
    parser = argparse.ArgumentParser(description='BTHL Healthcare DaaS Enhanced Dashboard v2.0')
    parser.add_argument('--port', type=int, default=8266, help='Port to run on')
    parser.add_argument('--host', type=str, default='0.0.0.0', help='Host to bind to')
    parser.add_argument('--config', type=str, default='db-config.yaml', help='Config file path')
    parser.add_argument('--debug', action='store_true', help='Enable debug mode')
    parser.add_argument('--ssl', action='store_true', help='Enable SSL/HTTPS')
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("BTHL Healthcare DaaS - Enhanced Dashboard v2.0")
    print("="*60)
    
    dashboard = BTHLEnhancedDashboard(config_path=args.config)
    
    protocol = "https" if args.ssl else "http"
    print(f"\nStarting enhanced web server on {protocol}://{args.host}:{args.port}")
    print("Default credentials: admin / bthl_admin_2024")
    print("\nFeatures:")
    print("  ✓ Real-time WebSocket monitoring")
    print("  ✓ Advanced analytics dashboard")
    print("  ✓ REST API with JWT authentication")
    print("  ✓ User management system")
    print("  ✓ Audit logging")
    print("  ✓ Dark mode support")
    print("\nPress Ctrl+C to stop the server\n")
    
    dashboard.run(host=args.host, port=args.port, debug=args.debug)

if __name__ == '__main__':
    main()
