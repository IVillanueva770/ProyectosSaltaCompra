"""
Test script for Module 4: Document Download & Upload
Tests document downloading, broken link handling, and batch processing
"""

import os
import sys
import tempfile
import shutil
from unittest.mock import Mock, patch
import requests
import json

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules'))

from document_downloader import DocumentDownloader


def create_test_provider_data():
    """Create test provider data for document download testing"""
    
    # Provider with working links (we'll mock these)
    provider_with_docs = {
        'Información General_CUIT del Usuario': '20123456789',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': 'Test Company A',
        'Información General_Formulario de Adhesión a Notificaciones': 'http://example.com/doc1.pdf',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario': 'http://example.com/doc2.pdf',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Acta de Designación del Administrador legitimado': 'http://example.com/doc3.pdf'
    }
    
    # Provider with broken links
    provider_with_broken_links = {
        'Información General_CUIT del Usuario': '27987654321',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': 'Test Company B',
        'Información General_Formulario de Adhesión a Notificaciones': 'http://broken-link.com/doc1.pdf',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario': 'http://broken-link.com/doc2.pdf',
    }
    
    # Provider with no documents
    provider_no_docs = {
        'Información General_CUIT del Usuario': '30111222333',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': 'Test Company C',
    }
    
    # Provider with mixed links (some working, some broken)
    provider_mixed = {
        'Información General_CUIT del Usuario': '20555666777',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado': 'Test Company D',
        'Información General_Formulario de Adhesión a Notificaciones': 'http://example.com/working.pdf',
        'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario': 'http://broken.com/broken.pdf',
    }
    
    return [provider_with_docs, provider_with_broken_links, provider_no_docs, provider_mixed]


class MockResponse:
    """Mock response for testing HTTP requests"""
    
    def __init__(self, content: bytes, status_code: int = 200, headers: dict = None):
        self.content = content
        self.status_code = status_code
        self.headers = headers or {'content-type': 'application/pdf'}
    
    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(f"HTTP {self.status_code} Error")
    
    def iter_content(self, chunk_size=8192):
        """Yield content in chunks"""
        for i in range(0, len(self.content), chunk_size):
            yield self.content[i:i + chunk_size]


def mock_requests_get(url, **kwargs):
    """Mock requests.get for testing"""
    
    # Working URLs
    if 'example.com' in url:
        return MockResponse(b'PDF content here - test document', 200)
    
    # Broken URLs
    elif 'broken' in url:
        raise requests.exceptions.ConnectionError("Connection failed")
    
    # Default case
    else:
        raise requests.exceptions.Timeout("Request timeout")


def test_filename_extraction():
    """Test filename extraction from URLs"""
    print("[TEST] Testing filename extraction...")
    
    downloader = DocumentDownloader()
    
    test_cases = [
        ('http://example.com/document.pdf', 'document.pdf'),
        ('https://firebase.com/path/to/file.pdf?token=123', 'file.pdf'),
        ('http://site.com/folder/test%20document.pdf', 'test document.pdf'),
        ('http://malformed-url-without-extension', 'document_'),  # Will get hash suffix
        ('', 'document_'),  # Will get timestamp suffix
    ]
    
    for url, expected_pattern in test_cases:
        result = downloader.extract_filename_from_url(url)
        print(f"URL: '{url}' -> Filename: '{result}'")
        
        if expected_pattern.endswith('_'):
            # For dynamic filenames, just check the pattern
            assert result.startswith(expected_pattern), f"Expected pattern {expected_pattern} in {result}"
        else:
            assert result == expected_pattern, f"Expected {expected_pattern}, got {result}"
    
    print("[PASS] Filename extraction tests passed!\n")


