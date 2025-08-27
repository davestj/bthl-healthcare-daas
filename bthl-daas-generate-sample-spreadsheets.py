#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-generate-sample-spreadsheets.py
BTHL Healthcare DaaS - Sample Spreadsheet Generator
Version: 1.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Generates sample healthcare invoice spreadsheets with mock data for testing.
    Creates 7 spreadsheets with 13 rows each, simulating health insurance data.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-generate-sample-spreadsheets.py --output-dir="C:\Users\@bthlcorp\Documents\test_data"

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-generate-sample-spreadsheets.py --output-dir="/var/www/bthlcorp.com/bthl-healthcare-daas/data/incoming"

Dependencies:
    - Python 3.11+
    - pandas, openpyxl, faker
================================================================================
@HEREDOC
"""

import argparse
import os
import random
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any
import json

# Try to import faker for realistic data, fallback to basic random if not available
try:
    from faker import Faker
    fake = Faker()
    USE_FAKER = True
except ImportError:
    print("Warning: faker not installed. Using basic random data generation.")
    USE_FAKER = False

class BTHLSampleDataGenerator:
    """
    @HEREDOC
    ================================================================================
    BTHLSampleDataGenerator Class
    
    Generates sample healthcare invoice data for testing the BTHL DaaS system.
    Creates realistic health insurance invoice spreadsheets with consistent schema.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self):
        """
        @HEREDOC
        ================================================================================
        Initialize the Sample Data Generator
        ================================================================================
        @HEREDOC
        """
        self.procedures = [
            "General Consultation", "Blood Test Panel", "X-Ray Imaging",
            "MRI Scan", "CT Scan", "Physical Therapy Session",
            "Preventive Care Checkup", "Vaccination", "Emergency Room Visit",
            "Specialist Consultation", "Surgery Procedure", "Laboratory Analysis"
        ]
        
        self.insurance_plans = [
            "BTHL Premium Plus", "BTHL Basic Coverage", "BTHL Family Plan",
            "BTHL Senior Care", "BTHL Executive Health", "BTHL Student Plan"
        ]
        
        self.providers = [
            "St. Mary's Medical Center", "Riverside General Hospital",
            "Mountain View Clinic", "Downtown Health Partners",
            "Westside Medical Group", "Eastern Regional Hospital"
        ]
        
        self.diagnosis_codes = [
            "A00.0", "B34.2", "C50.911", "D64.9", "E11.9",
            "F32.9", "G43.909", "H10.9", "I10", "J06.9",
            "K21.0", "L60.0", "M79.3"
        ]
    
    def generate_patient_data(self, num_rows: int = 13) -> List[Dict[str, Any]]:
        """
        @HEREDOC
        ================================================================================
        Generate patient and invoice data
        
        Parameters:
            num_rows: Number of rows to generate
            
        Returns:
            List of dictionaries containing patient/invoice data
        ================================================================================
        @HEREDOC
        """
        data = []
        base_date = datetime.now() - timedelta(days=90)
        
        for i in range(num_rows):
            # Generate patient information
            if USE_FAKER:
                patient_name = fake.name()
                patient_id = fake.ssn()
                address = fake.address().replace('\n', ', ')
                phone = fake.phone_number()
                email = fake.email()
            else:
                patient_name = f"Patient_{i+1:03d}"
                patient_id = f"{random.randint(100,999)}-{random.randint(10,99)}-{random.randint(1000,9999)}"
                address = f"{random.randint(100,9999)} Main St, City, ST {random.randint(10000,99999)}"
                phone = f"({random.randint(100,999)}) {random.randint(100,999)}-{random.randint(1000,9999)}"
                email = f"patient{i+1}@email.com"
            
            # Generate invoice details
            invoice_date = base_date + timedelta(days=random.randint(0, 90))
            service_date = invoice_date - timedelta(days=random.randint(1, 30))
            
            # Financial details
            procedure = random.choice(self.procedures)
            charge_amount = round(random.uniform(50, 5000), 2)
            insurance_coverage = round(charge_amount * random.uniform(0.6, 0.9), 2)
            patient_responsibility = round(charge_amount - insurance_coverage, 2)
            
            # Create record
            record = {
                'invoice_number': f"INV-{datetime.now().year}-{i+1001:05d}",
                'invoice_date': invoice_date.strftime('%Y-%m-%d'),
                'patient_id': patient_id,
                'patient_name': patient_name,
                'date_of_birth': (datetime.now() - timedelta(days=random.randint(365*18, 365*85))).strftime('%Y-%m-%d'),
                'address': address,
                'phone': phone,
                'email': email,
                'insurance_plan': random.choice(self.insurance_plans),
                'member_id': f"BTH{random.randint(100000, 999999)}",
                'group_number': f"GRP{random.randint(1000, 9999)}",
                'service_date': service_date.strftime('%Y-%m-%d'),
                'provider_name': random.choice(self.providers),
                'provider_npi': f"{random.randint(1000000000, 9999999999)}",
                'procedure_code': f"CPT{random.randint(10000, 99999)}",
                'procedure_description': procedure,
                'diagnosis_code': random.choice(self.diagnosis_codes),
                'quantity': random.randint(1, 5),
                'charge_amount': charge_amount,
                'allowed_amount': round(charge_amount * random.uniform(0.7, 1.0), 2),
                'insurance_payment': insurance_coverage,
                'patient_responsibility': patient_responsibility,
                'copay': round(random.choice([0, 20, 30, 40, 50]), 2),
                'deductible_applied': round(random.uniform(0, 500) if random.random() > 0.5 else 0, 2),
                'claim_status': random.choice(['PAID', 'PENDING', 'PROCESSING', 'APPROVED']),
                'authorization_number': f"AUTH{random.randint(100000, 999999)}",
                'notes': f"Processed by BTHL Healthcare DaaS System"
            }
            
            data.append(record)
        
        return data
    
    def create_spreadsheet(self, data: List[Dict[str, Any]], filepath: str) -> bool:
        """
        @HEREDOC
        ================================================================================
        Create Excel spreadsheet with sample data
        
        Parameters:
            data: List of dictionaries containing the data
            filepath: Path where the Excel file should be saved
            
        Returns:
            True if successful, False otherwise
        ================================================================================
        @HEREDOC
        """
        try:
            # Create DataFrame
            df = pd.DataFrame(data)
            
            # Create Excel writer with formatting
            with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Healthcare_Invoices', index=False)
                
                # Get the workbook and worksheet
                workbook = writer.book
                worksheet = writer.sheets['Healthcare_Invoices']
                
                # Format header row
                for cell in worksheet[1]:
                    cell.font = cell.font.copy(bold=True)
                
                # Adjust column widths
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
            
            print(f"✓ Created: {filepath}")
            return True
            
        except Exception as e:
            print(f"✗ Error creating {filepath}: {str(e)}")
            return False
    
    def generate_template_csv(self, template_name: str, output_dir: str) -> bool:
        """
        @HEREDOC
        ================================================================================
        Generate a CSV template file for custom data definitions
        
        Parameters:
            template_name: Name of the template
            output_dir: Directory to save the template
            
        Returns:
            True if successful, False otherwise
        ================================================================================
        @HEREDOC
        """
        template_path = os.path.join(output_dir, 'templates', f'{template_name}.csv')
        os.makedirs(os.path.dirname(template_path), exist_ok=True)
        
        # Create a template with column definitions
        template_data = {
            'column_name': [
                'invoice_number', 'invoice_date', 'patient_id', 'patient_name',
                'date_of_birth', 'address', 'phone', 'email', 'insurance_plan',
                'member_id', 'group_number', 'service_date', 'provider_name',
                'provider_npi', 'procedure_code', 'procedure_description',
                'diagnosis_code', 'quantity', 'charge_amount', 'allowed_amount',
                'insurance_payment', 'patient_responsibility', 'copay',
                'deductible_applied', 'claim_status', 'authorization_number', 'notes'
            ],
            'data_type': [
                'string', 'date', 'string', 'string', 'date', 'string', 'string',
                'email', 'string', 'string', 'string', 'date', 'string', 'string',
                'string', 'string', 'string', 'integer', 'decimal', 'decimal',
                'decimal', 'decimal', 'decimal', 'decimal', 'string', 'string', 'text'
            ],
            'required': [
                'yes', 'yes', 'yes', 'yes', 'yes', 'no', 'no', 'no', 'yes',
                'yes', 'yes', 'yes', 'yes', 'yes', 'yes', 'yes', 'yes', 'yes',
                'yes', 'yes', 'yes', 'yes', 'no', 'no', 'yes', 'no', 'no'
            ],
            'description': [
                'Unique invoice identifier', 'Date invoice was generated',
                'Patient identification number', 'Full name of patient',
                'Patient birth date', 'Patient mailing address',
                'Patient contact phone', 'Patient email address',
                'Insurance plan name', 'Insurance member ID',
                'Insurance group number', 'Date service was provided',
                'Healthcare provider name', 'National Provider Identifier',
                'CPT procedure code', 'Description of procedure',
                'ICD-10 diagnosis code', 'Number of units',
                'Total charge amount', 'Insurance allowed amount',
                'Amount paid by insurance', 'Patient payment responsibility',
                'Patient copay amount', 'Deductible amount applied',
                'Current claim status', 'Prior authorization number',
                'Additional notes'
            ]
        }
        
        df = pd.DataFrame(template_data)
        df.to_csv(template_path, index=False)
        print(f"✓ Template created: {template_path}")
        return True

