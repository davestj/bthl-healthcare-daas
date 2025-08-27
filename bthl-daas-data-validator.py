#!/usr/bin/env python3
"""
@HEREDOC
================================================================================
bthl-daas-data-validator.py
BTHL Healthcare DaaS - Advanced Data Validation System
Version: 2.0.0
Author: Beyond The Horizon Labs
License: MIT

Description:
    Comprehensive data validation system for healthcare invoice data.
    Includes schema validation, business rules, compliance checks, and ML-based
    anomaly detection.

Usage:
    Windows:
    C:\bthl-healthcare-daas\bthl-daas-data-validator.py --input="data.xlsx"

    Linux:
    /var/www/bthlcorp.com/bthl-healthcare-daas/bthl-daas-data-validator.py --input="data.xlsx"

Dependencies:
    - Python 3.11+
    - pandas, numpy, scikit-learn, jsonschema, cerberus
================================================================================
@HEREDOC
"""

import os
import sys
import json
import yaml
import logging
import hashlib
import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
import argparse
import traceback

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import joblib

# Validation libraries
from cerberus import Validator
import jsonschema

class HealthcareDataValidator:
    """
    @HEREDOC
    ================================================================================
    HealthcareDataValidator Class
    
    Advanced validation system for healthcare invoice data with multiple
    validation layers and compliance checking.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, config_path: str = "validation-config.yaml"):
        """
        @HEREDOC
        ================================================================================
        Initialize Data Validator
        
        Parameters:
            config_path: Path to validation configuration file
        ================================================================================
        @HEREDOC
        """
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.load_validation_rules()
        self.load_ml_models()
        
        # Validation results storage
        self.validation_results = {
            'schema_errors': [],
            'business_rule_violations': [],
            'compliance_issues': [],
            'anomalies': [],
            'warnings': [],
            'statistics': {}
        }
    
    def load_config(self, config_path: str) -> Dict[str, Any]:
        """Load validation configuration"""
        try:
            with open(config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            return self.get_default_config()
    
    def get_default_config(self) -> Dict[str, Any]:
        """Default validation configuration"""
        return {
            'validation': {
                'strict_mode': False,
                'stop_on_error': False,
                'max_errors': 100,
                'enable_ml': True
            },
            'schema': {
                'enforce_types': True,
                'allow_unknown': False,
                'require_all': False
            },
            'business_rules': {
                'max_charge_amount': 1000000,
                'min_charge_amount': 0,
                'future_date_allowed': False,
                'max_days_old': 365
            },
            'compliance': {
                'hipaa_check': True,
                'pii_detection': True,
                'encryption_required': True
            }
        }
    
    def setup_logging(self):
        """Setup validation logging"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/validation.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    def load_validation_rules(self):
        """Load validation rules and schemas"""
        # Healthcare invoice schema
        self.invoice_schema = {
            'invoice_number': {
                'type': 'string',
                'required': True,
                'regex': r'^INV-\d{4}-\d{6}$',
                'empty': False
            },
            'invoice_date': {
                'type': 'datetime',
                'required': True,
                'max': datetime.now(),
                'coerce': lambda x: pd.to_datetime(x)
            },
            'patient_id': {
                'type': 'string',
                'required': True,
                'regex': r'^\d{3}-\d{2}-\d{4}$'
            },
            'patient_name': {
                'type': 'string',
                'required': True,
                'minlength': 2,
                'maxlength': 100
            },
            'date_of_birth': {
                'type': 'datetime',
                'required': True,
                'max': datetime.now(),
                'min': datetime(1900, 1, 1)
            },
            'insurance_plan': {
                'type': 'string',
                'required': True,
                'allowed': [
                    'BTHL Premium Plus',
                    'BTHL Basic Coverage',
                    'BTHL Family Plan',
                    'BTHL Senior Care',
                    'BTHL Executive Health',
                    'BTHL Student Plan'
                ]
            },
            'member_id': {
                'type': 'string',
                'required': True,
                'regex': r'^BTH\d{6}$'
            },
            'provider_npi': {
                'type': 'string',
                'required': True,
                'regex': r'^\d{10}$'
            },
            'procedure_code': {
                'type': 'string',
                'required': True,
                'regex': r'^CPT\d{5}$'
            },
            'diagnosis_code': {
                'type': 'string',
                'required': True,
                'regex': r'^[A-Z]\d{2}\.\d{1,2}$'
            },
            'charge_amount': {
                'type': 'float',
                'required': True,
                'min': 0,
                'max': 1000000
            },
            'insurance_payment': {
                'type': 'float',
                'required': True,
                'min': 0
            },
            'patient_responsibility': {
                'type': 'float',
                'required': True,
                'min': 0
            },
            'claim_status': {
                'type': 'string',
                'required': True,
                'allowed': ['PAID', 'PENDING', 'PROCESSING', 'APPROVED', 'DENIED']
            }
        }
        
        # CPT code mapping for validation
        self.cpt_codes = {
            'CPT99213': 'Office/outpatient visit, established patient',
            'CPT99214': 'Office/outpatient visit, established patient, moderate',
            'CPT99215': 'Office/outpatient visit, established patient, high',
            'CPT80053': 'Comprehensive metabolic panel',
            'CPT85025': 'Complete blood count',
            'CPT71020': 'Chest X-ray',
            'CPT70450': 'CT scan head/brain',
            'CPT70553': 'MRI brain'
        }
        
        # ICD-10 code patterns
        self.icd10_patterns = {
            'A': 'Infectious diseases',
            'C': 'Neoplasms',
            'D': 'Blood diseases',
            'E': 'Endocrine disorders',
            'F': 'Mental disorders',
            'G': 'Nervous system',
            'H': 'Eye and ear',
            'I': 'Circulatory system',
            'J': 'Respiratory system',
            'K': 'Digestive system'
        }
    
    def load_ml_models(self):
        """Load or create ML models for anomaly detection"""
        model_path = Path('models/anomaly_detector.pkl')
        
        if model_path.exists():
            self.anomaly_detector = joblib.load(model_path)
            self.logger.info("Loaded existing anomaly detection model")
        else:
            # Create new model
            self.anomaly_detector = IsolationForest(
                contamination=0.1,
                random_state=42
            )
            self.logger.info("Created new anomaly detection model")
        
        self.scaler = StandardScaler()

