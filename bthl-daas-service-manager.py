#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-service-manager.py
BTHL Healthcare DaaS - Comprehensive Service Manager
Version: 2.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Complete service management system with file monitoring, queue processing,
    health checks, and integration with all BTHL DaaS components.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-service-manager.py --mode=all

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-service-manager.py --mode=all

Dependencies:
    - Python 3.11+
    - watchdog, asyncio, aiofiles, psycopg2, redis
================================================================================
@HEREDOC
"""

import os
import sys
import asyncio
import threading
import queue
import time
import logging
import yaml
import json
import hashlib
import shutil
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
import argparse
import signal
import subprocess
import psutil
import traceback

# File monitoring
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# Database and messaging
import psycopg2
from psycopg2 import pool
import redis

# HTTP client for API calls
import aiohttp
import requests

# Scheduling
import schedule

class BTHLServiceManager:
    """
    @HEREDOC
    ================================================================================
    BTHLServiceManager Class
    
    Comprehensive service management for BTHL Healthcare DaaS.
    Handles file monitoring, queue processing, health checks, and orchestration.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, config_path: str = "db-config.yaml"):
        """
        @HEREDOC
        ================================================================================
        Initialize Service Manager
        
        Parameters:
            config_path: Path to configuration file
        ================================================================================
        @HEREDOC
        """
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.setup_database_pool()
        self.setup_redis()
        
        # Service states
        self.services = {
            'file_monitor': False,
            'queue_processor': False,
            'health_checker': False,
            'scheduler': False,
            'api_server': False
        }
        
        # Processing queues
        self.file_queue = asyncio.Queue()
        self.processing_queue = asyncio.Queue()
        self.error_queue = asyncio.Queue()
        
        # Metrics
        self.metrics = {
            'files_detected': 0,
            'files_processed': 0,
            'files_failed': 0,
            'processing_time_avg': 0,
            'last_health_check': None
        }
        
        # Shutdown event
        self.shutdown_event = asyncio.Event()
        
    def load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                self.logger.info(f"Configuration loaded from {config_path}")
                return config
        except Exception as e:
            print(f"Error loading config: {e}")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """Return default configuration"""
        return {
            'ingestion': {
                'watch_directory': './data/incoming',
                'processed_directory': './data/processed',
                'error_directory': './data/errors',
                'file_patterns': ['*.xlsx', '*.xls', '*.csv'],
                'poll_interval': 60,
                'batch_size': 10
            },
            'processing': {
                'max_workers': 4,
                'timeout': 300,
                'retry_count': 3,
                'retry_delay': 60
            },
            'database': {
                'host': 'localhost',
                'port': 5432,
                'database': 'bthl_healthcare',
                'username': 'bthl_user',
                'password': 'bthl_password',
                'pool_size': 10
            },
            'redis': {
                'host': 'localhost',
                'port': 6379,
                'db': 0
            },
            'monitoring': {
                'health_check_interval': 60,
                'metrics_interval': 30,
                'alert_threshold': 5
            }
        }
    
    def setup_logging(self):
        """Setup comprehensive logging"""
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # Main logger
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.FileHandler('logs/service-manager.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        
        # Separate loggers for different components
        self.file_logger = logging.getLogger('file_monitor')
        self.process_logger = logging.getLogger('processor')
        self.health_logger = logging.getLogger('health')
    
    def setup_database_pool(self):
        """Setup PostgreSQL connection pool"""
        try:
            db_config = self.config['database']
            self.db_pool = psycopg2.pool.ThreadedConnectionPool(
                minconn=2,
                maxconn=db_config.get('pool_size', 10),
                host=db_config['host'],
                port=db_config['port'],
                database=db_config['database'],
                user=db_config['username'],
                password=db_config['password']
            )
            self.logger.info("Database connection pool established")
        except Exception as e:
            self.logger.error(f"Failed to create database pool: {e}")
            self.db_pool = None
    
    def setup_redis(self):
        """Setup Redis connection for message queue"""
        try:
            redis_config = self.config.get('redis', {})
            self.redis_client = redis.Redis(
                host=redis_config.get('host', 'localhost'),
                port=redis_config.get('port', 6379),
                db=redis_config.get('db', 0),
                decode_responses=True
            )
            self.redis_client.ping()
            self.logger.info("Redis connection established")
        except Exception as e:
            self.logger.warning(f"Redis not available: {e}")
            self.redis_client = None

class FileMonitor(FileSystemEventHandler):
    """
    @HEREDOC
    ================================================================================
    FileMonitor Class
    
    Monitors directory for new spreadsheet files and adds them to processing queue.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, manager: BTHLServiceManager):
        self.manager = manager
        self.config = manager.config['ingestion']
        self.watch_dir = Path(self.config['watch_directory'])
        self.processed_dir = Path(self.config['processed_directory'])
        self.error_dir = Path(self.config['error_directory'])
        
        # Create directories if they don't exist
        for directory in [self.watch_dir, self.processed_dir, self.error_dir]:
            directory.mkdir(parents=True, exist_ok=True)
        
        # File tracking
        self.processed_files = set()
        self.processing_files = set()
    
    def on_created(self, event):
        """Handle file creation event"""
        if not event.is_directory:
            self.process_file(event.src_path)
    
    def on_modified(self, event):
        """Handle file modification event"""
        if not event.is_directory:
            # Wait for file to be fully written
            time.sleep(0.5)
            self.process_file(event.src_path)
    
    def process_file(self, file_path: str):
        """Process detected file"""
        file_path = Path(file_path)
        
        # Check if file matches patterns
        patterns = self.config['file_patterns']
        if not any(file_path.match(pattern) for pattern in patterns):
            return
        
        # Check if already processed or processing
        if file_path.name in self.processed_files or file_path.name in self.processing_files:
            return
        
        # Verify file is complete (not being written)
        if not self.is_file_complete(file_path):
            return
        
        self.manager.file_logger.info(f"New file detected: {file_path}")
        self.processing_files.add(file_path.name)
        
        # Add to processing queue
        asyncio.run_coroutine_threadsafe(
            self.manager.file_queue.put({
                'path': str(file_path),
                'detected_at': datetime.now(),
                'size': file_path.stat().st_size,
                'hash': self.calculate_file_hash(file_path)
            }),
            asyncio.get_event_loop()
        )
        
        self.manager.metrics['files_detected'] += 1
    
    def is_file_complete(self, file_path: Path) -> bool:
        """Check if file writing is complete"""
        try:
            # Check if file size is stable
            size1 = file_path.stat().st_size
            time.sleep(0.5)
            size2 = file_path.stat().st_size
            
            if size1 != size2:
                return False
            
            # Try to open file exclusively
            with open(file_path, 'rb') as f:
                f.read(1)
            
            return True
        except:
            return False
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """Calculate file hash for deduplication"""
        hash_md5 = hashlib.md5()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

class QueueProcessor:
    """
    @HEREDOC
    ================================================================================
    QueueProcessor Class
    
    Processes files from the queue using the BTHL processing scripts.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, manager: BTHLServiceManager):
        self.manager = manager
        self.config = manager.config['processing']
        self.max_workers = self.config['max_workers']
        self.timeout = self.config['timeout']
    
    async def process_queue(self):
        """Main queue processing loop"""
        workers = []
        
        # Start worker tasks
        for i in range(self.max_workers):
            worker = asyncio.create_task(self.worker(f"Worker-{i+1}"))
            workers.append(worker)
        
        # Wait for shutdown or workers to complete
        await asyncio.gather(*workers, return_exceptions=True)
    
    async def worker(self, worker_id: str):
        """Worker task to process files from queue"""
        self.manager.process_logger.info(f"{worker_id} started")
        
        while not self.manager.shutdown_event.is_set():
            try:
                # Get file from queue with timeout
                file_info = await asyncio.wait_for(
                    self.manager.file_queue.get(),
                    timeout=5.0
                )
                
                self.manager.process_logger.info(f"{worker_id} processing: {file_info['path']}")
                
                # Process the file
                success = await self.process_file(file_info)
                
                if success:
                    self.manager.metrics['files_processed'] += 1
                    await self.move_file(file_info['path'], 'processed')
                else:
                    self.manager.metrics['files_failed'] += 1
                    await self.move_file(file_info['path'], 'error')
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                self.manager.process_logger.error(f"{worker_id} error: {e}")
                traceback.print_exc()
    
    async def process_file(self, file_info: Dict) -> bool:
        """Process a single file using BTHL scripts"""
        try:
            file_path = file_info['path']
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Prepare output paths
            output_excel = f"data/reports/combined_{timestamp}.xlsx"
            output_sql = f"sql/dump_{timestamp}.sql"
            
            # Build command
            cmd = [
                sys.executable,
                "bthl-daas-combine-spreadsheets.py",
                f"--spreadsheets=['{file_path}']",
                f"--outputfilename={output_excel}",
                f"--postgresql-data-dumpfile={output_sql}"
            ]
            
            # Execute processing script
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout
            )
            
            if process.returncode == 0:
                self.manager.process_logger.info(f"Successfully processed: {file_path}")
                
                # Import to PostgreSQL if SQL dump was created
                if os.path.exists(output_sql):
                    await self.import_to_database(output_sql)
                
                return True
            else:
                self.manager.process_logger.error(f"Processing failed: {stderr.decode()}")
                return False
                
        except asyncio.TimeoutError:
            self.manager.process_logger.error(f"Processing timeout: {file_path}")
            return False
        except Exception as e:
            self.manager.process_logger.error(f"Processing error: {e}")
            return False
    
    async def import_to_database(self, sql_file: str) -> bool:
        """Import SQL dump to database"""
        try:
            cmd = [
                sys.executable,
                "bthl-daas-import-spreadsheets2postgres.py",
                f"--sql-file={sql_file}"
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.manager.process_logger.info(f"Database import successful: {sql_file}")
                return True
            else:
                self.manager.process_logger.error(f"Database import failed: {stderr.decode()}")
                return False
                
        except Exception as e:
            self.manager.process_logger.error(f"Import error: {e}")
            return False
    
    async def move_file(self, file_path: str, destination: str):
        """Move file to processed or error directory"""
        try:
            source = Path(file_path)
            if destination == 'processed':
                dest_dir = Path(self.manager.config['ingestion']['processed_directory'])
            else:
                dest_dir = Path(self.manager.config['ingestion']['error_directory'])
            
            dest_path = dest_dir / source.name
            shutil.move(str(source), str(dest_path))
            self.manager.process_logger.info(f"Moved {source.name} to {destination}")
            
        except Exception as e:
            self.manager.process_logger.error(f"Failed to move file: {e}")

class HealthChecker:
    """
    @HEREDOC
    ================================================================================
    HealthChecker Class
    
    Performs health checks on all system components and services.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, manager: BTHLServiceManager):
        self.manager = manager
        self.config = manager.config['monitoring']
        self.check_interval = self.config['health_check_interval']
        self.alert_threshold = self.config['alert_threshold']
        self.failure_count = {}
    
    async def run_health_checks(self):
        """Main health check loop"""
        while not self.manager.shutdown_event.is_set():
            try:
                health_status = await self.check_all_components()
                self.manager.metrics['last_health_check'] = datetime.now()
                
                # Log health status
                self.manager.health_logger.info(f"Health check: {health_status}")
                
                # Send to monitoring dashboard
                await self.send_health_metrics(health_status)
                
                # Check for alerts
                await self.check_alerts(health_status)
                
                await asyncio.sleep(self.check_interval)
                
            except Exception as e:
                self.manager.health_logger.error(f"Health check error: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def check_all_components(self) -> Dict[str, Any]:
        """Check health of all components"""
        health_status = {
            'timestamp': datetime.now().isoformat(),
            'components': {}
        }
        
        # Check database
        health_status['components']['database'] = await self.check_database()
        
        # Check Redis
        health_status['components']['redis'] = await self.check_redis()
        
        # Check disk space
        health_status['components']['disk'] = await self.check_disk_space()
        
        # Check memory usage
        health_status['components']['memory'] = await self.check_memory()
        
        # Check processing queue
        health_status['components']['queue'] = await self.check_queue()
        
        # Check web dashboard
        health_status['components']['dashboard'] = await self.check_dashboard()
        
        # Overall status
        all_healthy = all(
            comp.get('healthy', False) 
            for comp in health_status['components'].values()
        )
        health_status['overall'] = 'healthy' if all_healthy else 'degraded'
        
        return health_status
    
    async def check_database(self) -> Dict[str, Any]:
        """Check database connectivity and performance"""
        try:
            conn = self.manager.db_pool.getconn()
            cursor = conn.cursor()
            
            # Test query
            start_time = time.time()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            query_time = time.time() - start_time
            
            # Get database size
            cursor.execute("""
                SELECT pg_database_size(current_database()) as size,
                       (SELECT count(*) FROM pg_stat_activity) as connections
            """)
            db_info = cursor.fetchone()
            
            cursor.close()
            self.manager.db_pool.putconn(conn)
            
            return {
                'healthy': True,
                'response_time': query_time,
                'size_bytes': db_info[0],
                'active_connections': db_info[1]
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e)
            }
    
    async def check_redis(self) -> Dict[str, Any]:
        """Check Redis connectivity"""
        try:
            if not self.manager.redis_client:
                return {'healthy': False, 'error': 'Redis not configured'}
            
            start_time = time.time()
            self.manager.redis_client.ping()
            response_time = time.time() - start_time
            
            info = self.manager.redis_client.info()
            
            return {
                'healthy': True,
                'response_time': response_time,
                'used_memory': info.get('used_memory_human', 'N/A'),
                'connected_clients': info.get('connected_clients', 0)
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e)
            }
    
    async def check_disk_space(self) -> Dict[str, Any]:
        """Check available disk space"""
        try:
            usage = psutil.disk_usage('/')
            
            return {
                'healthy': usage.percent < 90,
                'total_gb': usage.total / (1024**3),
                'used_gb': usage.used / (1024**3),
                'free_gb': usage.free / (1024**3),
                'percent_used': usage.percent
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e)
            }
    
    async def check_memory(self) -> Dict[str, Any]:
        """Check memory usage"""
        try:
            memory = psutil.virtual_memory()
            
            return {
                'healthy': memory.percent < 90,
                'total_gb': memory.total / (1024**3),
                'available_gb': memory.available / (1024**3),
                'percent_used': memory.percent
            }
            
        except Exception as e:
            return {
                'healthy': False,
                'error': str(e)
            }
    
    async def check_queue(self) -> Dict[str, Any]:
        """Check processing queue status"""
        return {
            'healthy': True,
            'file_queue_size': self.manager.file_queue.qsize(),
            'processing_queue_size': self.manager.processing_queue.qsize(),
            'error_queue_size': self.manager.error_queue.qsize()
        }
    
    async def check_dashboard(self) -> Dict[str, Any]:
        """Check web dashboard availability"""
        try:
            async with aiohttp.ClientSession() as session:
                url = "http://localhost:8266/api/stats"
                async with session.get(url, timeout=5) as response:
                    return {
                        'healthy': response.status == 200,
                        'status_code': response.status
                    }
        except:
            return {
                'healthy': False,
                'error': 'Dashboard not responding'
            }
    
    async def send_health_metrics(self, health_status: Dict):
        """Send health metrics to monitoring dashboard"""
        if self.manager.redis_client:
            try:
                self.manager.redis_client.publish(
                    'health_metrics',
                    json.dumps(health_status)
                )
            except:
                pass
    
    async def check_alerts(self, health_status: Dict):
        """Check for alert conditions"""
        for component, status in health_status['components'].items():
            if not status.get('healthy', False):
                # Track failure count
                if component not in self.failure_count:
                    self.failure_count[component] = 0
                self.failure_count[component] += 1
                
                # Send alert if threshold exceeded
                if self.failure_count[component] >= self.alert_threshold:
                    await self.send_alert(component, status)
            else:
                # Reset failure count
                self.failure_count[component] = 0
    
    async def send_alert(self, component: str, status: Dict):
        """Send alert notification"""
        alert_message = f"ALERT: {component} is unhealthy - {status.get('error', 'Unknown error')}"
        self.manager.health_logger.error(alert_message)
        
        # Send email/Slack notification (implement as needed)
        # await self.send_email_alert(alert_message)
        # await self.send_slack_alert(alert_message)

class ServiceOrchestrator:
    """
    @HEREDOC
    ================================================================================
    ServiceOrchestrator Class
    
    Main orchestrator that manages all services and coordinates their operation.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self):
        self.manager = BTHLServiceManager()
        self.file_monitor = FileMonitor(self.manager)
        self.queue_processor = QueueProcessor(self.manager)
        self.health_checker = HealthChecker(self.manager)
        self.observer = None
        
    async def start(self, mode: str = 'all'):
        """Start services based on mode"""
        self.manager.logger.info(f"Starting BTHL Service Manager in {mode} mode")
        
        tasks = []
        
        if mode in ['all', 'monitor']:
            # Start file monitoring
            self.start_file_monitor()
            self.manager.services['file_monitor'] = True
        
        if mode in ['all', 'processor']:
            # Start queue processor
            tasks.append(asyncio.create_task(self.queue_processor.process_queue()))
            self.manager.services['queue_processor'] = True
        
        if mode in ['all', 'health']:
            # Start health checker
            tasks.append(asyncio.create_task(self.health_checker.run_health_checks()))
            self.manager.services['health_checker'] = True
        
        if mode in ['all', 'scheduler']:
            # Start scheduler
            tasks.append(asyncio.create_task(self.run_scheduler()))
            self.manager.services['scheduler'] = True
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.handle_shutdown)
        signal.signal(signal.SIGTERM, self.handle_shutdown)
        
        # Wait for shutdown
        await self.manager.shutdown_event.wait()
        
        # Cancel all tasks
        for task in tasks:
            task.cancel()
        
        # Wait for tasks to complete
        await asyncio.gather(*tasks, return_exceptions=True)
        
        # Stop file monitor
        if self.observer:
            self.observer.stop()
            self.observer.join()
        
        self.manager.logger.info("Service Manager shutdown complete")
    
    def start_file_monitor(self):
        """Start file system monitoring"""
        self.observer = Observer()
        self.observer.schedule(
            self.file_monitor,
            str(self.file_monitor.watch_dir),
            recursive=False
        )
        self.observer.start()
        self.manager.logger.info(f"File monitoring started on {self.file_monitor.watch_dir}")
    
    async def run_scheduler(self):
        """Run scheduled tasks"""
        # Schedule periodic tasks
        schedule.every(1).hours.do(self.cleanup_old_files)
        schedule.every(6).hours.do(self.generate_reports)
        schedule.every(1).days.do(self.backup_database)
        
        while not self.manager.shutdown_event.is_set():
            schedule.run_pending()
            await asyncio.sleep(60)
    
    def cleanup_old_files(self):
        """Clean up old processed files"""
        self.manager.logger.info("Running cleanup task")
        # Implement cleanup logic
    
    def generate_reports(self):
        """Generate periodic reports"""
        self.manager.logger.info("Generating reports")
        # Implement report generation
    
    def backup_database(self):
        """Backup database"""
        self.manager.logger.info("Running database backup")
        # Implement backup logic
    
    def handle_shutdown(self, signum, frame):
        """Handle shutdown signals"""
        self.manager.logger.info(f"Shutdown signal received: {signum}")
        self.manager.shutdown_event.set()

async def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for BTHL Service Manager
    ================================================================================
    @HEREDOC
    """
    parser = argparse.ArgumentParser(description='BTHL Healthcare DaaS Service Manager')
    parser.add_argument(
        '--mode',
        choices=['all', 'monitor', 'processor', 'health', 'scheduler'],
        default='all',
        help='Service mode to run'
    )
    parser.add_argument('--config', default='db-config.yaml', help='Configuration file')
    
    args = parser.parse_args()
    
    print("="*60)
    print("BTHL Healthcare DaaS - Service Manager v2.0")
    print("="*60)
    print(f"\nStarting in {args.mode} mode")
    print("\nServices:")
    if args.mode in ['all', 'monitor']:
        print("  ✓ File Monitoring")
    if args.mode in ['all', 'processor']:
        print("  ✓ Queue Processing")
    if args.mode in ['all', 'health']:
        print("  ✓ Health Checking")
    if args.mode in ['all', 'scheduler']:
        print("  ✓ Task Scheduling")
    print("\nPress Ctrl+C to stop\n")
    
    orchestrator = ServiceOrchestrator()
    await orchestrator.start(args.mode)

if __name__ == '__main__':
    asyncio.run(main())