def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for the BTHL DaaS Sample Spreadsheet Generator
    
    Generates sample healthcare invoice spreadsheets for testing
    ================================================================================
    @HEREDOC
    """
    parser = argparse.ArgumentParser(
        description='BTHL Healthcare DaaS - Sample Spreadsheet Generator'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='./data/incoming',
        help='Directory to save generated spreadsheets'
    )
    
    parser.add_argument(
        '--num-files',
        type=int,
        default=7,
        help='Number of spreadsheet files to generate (default: 7)'
    )
    
    parser.add_argument(
        '--rows-per-file',
        type=int,
        default=13,
        help='Number of rows per spreadsheet (default: 13)'
    )
    
    parser.add_argument(
        '--format',
        type=str,
        default='xlsx',
        choices=['xlsx', 'xls', 'csv'],
        help='Output file format (default: xlsx)'
    )
    
    parser.add_argument(
        '--create-template',
        type=str,
        help='Create a CSV template with the specified name'
    )
    
    args = parser.parse_args()
    
    print("\n" + "="*60)
    print("BTHL Healthcare DaaS - Sample Spreadsheet Generator")
    print("="*60)
    
    # Create output directory if it doesn't exist
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Initialize generator
    generator = BTHLSampleDataGenerator()
    
    # Create template if requested
    if args.create_template:
        generator.generate_template_csv(args.create_template, args.output_dir)
        print("\nTemplate generation complete!")
        return
    
    # Generate spreadsheets
    print(f"\nGenerating {args.num_files} sample spreadsheets...")
    print(f"Output directory: {args.output_dir}")
    print(f"Rows per file: {args.rows_per_file}")
    print(f"Format: {args.format}\n")
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    for i in range(args.num_files):
        # Generate data
        data = generator.generate_patient_data(args.rows_per_file)
        
        # Create filename
        filename = f"bthl_healthcare_invoice_{i+1:02d}_{timestamp}.{args.format}"
        filepath = os.path.join(args.output_dir, filename)
        
        # Create spreadsheet
        if args.format in ['xlsx', 'xls']:
            generator.create_spreadsheet(data, filepath)
        elif args.format == 'csv':
            df = pd.DataFrame(data)
            df.to_csv(filepath, index=False)
            print(f"✓ Created: {filepath}")
    
    # Create a manifest file
    manifest = {
        'generated_at': datetime.now().isoformat(),
        'num_files': args.num_files,
        'rows_per_file': args.rows_per_file,
        'format': args.format,
        'output_directory': args.output_dir,
        'schema': list(generator.generate_patient_data(1)[0].keys())
    }
    
    manifest_path = os.path.join(args.output_dir, f'manifest_{timestamp}.json')
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    
    print(f"\n✓ Manifest created: {manifest_path}")
    
    print("\n" + "="*60)
    print(f"Successfully generated {args.num_files} sample spreadsheets!")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