class SchemaValidator:
    """
    @HEREDOC
    ================================================================================
    SchemaValidator Class
    
    Validates data structure and types according to defined schema.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, schema: Dict[str, Any]):
        self.schema = schema
        self.validator = Validator(schema, allow_unknown=False)
    
    def validate(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate data against schema"""
        is_valid = self.validator.validate(data)
        errors = []
        
        if not is_valid:
            for field, field_errors in self.validator.errors.items():
                for error in field_errors:
                    errors.append(f"{field}: {error}")
        
        return is_valid, errors
    
    def validate_dataframe(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate entire DataFrame"""
        results = {
            'valid_rows': 0,
            'invalid_rows': 0,
            'errors_by_row': {},
            'errors_by_field': {}
        }
        
        for idx, row in df.iterrows():
            is_valid, errors = self.validate(row.to_dict())
            
            if is_valid:
                results['valid_rows'] += 1
            else:
                results['invalid_rows'] += 1
                results['errors_by_row'][idx] = errors
                
                # Aggregate errors by field
                for error in errors:
                    field = error.split(':')[0]
                    if field not in results['errors_by_field']:
                        results['errors_by_field'][field] = 0
                    results['errors_by_field'][field] += 1
        
        return results

class BusinessRuleValidator:
    """
    @HEREDOC
    ================================================================================
    BusinessRuleValidator Class
    
    Validates data against healthcare business rules and logic.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.rules = self.define_rules()
    
    def define_rules(self) -> List[Dict[str, Any]]:
        """Define business validation rules"""
        return [
            {
                'name': 'payment_sum_validation',
                'description': 'Insurance payment + patient responsibility should equal charge amount',
                'check': lambda row: abs(
                    row['charge_amount'] - 
                    (row['insurance_payment'] + row['patient_responsibility'])
                ) < 0.01
            },
            {
                'name': 'date_consistency',
                'description': 'Service date should be before or equal to invoice date',
                'check': lambda row: pd.to_datetime(row['service_date']) <= pd.to_datetime(row['invoice_date'])
            },
            {
                'name': 'age_validation',
                'description': 'Patient age should be reasonable',
                'check': lambda row: 0 < self.calculate_age(row['date_of_birth']) < 120
            },
            {
                'name': 'duplicate_invoice_check',
                'description': 'Invoice numbers should be unique',
                'check': lambda row, df: len(df[df['invoice_number'] == row['invoice_number']]) == 1
            },
            {
                'name': 'procedure_diagnosis_match',
                'description': 'Procedure code should match diagnosis category',
                'check': lambda row: self.validate_procedure_diagnosis(row['procedure_code'], row['diagnosis_code'])
            },
            {
                'name': 'reasonable_charge_amount',
                'description': 'Charge amount should be within reasonable range for procedure',
                'check': lambda row: self.validate_charge_amount(row['procedure_code'], row['charge_amount'])
            }
        ]
    
    def calculate_age(self, dob: str) -> int:
        """Calculate age from date of birth"""
        birth_date = pd.to_datetime(dob)
        today = datetime.now()
        age = today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
        return age
    
    def validate_procedure_diagnosis(self, procedure: str, diagnosis: str) -> bool:
        """Validate procedure-diagnosis compatibility"""
        # Simplified validation - in production, use comprehensive mapping
        procedure_category = procedure[:5] if procedure else ''
        diagnosis_category = diagnosis[0] if diagnosis else ''
        
        # Define compatible mappings
        compatible = {
            'CPT99': ['E', 'I', 'J', 'K'],  # Office visits
            'CPT80': ['A', 'D', 'E'],        # Lab tests
            'CPT71': ['J'],                   # Chest X-ray
            'CPT70': ['G', 'F']              # Brain imaging
        }
        
        return diagnosis_category in compatible.get(procedure_category, [diagnosis_category])
    
    def validate_charge_amount(self, procedure: str, amount: float) -> bool:
        """Validate charge amount is reasonable for procedure"""
        # Define reasonable ranges per procedure category
        ranges = {
            'CPT99': (50, 500),      # Office visits
            'CPT80': (20, 200),      # Lab tests
            'CPT71': (100, 500),     # X-rays
            'CPT70': (500, 5000)     # CT/MRI scans
        }
        
        procedure_category = procedure[:5] if procedure else 'CPT99'
        min_amount, max_amount = ranges.get(procedure_category, (0, 10000))
        
        return min_amount <= amount <= max_amount
    
    def validate(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Validate DataFrame against business rules"""
        violations = []
        
        for rule in self.rules:
            try:
                if 'df' in rule['check'].__code__.co_varnames:
                    # Rule needs entire DataFrame
                    for idx, row in df.iterrows():
                        if not rule['check'](row, df):
                            violations.append({
                                'row': idx,
                                'rule': rule['name'],
                                'description': rule['description']
                            })
                else:
                    # Rule operates on single row
                    for idx, row in df.iterrows():
                        if not rule['check'](row):
                            violations.append({
                                'row': idx,
                                'rule': rule['name'],
                                'description': rule['description']
                            })
            except Exception as e:
                violations.append({
                    'rule': rule['name'],
                    'error': str(e)
                })
        
        return {
            'violations': violations,
            'violation_count': len(violations),
            'rules_checked': len(self.rules)
        }

class ComplianceValidator:
    """
    @HEREDOC
    ================================================================================
    ComplianceValidator Class
    
    Validates data for regulatory compliance (HIPAA, PII, etc.)
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self):
        self.pii_patterns = self.define_pii_patterns()
        self.phi_fields = self.define_phi_fields()
    
    def define_pii_patterns(self) -> Dict[str, re.Pattern]:
        """Define patterns for PII detection"""
        return {
            'ssn': re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),
            'credit_card': re.compile(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'),
            'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            'phone': re.compile(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'),
            'ip_address': re.compile(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b')
        }
    
    def define_phi_fields(self) -> List[str]:
        """Define Protected Health Information fields"""
        return [
            'patient_name', 'date_of_birth', 'patient_id',
            'member_id', 'address', 'phone', 'email',
            'diagnosis_code', 'procedure_description'
        ]
    
    def check_hipaa_compliance(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Check HIPAA compliance"""
        issues = []
        
        # Check for unencrypted PHI
        for field in self.phi_fields:
            if field in df.columns:
                # Check if field appears to be encrypted/hashed
                sample = df[field].dropna().head(10)
                for value in sample:
                    if self.is_plaintext(str(value)):
                        issues.append({
                            'field': field,
                            'issue': 'Potentially unencrypted PHI',
                            'severity': 'high'
                        })
                        break
        
        # Check for proper de-identification
        if 'patient_name' in df.columns:
            names = df['patient_name'].dropna()
            if not all(self.is_deidentified(name) for name in names.head(10)):
                issues.append({
                    'field': 'patient_name',
                    'issue': 'Patient names not properly de-identified',
                    'severity': 'critical'
                })
        
        return {
            'compliant': len(issues) == 0,
            'issues': issues,
            'phi_fields_found': [f for f in self.phi_fields if f in df.columns]
        }
    
    def is_plaintext(self, value: str) -> bool:
        """Check if value appears to be plaintext (not encrypted/hashed)"""
        # Check for hash-like patterns
        if re.match(r'^[a-f0-9]{32,}$', value.lower()):
            return False  # Looks like MD5 or SHA hash
        
        # Check for base64 encoding
        if re.match(r'^[A-Za-z0-9+/]+=*$', value) and len(value) % 4 == 0:
            return False  # Might be base64 encoded
        
        return True  # Appears to be plaintext
    
    def is_deidentified(self, name: str) -> bool:
        """Check if name is properly de-identified"""
        # Check for generic identifiers
        if re.match(r'^(Patient|Subject|Participant)[\s_-]?\d+$', name):
            return True
        
        # Check for hash-like names
        if re.match(r'^[a-f0-9]{8,}$', name.lower()):
            return True
        
        return False
    
    def detect_pii(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect potential PII in data"""
        pii_found = {}
        
        for column in df.columns:
            column_pii = []
            
            # Check each value in column
            for value in df[column].dropna().astype(str).head(100):
                for pii_type, pattern in self.pii_patterns.items():
                    if pattern.search(value):
                        column_pii.append(pii_type)
                        break
            
            if column_pii:
                pii_found[column] = list(set(column_pii))
        
        return {
            'pii_detected': len(pii_found) > 0,
            'pii_by_column': pii_found,
            'recommendation': 'Encrypt or remove PII fields' if pii_found else 'No PII detected'
        }

class AnomalyDetector:
    """
    @HEREDOC
    ================================================================================
    AnomalyDetector Class
    
    ML-based anomaly detection for healthcare data.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self):
        self.model = IsolationForest(contamination=0.05, random_state=42)
        self.scaler = StandardScaler()
        self.trained = False
    
    def prepare_features(self, df: pd.DataFrame) -> np.ndarray:
        """Prepare features for anomaly detection"""
        # Select numerical features
        numerical_cols = [
            'charge_amount', 'insurance_payment', 'patient_responsibility',
            'copay', 'deductible_applied', 'quantity'
        ]
        
        features = []
        for col in numerical_cols:
            if col in df.columns:
                features.append(df[col].fillna(0))
        
        if not features:
            return np.array([])
        
        # Create feature matrix
        X = np.column_stack(features)
        
        # Add derived features
        if 'charge_amount' in df.columns and 'insurance_payment' in df.columns:
            # Payment ratio
            payment_ratio = df['insurance_payment'] / (df['charge_amount'] + 1e-10)
            X = np.column_stack([X, payment_ratio])
        
        return X
    
    def train(self, df: pd.DataFrame):
        """Train anomaly detection model"""
        X = self.prepare_features(df)
        
        if X.size == 0:
            return False
        
        # Scale features
        X_scaled = self.scaler.fit_transform(X)
        
        # Train model
        self.model.fit(X_scaled)
        self.trained = True
        
        return True
    
    def detect(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Detect anomalies in data"""
        if not self.trained:
            # Use default parameters if not trained
            self.train(df)
        
        X = self.prepare_features(df)
        
        if X.size == 0:
            return {'anomalies': [], 'anomaly_rate': 0}
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # Predict anomalies (-1 for anomaly, 1 for normal)
        predictions = self.model.predict(X_scaled)
        scores = self.model.score_samples(X_scaled)
        
        # Identify anomalous records
        anomaly_indices = np.where(predictions == -1)[0]
        
        anomalies = []
        for idx in anomaly_indices:
            anomalies.append({
                'row': idx,
                'score': float(scores[idx]),
                'reason': self.explain_anomaly(df.iloc[idx], scores[idx])
            })
        
        return {
            'anomalies': anomalies,
            'anomaly_rate': len(anomalies) / len(df) * 100,
            'total_records': len(df),
            'anomaly_count': len(anomalies)
        }
    
    def explain_anomaly(self, row: pd.Series, score: float) -> str:
        """Provide explanation for detected anomaly"""
        explanations = []
        
        # Check for unusual charge amounts
        if 'charge_amount' in row:
            if row['charge_amount'] > 10000:
                explanations.append(f"Unusually high charge amount: ${row['charge_amount']:.2f}")
            elif row['charge_amount'] < 10:
                explanations.append(f"Unusually low charge amount: ${row['charge_amount']:.2f}")
        
        # Check payment ratios
        if 'insurance_payment' in row and 'charge_amount' in row:
            ratio = row['insurance_payment'] / (row['charge_amount'] + 1e-10)
            if ratio > 0.95:
                explanations.append(f"Unusually high insurance coverage: {ratio:.1%}")
            elif ratio < 0.5:
                explanations.append(f"Unusually low insurance coverage: {ratio:.1%}")
        
        if not explanations:
            explanations.append(f"Statistical outlier with score: {score:.3f}")
        
        return "; ".join(explanations)

class ValidationReport:
    """
    @HEREDOC
    ================================================================================
    ValidationReport Class
    
    Generates comprehensive validation reports.
    ================================================================================
    @HEREDOC
    """
    
    def __init__(self, results: Dict[str, Any]):
        self.results = results
        self.timestamp = datetime.now()
    
    def generate_summary(self) -> str:
        """Generate validation summary"""
        summary = []
        summary.append("="*60)
        summary.append("BTHL Healthcare DaaS - Data Validation Report")
        summary.append(f"Generated: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        summary.append("="*60)
        summary.append("")
        
        # Overall status
        total_issues = (
            len(self.results.get('schema_errors', [])) +
            len(self.results.get('business_rule_violations', [])) +
            len(self.results.get('compliance_issues', [])) +
            len(self.results.get('anomalies', []))
        )
        
        status = "✅ PASSED" if total_issues == 0 else f"❌ FAILED ({total_issues} issues)"
        summary.append(f"Overall Status: {status}")
        summary.append("")
        
        # Statistics
        stats = self.results.get('statistics', {})
        summary.append("Statistics:")
        summary.append(f"  Records Validated: {stats.get('total_records', 0)}")
        summary.append(f"  Processing Time: {stats.get('processing_time', 0):.2f}s")
        summary.append("")
        
        # Issues breakdown
        summary.append("Issues Summary:")
        summary.append(f"  Schema Errors: {len(self.results.get('schema_errors', []))}")
        summary.append(f"  Business Rule Violations: {len(self.results.get('business_rule_violations', []))}")
        summary.append(f"  Compliance Issues: {len(self.results.get('compliance_issues', []))}")
        summary.append(f"  Anomalies Detected: {len(self.results.get('anomalies', []))}")
        summary.append(f"  Warnings: {len(self.results.get('warnings', []))}")
        
        return "\n".join(summary)
    
    def generate_detailed_report(self) -> str:
        """Generate detailed validation report"""
        report = [self.generate_summary(), "", "="*60, "DETAILED FINDINGS", "="*60, ""]
        
        # Schema errors
        if self.results.get('schema_errors'):
            report.append("\n📋 SCHEMA VALIDATION ERRORS:")
            report.append("-"*40)
            for error in self.results['schema_errors'][:10]:  # Limit to first 10
                report.append(f"  • {error}")
            if len(self.results['schema_errors']) > 10:
                report.append(f"  ... and {len(self.results['schema_errors'])-10} more")
        
        # Business rule violations
        if self.results.get('business_rule_violations'):
            report.append("\n📊 BUSINESS RULE VIOLATIONS:")
            report.append("-"*40)
            for violation in self.results['business_rule_violations'][:10]:
                report.append(f"  • Row {violation['row']}: {violation['description']}")
        
        # Compliance issues
        if self.results.get('compliance_issues'):
            report.append("\n⚖️ COMPLIANCE ISSUES:")
            report.append("-"*40)
            for issue in self.results['compliance_issues']:
                report.append(f"  • {issue['issue']} (Severity: {issue['severity']})")
        
        # Anomalies
        if self.results.get('anomalies'):
            report.append("\n🔍 ANOMALIES DETECTED:")
            report.append("-"*40)
            for anomaly in self.results['anomalies'][:5]:
                report.append(f"  • Row {anomaly['row']}: {anomaly['reason']}")
        
        # Warnings
        if self.results.get('warnings'):
            report.append("\n⚠️ WARNINGS:")
            report.append("-"*40)
            for warning in self.results['warnings']:
                report.append(f"  • {warning}")
        
        # Recommendations
        report.append("\n💡 RECOMMENDATIONS:")
        report.append("-"*40)
        report.extend(self.generate_recommendations())
        
        return "\n".join(report)
    
    def generate_recommendations(self) -> List[str]:
        """Generate recommendations based on validation results"""
        recommendations = []
        
        if self.results.get('schema_errors'):
            recommendations.append("  1. Review and correct data format issues before reprocessing")
        
        if self.results.get('compliance_issues'):
            recommendations.append("  2. Ensure all PHI is properly encrypted and de-identified")
        
        if self.results.get('anomalies'):
            recommendations.append("  3. Review anomalous records for potential data quality issues")
        
        if not recommendations:
            recommendations.append("  ✓ No critical issues found - data ready for processing")
        
        return recommendations
    
    def save_report(self, filepath: str):
        """Save report to file"""
        report_content = self.generate_detailed_report()
        
        with open(filepath, 'w') as f:
            f.write(report_content)
        
        # Also save JSON version
        json_path = filepath.replace('.txt', '.json')
        with open(json_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)

def main():
    """
    @HEREDOC
    ================================================================================
    Main entry point for Data Validation System
    ================================================================================
    @HEREDOC
    """
    parser = argparse.ArgumentParser(description='BTHL Healthcare DaaS Data Validator')
    parser.add_argument('--input', required=True, help='Input file path')
    parser.add_argument('--config', default='validation-config.yaml', help='Configuration file')
    parser.add_argument('--report', default='validation-report.txt', help='Report output path')
    parser.add_argument('--mode', choices=['quick', 'standard', 'comprehensive'], default='standard')
    
    args = parser.parse_args()
    
    print("="*60)
    print("BTHL Healthcare DaaS - Data Validation System v2.0")
    print("="*60)
    print(f"\nValidating: {args.input}")
    print(f"Mode: {args.mode}")
    print("")
    
    # Initialize validators
    validator = HealthcareDataValidator(args.config)
    
    # Load data
    try:
        df = pd.read_excel(args.input) if args.input.endswith('.xlsx') else pd.read_csv(args.input)
        print(f"Loaded {len(df)} records")
    except Exception as e:
        print(f"Error loading file: {e}")
        return
    
    # Run validation
    start_time = datetime.now()
    
    # Schema validation
    print("\n[1/5] Running schema validation...")
    schema_validator = SchemaValidator(validator.invoice_schema)
    schema_results = schema_validator.validate_dataframe(df)
    
    # Business rules validation
    print("[2/5] Checking business rules...")
    business_validator = BusinessRuleValidator(validator.config)
    business_results = business_validator.validate(df)
    
    # Compliance validation
    print("[3/5] Checking compliance...")
    compliance_validator = ComplianceValidator()
    compliance_results = compliance_validator.check_hipaa_compliance(df)
    
    # Anomaly detection
    print("[4/5] Detecting anomalies...")
    anomaly_detector = AnomalyDetector()
    anomaly_results = anomaly_detector.detect(df)
    
    # Compile results
    print("[5/5] Generating report...")
    validation_results = {
        'schema_errors': schema_results.get('errors_by_row', {}),
        'business_rule_violations': business_results.get('violations', []),
        'compliance_issues': compliance_results.get('issues', []),
        'anomalies': anomaly_results.get('anomalies', []),
        'warnings': [],
        'statistics': {
            'total_records': len(df),
            'processing_time': (datetime.now() - start_time).total_seconds(),
            'valid_records': schema_results.get('valid_rows', 0),
            'invalid_records': schema_results.get('invalid_rows', 0),
            'anomaly_rate': anomaly_results.get('anomaly_rate', 0)
        }
    }
    
    # Generate and save report
    report = ValidationReport(validation_results)
    print("\n" + report.generate_summary())
    report.save_report(args.report)
    print(f"\nDetailed report saved to: {args.report}")

if __name__ == '__main__':
    main()
