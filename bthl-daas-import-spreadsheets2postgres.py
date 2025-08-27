#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-import-spreadsheets2postgres.py
BTHL Healthcare DaaS - PostgreSQL Data Importer
Version: 1.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Script for importing SQL dump files into PostgreSQL database.
    Handles connection management, transaction control, and error handling.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-import-spreadsheets2postgres.py --sql-file="C:\Users\@bthlcorp\spreadsheet_data_20240101_120000.sql"

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-import-spreadsheets2postgres.py --sql-file="/var/data/spreadsheet_data_20240101_120000.sql"

Dependencies:
    - Python 3.11+
    - psycopg2-binary, pyyaml
================================================================================
@HEREDOC
"""

import argparse
import os
import sys
import logging
import yaml
import psycopg2
from psycopg2 import sql
from datetime import datetime
from pathlib import Path
import traceback
import re

class BTHLPostgreSQLImporter:
    """
    @HEREDOC
    ================================================================================
    BTHLPostgreSQLImporter Class
    
    Handles importing SQL dump files into PostgreSQL database.
    Manages database connections, transactions, and error handling.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, config_path: str = "db-config.yaml"):
        """
        @HEREDOC
        ================================================================================
        Initialize the PostgreSQL Importer
        
        Parameters:
            config_path: Path to the configuration YAML file
        ================================================================================
        @HEREDOC
        """
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.connection = None
        self.cursor = None
        
    def load_config(self, config_path: str) -> dict:
        """
        @HEREDOC
        ================================================================================
        Load configuration from YAML file
        
        Parameters:
            config_path: Path to the configuration file
            
        Returns:
            Dictionary containing configuration settings
        ================================================================================
        @HEREDOC
        """
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                return config
        except FileNotFoundError:
            self.logger.warning(f"Config file {config_path} not found. Using defaults.")
            return self.get_default_config()
    
    def get_default_config(self) -> dict:
        """
        @HEREDOC
        ================================================================================
        Return default configuration if config file is not found
        
        Returns:
            Dictionary with default configuration settings
        ================================================================================
        @HEREDOC
        """
        return {
            'database': {
                'host': 'localhost',
                'port': 5432,
                'database': 'bthl_healthcare',
                'username': 'bthl_user',
                'password': 'bthl_password'
            },
            'logging': {
                'level': 'INFO',
                'file': 'bthl-daas-import.log'
            },
            'import': {
                'batch_size': 1000,
                'transaction_size': 5000,
                'encoding': 'utf-8'
            }
        }
    
    def setup_logging(self):
        """
        @HEREDOC
        ================================================================================
        Setup logging configuration based on config settings
        ================================================================================
        @HEREDOC
        """
        log_config = self.config.get('logging', {})
        log_level = log_config.get('level', 'INFO')
        log_file = log_config.get('file', 'bthl-daas-import.log')
        
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def connect_database(self) -> bool:
        """
        @HEREDOC
        ================================================================================
        Establish connection to PostgreSQL database
        
        Returns:
            True if connection successful, False otherwise
        ================================================================================
        @HEREDOC
        """
        db_config = self.config.get('database', {})
        
        try:
            self.connection = psycopg2.connect(
                host=db_config.get('host', 'localhost'),
                port=db_config.get('port', 5432),
                database=db_config.get('database', 'bthl_healthcare'),
                user=db_config.get('username', 'bthl_user'),
                password=db_config.get('password', 'bthl_password')
            )
            self.cursor = self.connection.cursor()
            self.logger.info("Successfully connected to PostgreSQL database")
            return True
            
        except psycopg2.Error as e:
            self.logger.error(f"Database connection failed: {str(e)}")
            return False
    
    def disconnect_database(self):
        """
        @HEREDOC
        ================================================================================
        Close database connection and cursor
        ================================================================================
        @HEREDOC
        """
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        self.logger.info("Database connection closed")
    
    def validate_sql_file(self, filepath: str) -> bool:
        """
        @HEREDOC
        ================================================================================
        Validate SQL file exists and is readable
        
        Parameters:
            filepath: Path to SQL file
            
        Returns:
            True if file is valid, False otherwise
        ================================================================================
        @HEREDOC
        """
        if not os.path.exists(filepath):
            self.logger.error(f"SQL file not found: {filepath}")
            return False
        
        if not os.access(filepath, os.R_OK):
            self.logger.error(f"SQL file not readable: {filepath}")
            return False
        
        # Check file size
        file_size = os.path.getsize(filepath)
        if file_size == 0:
            self.logger.error(f"SQL file is empty: {filepath}")
            return False
        
        self.logger.info(f"SQL file validated: {filepath} ({file_size:,} bytes)")
        return True
    
    def parse_sql_statements(self, sql_content: str) -> list:
        """
        @HEREDOC
        ================================================================================
        Parse SQL content into individual statements
        
        Parameters:
            sql_content: Raw SQL content
            
        Returns:
            List of SQL statements
        ================================================================================
        @HEREDOC
        """
        # Remove comments
        sql_content = re.sub(r'--.*?\n', '\n', sql_content)
        sql_content = re.sub(r'/\*.*?\*/', '', sql_content, flags=re.DOTALL)
        
        # Split by semicolon but not within strings
        statements = []
        current_statement = []
        in_string = False
        escape_next = False
        
        for char in sql_content:
            if escape_next:
                current_statement.append(char)
                escape_next = False
                continue
            
            if char == '\\':
                escape_next = True
                current_statement.append(char)
                continue
            
            if char == "'":
                in_string = not in_string
            
            if char == ';' and not in_string:
                statement = ''.join(current_statement).strip()
                if statement:
                    statements.append(statement)
                current_statement = []
            else:
                current_statement.append(char)
        
        # Add last statement if exists
        statement = ''.join(current_statement).strip()
        if statement:
            statements.append(statement)
        
        return statements
    
    def execute_sql_file(self, filepath: str, batch_mode: bool = True) -> bool:
        """
        @HEREDOC
        ================================================================================
        Execute SQL statements from file
        
        Parameters:
            filepath: Path to SQL file
            batch_mode: Whether to execute in batch mode for better performance
            
        Returns:
            True if execution successful, False otherwise
        ================================================================================
        @HEREDOC
        """
        try:
            # Read SQL file
            with open(filepath, 'r', encoding='utf-8') as f:
                sql_content = f.read()
            
            # Parse statements
            statements = self.parse_sql_statements(sql_content)
            total_statements = len(statements)
            
            self.logger.info(f"Found {total_statements} SQL statements to execute")
            
            # Execute statements
            executed = 0
            failed = 0
            batch_size = self.config.get('import', {}).get('batch_size', 1000)
            
            # Begin transaction
            self.connection.autocommit = False
            
            for i, statement in enumerate(statements, 1):
                try:
                    self.cursor.execute(statement)
                    executed += 1
                    
                    # Commit periodically for large imports
                    if batch_mode and i % batch_size == 0:
                        self.connection.commit()
                        self.logger.info(f"Progress: {i}/{total_statements} statements executed")
                    
                except psycopg2.Error as e:
                    failed += 1
                    self.logger.error(f"Failed to execute statement {i}: {str(e)}")
                    self.logger.debug(f"Failed statement: {statement[:100]}...")
                    
                    # Rollback and continue
                    self.connection.rollback()
                    
                    if failed > 100:  # Stop if too many failures
                        self.logger.error("Too many failures, aborting import")
                        return False
            
            # Final commit
            self.connection.commit()
            
            self.logger.info(f"Import completed: {executed} successful, {failed} failed")
            return failed == 0
            
        except Exception as e:
            self.logger.error(f"Error executing SQL file: {str(e)}")
            traceback.print_exc()
            if self.connection:
                self.connection.rollback()
            return False
    
    def verify_import(self, table_name: str = "bthl_healthcare_data") -> dict:
        """
        @HEREDOC
        ================================================================================
        Verify data was imported successfully
        
        Parameters:
            table_name: Name of the table to verify
            
        Returns:
            Dictionary with verification results
        ================================================================================
        @HEREDOC
        """
        results = {
            'table_exists': False,
            'row_count': 0,
            'column_count': 0,
            'columns': []
        }
        
        try:
            # Check if table exists
            self.cursor.execute("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = %s
                )
            """, (table_name,))
            
            results['table_exists'] = self.cursor.fetchone()[0]
            
            if results['table_exists']:
                # Get row count
                self.cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                results['row_count'] = self.cursor.fetchone()[0]
                
                # Get column information
                self.cursor.execute("""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_name = %s
                    ORDER BY ordinal_position
                """, (table_name,))
                
                columns = self.cursor.fetchall()
                results['columns'] = [col[0] for col in columns]
                results['column_count'] = len(results['columns'])
                
                self.logger.info(f"Verification successful: {results['row_count']} rows in {table_name}")
            else:
                self.logger.warning(f"Table {table_name} does not exist")
            
        except psycopg2.Error as e:
            self.logger.error(f"Verification failed: {str(e)}")
        
        return results

def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for the BTHL DaaS PostgreSQL Importer
    
    Handles command-line arguments and orchestrates the import process
    ================================================================================
    @HEREDOC
    """
    parser = argparse.ArgumentParser(
        description='BTHL Healthcare DaaS - PostgreSQL Data Importer'
    )
    
    parser.add_argument(
        '--sql-file',
        type=str,
        required=True,
        help='Path to SQL dump file to import'
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default='db-config.yaml',
        help='Configuration file path'
    )
    
    parser.add_argument(
        '--verify',
        action='store_true',
        help='Verify import after completion'
    )
    
    parser.add_argument(
        '--batch-mode',
        type=lambda x: x.lower() == 'true',
        default=True,
        help='Use batch mode for better performance'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("BTHL Healthcare DaaS - PostgreSQL Importer")
    print("="*60)
    
    # Initialize importer
    importer = BTHLPostgreSQLImporter(config_path=args.config)
    
    # Validate SQL file
    if not importer.validate_sql_file(args.sql_file):
        print("Error: Invalid SQL file")
        sys.exit(1)
    
    # Connect to database
    print("\nConnecting to PostgreSQL database...")
    if not importer.connect_database():
        print("Error: Failed to connect to database")
        sys.exit(1)
    
    print("✓ Database connected successfully")
    
    # Execute SQL file
    print(f"\nImporting data from: {args.sql_file}")
    print("This may take a while for large files...")
    
    if importer.execute_sql_file(args.sql_file, batch_mode=args.batch_mode):
        print("✓ Data import completed successfully")
        
        # Verify if requested
        if args.verify:
            print("\nVerifying imported data...")
            results = importer.verify_import()
            
            if results['table_exists']:
                print(f"✓ Table verified:")
                print(f"  - Rows: {results['row_count']:,}")
                print(f"  - Columns: {results['column_count']}")
                if len(results['columns']) <= 10:
                    print(f"  - Column names: {', '.join(results['columns'])}")
            else:
                print("✗ Table verification failed")
    else:
        print("✗ Data import failed")
    
    # Disconnect
    importer.disconnect_database()
    
    print("\n" + "="*60)
    print("Import process complete!")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
