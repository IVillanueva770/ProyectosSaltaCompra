"""
Test script for Module 1: CSV Processing & Validation
Tests CSV structure validation, data mapping, and error handling
"""

import pandas as pd
import os
import sys
import tempfile
import shutil
from datetime import datetime

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules'))

from csv_processor import CSVProcessor


def create_test_data():
    """Create test CSV data for different scenarios"""
    
    # Old format CSV (with 3 document columns)
    old_format_data = {
        'Título': ['Test Process 1', 'Test Process 2'],
        'Folio / Expediente': [100, 101],
        'Solicitante': ['Juan Perez', 'Maria Lopez'],
        'Fecha de recepción de solicitud': ['2024-01-01 10:00:00', '2024-01-02 11:00:00'],
        'Información General_CUIT del Usuario': ['20123456789', '27987654321'],
        'Información General_Formulario de Adhesión a Notificaciones': ['http://link1.com', ''],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_CUIT del Representado': ['30111222333', '30444555666'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': ['Company A', 'Company B'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario': ['http://link2.com', 'http://link3.com'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Acta de Designación del Administrador legitimado': ['http://link4.com', 'http://link5.com']
    }
    
    # New format CSV (missing one document column)
    new_format_data = {
        'Título': ['Test Process 3', 'Test Process 4'],
        'Folio / Expediente': [102, 103],
        'Solicitante': ['Carlos Silva', 'Ana Rodriguez'],
        'Fecha de recepción de solicitud': ['2024-02-01 10:00:00', '2024-02-02 11:00:00'],
        'Información General_CUIT del Usuario': ['20555666777', '27888999000'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_CUIT del Representado': ['30777888999', '30000111222'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': ['Company C', 'Company D'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario': ['http://link6.com', 'http://link7.com'],
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Acta de Designación del Administrador legitimado': ['http://link8.com', 'http://link9.com']
        # Missing: 'Información General_Formulario de Adhesión a Notificaciones'
    }
    
    # Registry data
    registry_data = {
        'RazonSocial': ['Company A', 'Company B', 'Company C', 'Company D', 'Company E'],
        'Nombre': ['Juan', 'Maria', 'Carlos', 'Ana', 'Pedro'],
        'Apellido': ['Perez', 'Lopez', 'Silva', 'Rodriguez', 'Garcia'],
        'NumeroCuit': ['20-12345678-9', '27-98765432-1', '20-55566677-7', '27-88899900-0', '20-11111111-1'],
        'Carpeta': [None, None, None, None, None],
        'N° de Tramite': [None, None, None, None, None]
    }
    
    return old_format_data, new_format_data, registry_data


def test_csv_structure_validation():
    """Test CSV structure validation"""
    print("[TEST] Testing CSV structure validation...")
    
    processor = CSVProcessor(log_file_path="tests/logs/test_csv.csv")
    old_data, new_data, registry_data = create_test_data()
    
    # Test old format
    old_df = pd.DataFrame(old_data)
    validation_old = processor.validate_csv_structure(old_df, "test_old.csv")
    
    print(f"Old format validation: {validation_old['valid']}")
    print(f"Document columns found: {len(validation_old['document_columns_found'])}")
    
    # Test new format
    new_df = pd.DataFrame(new_data)
    validation_new = processor.validate_csv_structure(new_df, "test_new.csv")
    
    print(f"New format validation: {validation_new['valid']}")
    print(f"Document columns found: {len(validation_new['document_columns_found'])}")
    print(f"Warnings: {validation_new['warnings']}")
    
    assert validation_old['valid'], "Old format should be valid"
    assert validation_new['valid'], "New format should be valid"
    assert len(validation_old['document_columns_found']) == 3, "Old format should have 3 document columns"
    assert len(validation_new['document_columns_found']) == 2, "New format should have 2 document columns"
    
    print("[PASS] CSV structure validation tests passed!\n")


def test_cuit_normalization():
    """Test CUIT normalization"""
    print("[TEST] Testing CUIT normalization...")
    
    processor = CSVProcessor()
    
    test_cases = [
        ('20-12345678-9', '20123456789'),
        ('27 98765432 1', '27987654321'),
        ('30-111-222-333', '30111222333'),
        ('invalid-cuit', ''),
        ('', ''),
        (None, '')
    ]
    
    for input_cuit, expected in test_cases:
        result = processor.normalize_cuit(input_cuit)
        print(f"Input: '{input_cuit}' -> Output: '{result}' (Expected: '{expected}')")
        assert result == expected, f"CUIT normalization failed for {input_cuit}"
    
    print("[PASS] CUIT normalization tests passed!\n")


def test_document_link_extraction():
    """Test document link extraction"""
    print("[TEST] Testing document link extraction...")
    
    processor = CSVProcessor()
    old_data, new_data, _ = create_test_data()
    
    # Test with old format (3 links)
    old_df = pd.DataFrame(old_data)
    old_row = old_df.iloc[0]
    validation_old = processor.validate_csv_structure(old_df, "test")
    links_old = processor.extract_document_links(old_row, validation_old['document_columns_found'])
    
    print(f"Old format links extracted: {len(links_old)}")
    print(f"Links: {links_old}")
    
    # Test with new format (2 links)
    new_df = pd.DataFrame(new_data)
    new_row = new_df.iloc[0]
    validation_new = processor.validate_csv_structure(new_df, "test")
    links_new = processor.extract_document_links(new_row, validation_new['document_columns_found'])
    
    print(f"New format links extracted: {len(links_new)}")
    print(f"Links: {links_new}")
    
    assert len(links_old) == 3, "Old format should extract 3 links"
    assert len(links_new) == 2, "New format should extract 2 links"
    
    print("[PASS] Document link extraction tests passed!\n")


def test_data_mapping():
    """Test data mapping between IDDI and registry"""
    print("[TEST] Testing data mapping...")
    
    processor = CSVProcessor()
    old_data, new_data, registry_data = create_test_data()
    
    # Create DataFrames
    iddi_df = pd.DataFrame(old_data)
    registry_df = pd.DataFrame(registry_data)
    
    # Test mapping
    mapped_df = processor.map_to_registry_format(iddi_df, registry_df)
    
    print(f"Registry rows: {len(registry_df)}")
    print(f"Mapped rows with Carpeta: {mapped_df['Carpeta'].notna().sum()}")
    print(f"Mapped rows with N° de Tramite: {mapped_df['N° de Tramite'].notna().sum()}")
    
    # Check specific mappings
    juan_row = mapped_df[mapped_df['Nombre'] == 'Juan'].iloc[0]
    print(f"Juan's Carpeta: {juan_row['Carpeta'] is not None}")
    print(f"Juan's N° de Tramite: {juan_row['N° de Tramite']}")
    
    assert mapped_df['Carpeta'].notna().sum() > 0, "Should have mapped some Carpeta values"
    assert mapped_df['N° de Tramite'].notna().sum() > 0, "Should have mapped some tramite numbers"
    
    print("[PASS] Data mapping tests passed!\n")


def test_file_consolidation():
    """Test file consolidation with temporary files"""
    print("[TEST] Testing file consolidation...")
    
    # Create temporary directory
    temp_dir = tempfile.mkdtemp()
    
    try:
        processor = CSVProcessor(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        old_data, new_data, _ = create_test_data()
        
        # Create test CSV files
        old_df = pd.DataFrame(old_data)
        new_df = pd.DataFrame(new_data)
        
        old_df.to_csv(os.path.join(temp_dir, "Bandeja de entrada 01-2024.csv"), index=False, encoding='utf-8')
        new_df.to_csv(os.path.join(temp_dir, "Bandeja de entrada 02-2024.csv"), index=False, encoding='utf-8')
        
        # Create inconsistent file (should be skipped)
        old_df.to_csv(os.path.join(temp_dir, "Bandeja de entrada 08-2023.csv"), index=False, encoding='utf-8')
        
        # Test consolidation
        consolidated = processor.consolidate_csv_files(temp_dir)
        
        print(f"Files processed: {consolidated['archivo_origen'].nunique()}")
        print(f"Total records: {len(consolidated)}")
        print(f"Files included: {consolidated['archivo_origen'].unique()}")
        
        assert len(consolidated) == 4, "Should consolidate 4 records (2 files × 2 records each)"
        assert consolidated['archivo_origen'].nunique() == 2, "Should include 2 files (skipping inconsistent one)"
        assert "Bandeja de entrada 08-2023.csv" not in consolidated['archivo_origen'].values, "Should skip inconsistent file"
        
        print("[PASS] File consolidation tests passed!\n")
        
    finally:
        # Cleanup
        shutil.rmtree(temp_dir)


def test_error_logging():
    """Test error logging functionality"""
    print("[TEST] Testing error logging...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        log_path = os.path.join(temp_dir, "test_error_log.csv")
        processor = CSVProcessor(log_file_path=log_path)
        
        # Generate some test errors
        processor.log_error("TEST_ERROR", "This is a test error", "test_record_1")
        processor.log_error("VALIDATION_ERROR", "Missing columns test", "test_record_2")
        
        # Check if log file exists and has content
        assert os.path.exists(log_path), "Log file should exist"
        
        log_df = pd.read_csv(log_path)
        print(f"Log entries created: {len(log_df)}")
        print(f"Error types: {log_df['Error_Type'].tolist()}")
        
        assert len(log_df) == 2, "Should have 2 log entries"
        assert "TEST_ERROR" in log_df['Error_Type'].values, "Should contain test error"
        
        print("[PASS] Error logging tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


def run_all_tests():
    """Run all tests for CSV processor module"""
    print("[START] Starting CSV Processor Module Tests\n")
    print("=" * 50)
    
    try:
        test_csv_structure_validation()
        test_cuit_normalization()
        test_document_link_extraction()
        test_data_mapping()
        test_file_consolidation()
        test_error_logging()
        
        print("=" * 50)
        print("[SUCCESS] All CSV Processor tests passed successfully!")
        print("Module 1 is ready for integration.")
        
    except Exception as e:
        print(f"[ERROR] Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    run_all_tests()