def test_filename_sanitization():
    """Test filename sanitization for Windows"""
    print("[TEST] Testing filename sanitization...")
    
    downloader = DocumentDownloader()
    
    test_cases = [
        ('normal_file.pdf', 'normal_file.pdf'),
        ('file<with>invalid:chars.pdf', 'file_with_invalid_chars.pdf'),
        ('file/with\\path|chars?.pdf', 'file_with_path_chars_.pdf'),
        ('a' * 250 + '.pdf', True),  # Should be truncated
    ]
    
    for input_name, expected in test_cases:
        result = downloader.sanitize_filename(input_name)
        print(f"Input: '{input_name[:50]}...' -> Output: '{result[:50]}...'")
        
        if expected is True:
            # Check length constraint
            assert len(result) <= 200, f"Filename too long: {len(result)}"
        else:
            assert result == expected, f"Expected {expected}, got {result}"
    
    print("[PASS] Filename sanitization tests passed!\n")


@patch('requests.get', side_effect=mock_requests_get)
def test_single_file_download(mock_get):
    """Test downloading a single file"""
    print("[TEST] Testing single file download...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        
        # Test successful download
        working_url = "http://example.com/test_document.pdf"
        destination = os.path.join(temp_dir, "downloaded_doc.pdf")
        
        result = downloader.download_file(working_url, destination)
        
        print(f"Download result: Success={result['success']}, Size={result['file_size']} bytes")
        
        assert result['success'], f"Download should succeed: {result['error']}"
        assert os.path.exists(destination), "Downloaded file should exist"
        assert result['file_size'] > 0, "File should have content"
        
        # Test broken link
        broken_url = "http://broken-link.com/document.pdf"
        broken_destination = os.path.join(temp_dir, "broken_doc.pdf")
        
        broken_result = downloader.download_file(broken_url, broken_destination)
        
        print(f"Broken download result: Success={broken_result['success']}, Error={broken_result['error']}")
        
        assert not broken_result['success'], "Broken download should fail"
        assert broken_result['error'] is not None, "Should have error message"
        assert not os.path.exists(broken_destination), "Broken download shouldn't create file"
        
        print("[PASS] Single file download tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


@patch('requests.get', side_effect=mock_requests_get)
def test_broken_link_file_creation(mock_get):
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
        
        print(f"Broken link file content: {content[:100]}...")
        
        assert "LINK ROTO" in content, "Should contain broken link marker"
        assert broken_url in content, "Should contain original URL"
        
        print("[PASS] Broken link file creation tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


@patch('requests.get', side_effect=mock_requests_get)
def test_multiple_document_download(mock_get):
    """Test downloading multiple documents"""
    print("[TEST] Testing multiple document download...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        
        # Mix of working and broken links
        links = [
            "http://example.com/doc1.pdf",
            "http://example.com/doc2.pdf",
            "http://broken-link.com/doc3.pdf",
            "",  # Empty link
            "http://example.com/doc4.pdf"
        ]
        
        destination_folder = os.path.join(temp_dir, "documents")
        result = downloader.download_documents_from_links(links, destination_folder, "test_provider")
        
        print(f"Batch download results:")
        print(f"  Total links: {result['total_links']}")
        print(f"  Successful: {result['successful_downloads']}")
        print(f"  Failed: {result['failed_downloads']}")
        print(f"  Broken links: {result['broken_links']}")
        print(f"  Downloaded files: {len(result['downloaded_files'])}")
        print(f"  Broken link files: {len(result['broken_link_files'])}")
        
        assert result['total_links'] == 5, "Should process all 5 links"
        assert result['successful_downloads'] == 3, "Should download 3 working files"
        assert result['failed_downloads'] == 2, "Should fail on 2 links (broken + empty)"
        assert result['broken_links'] == 1, "Should create 1 broken link file"
        
        # Check that files were created
        assert len(result['downloaded_files']) == 3, "Should have 3 downloaded files"
        assert len(result['broken_link_files']) == 1, "Should have 1 broken link file"
        
        for file_path in result['downloaded_files']:
            assert os.path.exists(file_path), f"Downloaded file should exist: {file_path}"
        
        for file_path in result['broken_link_files']:
            assert os.path.exists(file_path), f"Broken link file should exist: {file_path}"
        
        print("[PASS] Multiple document download tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


@patch('requests.get', side_effect=mock_requests_get)
def test_provider_document_processing(mock_get):
    """Test processing documents for a single provider"""
    print("[TEST] Testing provider document processing...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        providers_data = create_test_provider_data()
        
        # Test provider with documents
        provider = providers_data[0]  # Provider with working docs
        base_folder = os.path.join(temp_dir, "providers")
        
        result = downloader.process_provider_documents(provider, base_folder)
        
        print(f"Provider processing results:")
        print(f"  CUIT: {result['provider_cuit']}")
        print(f"  Company: {result['provider_company']}")
        print(f"  Total links: {result['total_links']}")
        print(f"  Successful downloads: {result['successful_downloads']}")
        print(f"  Folder created: {result['folder_path']}")
        
        assert result['provider_cuit'] == '20123456789', "Should extract correct CUIT"
        assert result['provider_company'] == 'Test Company A', "Should extract correct company name"
        assert result['total_links'] == 3, "Should find 3 document links"
        assert result['successful_downloads'] == 3, "Should download all 3 documents"
        assert result['folder_path'] is not None, "Should create provider folder"
        
        # Check that provider folder exists
        assert os.path.exists(result['folder_path']), "Provider folder should exist"
        
        # Test provider with no documents
        provider_no_docs = providers_data[2]  # Provider without docs
        result_no_docs = downloader.process_provider_documents(provider_no_docs, base_folder)
        
        print(f"No docs provider: Links={result_no_docs['total_links']}, Message='{result_no_docs['message']}'")
        
        assert result_no_docs['total_links'] == 0, "Should have no document links"
        assert result_no_docs['message'] == 'No document links found', "Should have appropriate message"
        
        print("[PASS] Provider document processing tests passed!\n")
        
    finally:
        shutil.rmtree(temp_dir)


@patch('requests.get', side_effect=mock_requests_get)
def test_batch_provider_processing(mock_get):
    """Test batch processing of multiple providers"""
    print("[TEST] Testing batch provider processing...")
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        downloader = DocumentDownloader(log_file_path=os.path.join(temp_dir, "test_log.csv"))
        providers_data = create_test_provider_data()
        
        base_folder = os.path.join(temp_dir, "batch_providers")
        result = downloader.batch_process_providers(providers_data, base_folder)
        
        print(f"Batch processing results:")
        print(f"  Total providers: {result['total_providers']}")
        print(f"  Processed: {result['processed_providers']}")
        print(f"  With documents: {result['providers_with_documents']}")
        print(f"  Total downloads: {result['total_downloads']}")
        print(f"  Total broken links: {result['total_broken_links']}")
        print(f"  Summary: {result['summary']}")
        
        assert result['total_providers'] == 4, "Should process 4 providers"
        assert result['processed_providers'] == 4, "Should complete all providers"
        assert result['providers_with_documents'] >= 2, "Should have providers with documents"
        assert result['total_downloads'] > 0, "Should download some documents"
        
        # Check individual results
        assert len(result['provider_results']) == 4, "Should have result for each provider"
        
        # Verify some folders were created
        created_folders = 0
        for provider_result in result['provider_results']:
            if provider_result.get('folder_path') and os.path.exists(provider_result['folder_path']):
                created_folders += 1
        
        print(f"Created folders: {created_folders}")
        assert created_folders > 0, "Should create at least some provider folders"
        
        print("[PASS] Batch provider processing tests passed!\n")
        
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
    print("[START] Starting Document Downloader Module Tests\n")
    print("=" * 50)
    
    try:
        test_filename_extraction()
        test_filename_sanitization()
        test_single_file_download()
        test_broken_link_file_creation()
        test_multiple_document_download()
        test_provider_document_processing()
        test_batch_provider_processing()
        test_error_logging()
        
        print("=" * 50)
        print("[SUCCESS] All Document Downloader tests passed successfully!")
        print("Module 4 is ready for integration.")
        
    except Exception as e:
        print(f"[ERROR] Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    return True


if __name__ == "__main__":
    run_all_tests()