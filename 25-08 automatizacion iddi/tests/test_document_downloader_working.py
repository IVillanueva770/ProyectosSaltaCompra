"""
Test script for Module 4: Document Download & Upload (Working version)
Tests core functionality with minimal dependencies
"""

import os
import sys
import tempfile
import shutil

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules'))

from document_downloader_minimal import DocumentDownloader


def test_filename_extraction():
    """Test filename extraction from URLs"""
    print("[TEST] Testing filename extraction...")
    
    downloader = DocumentDownloader()
    
    test_cases = [
        ('http://example.com/document.pdf', 'document.pdf'),
        ('https://firebase.com/path/to/file.pdf?token=123', 'file.pdf'),
        ('http://site.com/folder/test%20document.pdf', 'test document.pdf'),
    ]
    
    for url, expected_pattern in test_cases:
        result = downloader.extract_filename_from_url(url)
        print(f"URL: '{url}' -> Filename: '{result}'")
        assert expected_pattern in result, f"Expected pattern {expected_pattern} in {result}"
    
    print("[PASS] Filename extraction tests passed!\n")


def test_filename_sanitization():
    """Test filename sanitization for Windows"""
    print("[TEST] Testing filename sanitization...")
    
    downloader = DocumentDownloader()
    
    test_cases = [
        ('normal_file.pdf', 'normal_file.pdf'),
        ('file<with>invalid:chars.pdf', 'file_with_invalid_chars.pdf'),
        ('file/with\\path|chars?.pdf', 'file_with_path_chars_.pdf'),
    ]
    
    for input_name, expected in test_cases:
        result = downloader.sanitize_filename(input_name)
        print(f"Input: '{input_name}' -> Output: '{result}'")
        assert result == expected, f"Expected {expected}, got {result}"
    
    print("[PASS] Filename sanitization tests passed!\n")


def test_broken_link_file_creation():
    """Test creation of broken link files"""
    print("[TEST] Testing broken link file creation...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        
        # Test broken link file creation
        broken_url = "http://this-will-fail.com/document.pdf"
        destination = os.path.join(temp_dir, "test_document.pdf")
        
        success = downloader.create_broken_link_file(destination, broken_url)
        
        assert success, "Should successfully create broken link file"
        
        # Check if the broken link file exists
        expected_file = os.path.join(temp_dir, "test_document_LINK_ROTO.txt")
        assert os.path.exists(expected_file), "Broken link file should exist"
        
        # Check file content
        with open(expected_file, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"Broken link file content preview: {content[:100]}...")
        
        assert "LINK ROTO" in content, "Should contain broken link marker"
        assert broken_url in content, "Should contain original URL"
        
        print("[PASS] Broken link file creation tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


def test_provider_data_processing():
    """Test processing provider data structure"""
    print("[TEST] Testing provider data processing...")
    
    # Create test provider data
    provider_data = {
        'Información General_CUIT del Usuario': '20123456789',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': 'Test Company A',
        'Información General_Formulario de Adhesión a Notificaciones': 'http://example.com/doc1.pdf',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario': 'http://example.com/doc2.pdf',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Acta de Designación del Administrador legitimado': 'http://example.com/doc3.pdf'
    }
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        base_folder = os.path.join(temp_dir, "providers")
        
        result = downloader.process_provider_documents(provider_data, base_folder)
        
        print(f"Provider processing results:")
        print(f"  CUIT: {result['provider_cuit']}")
        print(f"  Company: {result['provider_company']}")
        print(f"  Total links: {result['total_links']}")
        print(f"  Extracted links: {len(result['extracted_links'])}")
        print(f"  Message: {result['message']}")
        
        assert result['provider_cuit'] == '20123456789', "Should extract correct CUIT"
        assert result['provider_company'] == 'Test Company A', "Should extract correct company name"
        assert result['total_links'] == 3, "Should find 3 document links"
        assert len(result['extracted_links']) == 3, "Should extract all 3 links"
        
        print("[PASS] Provider data processing tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


def test_provider_no_documents():
    """Test provider with no documents"""
    print("[TEST] Testing provider with no documents...")
    
    # Provider with no document links
    provider_data = {
        'Información General_CUIT del Usuario': '30111222333',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': 'Test Company No Docs',
    }
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        base_folder = os.path.join(temp_dir, "providers")
        
        result = downloader.process_provider_documents(provider_data, base_folder)
        
        print(f"No-docs provider results:")
        print(f"  CUIT: {result['provider_cuit']}")
        print(f"  Total links: {result['total_links']}")
        print(f"  Message: {result['message']}")
        
        assert result['provider_cuit'] == '30111222333', "Should extract correct CUIT"
        assert result['total_links'] == 0, "Should have no document links"
        assert result['message'] == 'No document links found', "Should have appropriate message"
        
        print("[PASS] Provider with no documents tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


def test_error_logging():
    """Test error logging functionality"""
    print("[TEST] Testing error logging...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        log_path = os.path.join(temp_dir, "test_error_log.csv")
        downloader = DocumentDownloader(log_file_path=log_path)
        
        # Generate test errors
        downloader.log_error("DOWNLOAD_FAILED", "Test download failure", "test_url")
        downloader.log_error("FILENAME_ERROR", "Could not extract filename", "provider_123")
        
        # Check log file
        assert os.path.exists(log_path), "Log file should exist"
        
        with open(log_path, 'r', encoding='utf-8') as f:
            log_content = f.read()
        
        print(f"Log content preview: {log_content[:200]}...")
        
        assert "DOWNLOAD_FAILED" in log_content, "Should contain download error"
        assert "FILENAME_ERROR" in log_content, "Should contain filename error"
        assert "Document_Downloader" in log_content, "Should contain module name"
        
        print("[PASS] Error logging tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


def run_all_tests():
    """Run all tests for document downloader module"""
    print("[START] Starting Document Downloader Module Tests (Core Functions)\n")
    print("=" * 50)
    
    try:
        test_filename_extraction()
        test_filename_sanitization()
        test_broken_link_file_creation()
        test_provider_data_processing()
        test_provider_no_documents()
        test_error_logging()
        
        print("=" * 50)
        print("[SUCCESS] All core Document Downloader tests passed!")
        print("Module 4 core functionality is working correctly.")
        print("\n[INFO] For full download functionality:")
        print("  1. Install: pip install requests")
        print("  2. Use the complete document_downloader.py module")
        print("  3. Ensure internet connectivity for actual downloads")
        print("\nModule 4 is ready for integration!")
        
    except Exception as e:
        print(f"[ERROR] Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    run_all_tests()