#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-combine-spreadsheets.py
BTHL Healthcare DaaS - Spreadsheet Combiner and PostgreSQL Exporter
Version: 1.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Main script for combining multiple Excel spreadsheets into a single file
    and generating PostgreSQL dump files for data import.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-combine-spreadsheets.py --spreadsheets="['file1.xls','file2.xls']" --outputfilename="output.xls" --dry-run=true

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-combine-spreadsheets.py --spreadsheets="['file1.xls','file2.xls']" --outputfilename="output.xls" --dry-run=true

Dependencies:
    - Python 3.11+
    - pandas, openpyxl, xlrd, xlwt, psycopg2, pyyaml
================================================================================
@HEREDOC
"""

import argparse
import json
import os
import sys
import logging
import yaml
import pandas as pd
import psycopg2
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import warnings
import traceback

# Suppress openpyxl warnings
warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')

class BTHLDaaSCombiner:
    """
    @HEREDOC
    ================================================================================
    BTHLDaaSCombiner Class
    
    Main class for handling spreadsheet combination and PostgreSQL export.
    Manages the entire workflow from file reading to data export.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, config_path: str = "db-config.yaml"):
        """
        @HEREDOC
        ================================================================================
        Initialize the BTHL DaaS Combiner
        
        Parameters:
            config_path: Path to the configuration YAML file
        ================================================================================
        @HEREDOC
        """
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.combined_data = None
        self.schema_info = {}
        
    def load_config(self, config_path: str) -> Dict[str, Any]:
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
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"Warning: {config_path} not found. Using default configuration.")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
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
                'file': 'bthl-daas.log'
            },
            'processing': {
                'batch_size': 1000,
                'encoding': 'utf-8'
            },
            'odbc': {
                'driver': 'PostgreSQL Unicode'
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
        log_level = self.config.get('logging', {}).get('level', 'INFO')
        log_file = self.config.get('logging', {}).get('file', 'bthl-daas.log')
        
        logging.basicConfig(
            level=getattr(logging, log_level),
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def parse_spreadsheets(self, spreadsheet_list: List[str]) -> List[pd.DataFrame]:
        """
        @HEREDOC
        ================================================================================
        Parse multiple spreadsheets and return list of DataFrames
        
        Parameters:
            spreadsheet_list: List of spreadsheet file paths
            
        Returns:
            List of pandas DataFrames
        ================================================================================
        @HEREDOC
        """
        dataframes = []
        
        for filepath in spreadsheet_list:
            self.logger.info(f"Processing: {filepath}")
            
            if not os.path.exists(filepath):
                self.logger.error(f"File not found: {filepath}")
                continue
            
            try:
                # Detect file format and read accordingly
                file_ext = Path(filepath).suffix.lower()
                
                if file_ext in ['.xlsx', '.xlsm']:
                    df = pd.read_excel(filepath, engine='openpyxl')
                elif file_ext == '.xls':
                    df = pd.read_excel(filepath, engine='xlrd')
                elif file_ext == '.csv':
                    df = pd.read_csv(filepath)
                else:
                    self.logger.warning(f"Unsupported file format: {file_ext}")
                    continue
                
                # Store metadata
                self.analyze_schema(df, filepath)
                dataframes.append(df)
                self.logger.info(f"Successfully loaded {len(df)} rows from {filepath}")
                
            except Exception as e:
                self.logger.error(f"Error reading {filepath}: {str(e)}")
                traceback.print_exc()
        
        return dataframes
    
    def analyze_schema(self, df: pd.DataFrame, source_file: str):
        """
        @HEREDOC
        ================================================================================
        Analyze DataFrame schema and store metadata
        
        Parameters:
            df: DataFrame to analyze
            source_file: Source file path for reference
        ================================================================================
        @HEREDOC
        """
        schema = {
            'columns': list(df.columns),
            'dtypes': {col: str(dtype) for col, dtype in df.dtypes.items()},
            'row_count': len(df),
            'source': source_file
        }
        
        if source_file not in self.schema_info:
            self.schema_info[source_file] = schema
    
    def combine_dataframes(self, dataframes: List[pd.DataFrame]) -> pd.DataFrame:
        """
        @HEREDOC
        ================================================================================
        Combine multiple DataFrames into a single DataFrame
        
        Parameters:
            dataframes: List of DataFrames to combine
            
        Returns:
            Combined DataFrame
        ================================================================================
        @HEREDOC
        """
        if not dataframes:
            self.logger.warning("No dataframes to combine")
            return pd.DataFrame()
        
        try:
            # Concatenate all dataframes
            combined = pd.concat(dataframes, ignore_index=True, sort=False)
            self.logger.info(f"Combined {len(dataframes)} spreadsheets into {len(combined)} total rows")
            return combined
        except Exception as e:
            self.logger.error(f"Error combining dataframes: {str(e)}")
            raise
    
    def generate_postgresql_schema(self, df: pd.DataFrame, table_name: str = "bthl_healthcare_data") -> str:
        """
        @HEREDOC
        ================================================================================
        Generate PostgreSQL CREATE TABLE and INSERT statements
        
        Parameters:
            df: DataFrame to convert to SQL
            table_name: Name for the PostgreSQL table
            
        Returns:
            SQL schema and insert statements as string
        ================================================================================
        @HEREDOC
        """
        sql_statements = []
        
        # Map pandas dtypes to PostgreSQL types
        type_mapping = {
            'int64': 'BIGINT',
            'int32': 'INTEGER',
            'int16': 'SMALLINT',
            'float64': 'DOUBLE PRECISION',
            'float32': 'REAL',
            'object': 'TEXT',
            'bool': 'BOOLEAN',
            'datetime64[ns]': 'TIMESTAMP',
            'timedelta64[ns]': 'INTERVAL'
        }
        
        # Generate CREATE TABLE statement
        create_table = f"DROP TABLE IF EXISTS {table_name} CASCADE;\n"
        create_table += f"CREATE TABLE {table_name} (\n"
        create_table += "    id SERIAL PRIMARY KEY,\n"
        
        columns = []
        for col in df.columns:
            dtype = str(df[col].dtype)
            pg_type = type_mapping.get(dtype, 'TEXT')
            # Clean column name for PostgreSQL
            clean_col = col.lower().replace(' ', '_').replace('-', '_')
            columns.append(f"    {clean_col} {pg_type}")
        
        create_table += ",\n".join(columns)
        create_table += ",\n    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP"
        create_table += "\n);\n\n"
        
        sql_statements.append(create_table)
        
        # Generate INSERT statements
        for index, row in df.iterrows():
            values = []
            for val in row.values:
                if pd.isna(val):
                    values.append("NULL")
                elif isinstance(val, str):
                    # Escape single quotes
                    escaped_val = val.replace("'", "''")
                    values.append(f"'{escaped_val}'")
                elif isinstance(val, bool):
                    values.append(str(val).upper())
                else:
                    values.append(str(val))
            
            insert_stmt = f"INSERT INTO {table_name} ("
            insert_stmt += ", ".join([col.lower().replace(' ', '_').replace('-', '_') for col in df.columns])
            insert_stmt += ") VALUES ("
            insert_stmt += ", ".join(values)
            insert_stmt += ");\n"
            
            sql_statements.append(insert_stmt)
        
        return "".join(sql_statements)
    
    def export_to_excel(self, df: pd.DataFrame, output_path: str) -> bool:
        """
        @HEREDOC
        ================================================================================
        Export DataFrame to Excel file
        
        Parameters:
            df: DataFrame to export
            output_path: Output file path
            
        Returns:
            True if successful, False otherwise
        ================================================================================
        @HEREDOC
        """
        try:
            # Add timestamp to filename if not present
            if '{datetime' not in output_path:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                base, ext = os.path.splitext(output_path)
                output_path = f"{base}_{timestamp}{ext}"
            else:
                # Replace placeholder with actual timestamp
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_path = output_path.replace('{datetimestamp}', timestamp)
                output_path = output_path.replace('{datetimestampformatted}', timestamp)
            
            # Export to Excel
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Combined_Data', index=False)
                
                # Add metadata sheet
                metadata_df = pd.DataFrame([
                    {'Property': 'Total Rows', 'Value': len(df)},
                    {'Property': 'Total Columns', 'Value': len(df.columns)},
                    {'Property': 'Export Date', 'Value': datetime.now().strftime('%Y-%m-%d %H:%M:%S')},
                    {'Property': 'Source Files', 'Value': len(self.schema_info)}
                ])
                metadata_df.to_excel(writer, sheet_name='Metadata', index=False)
            
            self.logger.info(f"Successfully exported to: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting to Excel: {str(e)}")
            return False
    
    def export_sql_dump(self, df: pd.DataFrame, output_path: str) -> bool:
        """
        @HEREDOC
        ================================================================================
        Export DataFrame as PostgreSQL dump file
        
        Parameters:
            df: DataFrame to export
            output_path: Output SQL file path
            
        Returns:
            True if successful, False otherwise
        ================================================================================
        @HEREDOC
        """
        try:
            # Add timestamp to filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = output_path.replace('{datetimestamp}', timestamp)
            
            # Generate SQL statements
            sql_content = "-- BTHL Healthcare DaaS PostgreSQL Dump\n"
            sql_content += f"-- Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            sql_content += "-- Database: bthl_healthcare\n\n"
            
            sql_content += "BEGIN;\n\n"
            sql_content += self.generate_postgresql_schema(df)
            sql_content += "\nCOMMIT;\n"
            
            # Write to file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(sql_content)
            
            self.logger.info(f"Successfully exported SQL dump to: {output_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting SQL dump: {str(e)}")
            return False

def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for the BTHL DaaS Spreadsheet Combiner
    
    Handles command-line arguments and orchestrates the processing workflow
    ================================================================================
    @HEREDOC
    """
    parser = argparse.ArgumentParser(
        description='BTHL Healthcare DaaS - Spreadsheet Combiner and PostgreSQL Exporter'
    )
    
    parser.add_argument(
        '--spreadsheets',
        type=str,
        required=True,
        help='JSON array of spreadsheet file paths'
    )
    
    parser.add_argument(
        '--outputfilename',
        type=str,
        required=True,
        help='Output Excel filename (can include {datetimestamp} placeholder)'
    )
    
    parser.add_argument(
        '--dry-run',
        type=lambda x: x.lower() == 'true',
        default=False,
        help='Perform dry run without writing files'
    )
    
    parser.add_argument(
        '--odbcdriver',
        type=str,
        default='PostgreSQL Unicode',
        help='ODBC driver identifier'
    )
    
    parser.add_argument(
        '--postgresql-data-dumpfile',
        type=str,
        help='PostgreSQL dump file path'
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default='db-config.yaml',
        help='Configuration file path'
    )
    
    args = parser.parse_args()
    
    # Parse spreadsheet list
    try:
        # Handle both string representations of lists and actual JSON
        if args.spreadsheets.startswith('['):
            spreadsheet_list = json.loads(args.spreadsheets.replace("'", '"'))
        else:
            spreadsheet_list = [args.spreadsheets]
    except json.JSONDecodeError:
        print(f"Error: Invalid spreadsheet list format: {args.spreadsheets}")
        sys.exit(1)
    
    # Initialize combiner
    combiner = BTHLDaaSCombiner(config_path=args.config)
    
    print("\n" + "="*60)
    print("BTHL Healthcare DaaS - Spreadsheet Combiner")
    print("="*60)
    
    if args.dry_run:
        print("\n*** DRY RUN MODE - No files will be written ***\n")
    
    print(f"\nProcessing {len(spreadsheet_list)} spreadsheet(s)...")
    
    # Parse spreadsheets
    dataframes = combiner.parse_spreadsheets(spreadsheet_list)
    
    if not dataframes:
        print("Error: No valid spreadsheets were loaded")
        sys.exit(1)
    
    # Combine dataframes
    combined_df = combiner.combine_dataframes(dataframes)
    
    print(f"\nCombined data statistics:")
    print(f"  - Total rows: {len(combined_df)}")
    print(f"  - Total columns: {len(combined_df.columns)}")
    
    if not args.dry_run:
        # Export to Excel
        if combiner.export_to_excel(combined_df, args.outputfilename):
            print(f"✓ Excel file exported successfully")
        else:
            print(f"✗ Failed to export Excel file")
        
        # Export SQL dump if requested
        if args.postgresql_data_dumpfile:
            if combiner.export_sql_dump(combined_df, args.postgresql_data_dumpfile):
                print(f"✓ PostgreSQL dump exported successfully")
            else:
                print(f"✗ Failed to export PostgreSQL dump")
    else:
        print("\nDry run completed - no files were written")
    
    print("\n" + "="*60)
    print("Processing complete!")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
