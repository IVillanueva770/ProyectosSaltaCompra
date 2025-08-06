"""
Module 4: Document Download & Upload
Downloads documents from Firebase URLs and handles broken links
"""

import requests
import os
import time
from typing import List, Dict, Tuple, Optional
from urllib.parse import urlparse
import pandas as pd
from datetime import datetime


class DocumentDownloader:
    def __init__(self, log_file_path: str = "logs/document_downloader.csv", 
                 retry_attempts: int = 3, timeout: int = 30):
        self.log_file_path = log_file_path
        self.retry_attempts = retry_attempts
        self.timeout = timeout
        self.setup_logging()
        
        # Common headers to appear as a normal browser
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
    
    def setup_logging(self):
        """Setup structured logging to CSV format"""
        os.makedirs(os.path.dirname(self.log_file_path), exist_ok=True)
        
        if not os.path.exists(self.log_file_path):
            with open(self.log_file_path, 'w', encoding='utf-8') as f:
                f.write("Date,Time,Module,Error_Type,Details,Record_ID\n")
    
    def log_error(self, error_type: str, details: str, record_id: str = ""):
        """Log error to structured CSV format"""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        
        with open(self.log_file_path, 'a', encoding='utf-8') as f:
            f.write(f"{date_str},{time_str},Document_Downloader,{error_type},{details},{record_id}\n")
    
    def extract_filename_from_url(self, url: str) -> str:
        """Extract filename from Firebase URL"""
        try:
            # Firebase URLs often have the filename in the path
            parsed = urlparse(url)
            path_parts = parsed.path.split('/')
            
            # Look for filename in path
            for part in reversed(path_parts):
                if part and '.' in part:
                    # Clean up Firebase-specific prefixes
                    filename = part
                    if filename.startswith('o%2F'):
                        filename = filename[4:]  # Remove 'o%2F' prefix
                    
                    # URL decode common characters
                    filename = filename.replace('%20', ' ').replace('%2F', '_').replace('%3A', '_')
                    
                    # Ensure safe filename
                    filename = self.sanitize_filename(filename)
                    return filename
            
            # Fallback: generate filename from URL hash
            url_hash = str(abs(hash(url)))[:8]
            return f"document_{url_hash}.pdf"
            
        except Exception as e:
            self.log_error("FILENAME_EXTRACTION", f"Could not extract filename from URL: {str(e)}", url)
            return f"document_{int(time.time())}.pdf"
    
    def sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for Windows filesystem"""
        # Remove or replace invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Limit length
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:190] + ext
        
        return filename
    
    def download_file(self, url: str, destination_path: str) -> Dict[str, any]:
        """Download a single file with retry logic"""
        result = {
            'success': False,
            'file_path': None,
            'error': None,
            'file_size': 0,
            'attempts': 0
        }
        
        if not url or url.strip() == '':
            result['error'] = "Empty URL"
            return result
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(destination_path), exist_ok=True)
        
        for attempt in range(self.retry_attempts):
            result['attempts'] = attempt + 1
            
            try:
                response = requests.get(url, headers=self.headers, timeout=self.timeout, stream=True)
                response.raise_for_status()
                
                # Check content type
                content_type = response.headers.get('content-type', '').lower()
                
                # Write file
                with open(destination_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                
                # Verify file was created and has content
                if os.path.exists(destination_path):
                    file_size = os.path.getsize(destination_path)
                    if file_size > 0:
                        result['success'] = True
                        result['file_path'] = destination_path
                        result['file_size'] = file_size
                        return result
                    else:
                        os.remove(destination_path)
                        result['error'] = "Downloaded file is empty"
                
            except requests.exceptions.RequestException as e:
                result['error'] = f"Request failed: {str(e)}"
                if attempt < self.retry_attempts - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                    continue
            except Exception as e:
                result['error'] = f"Unexpected error: {str(e)}"
                break
        
        return result
    
    def create_broken_link_file(self, destination_path: str, broken_url: str) -> bool:
        """Create a text file indicating broken link"""
        try:
            # Change extension to .txt
            base_path = os.path.splitext(destination_path)[0]
            txt_path = f"{base_path}_LINK_ROTO.txt"
            
            os.makedirs(os.path.dirname(txt_path), exist_ok=True)
            
            content = f"LINK ROTO\n\nURL Original: {broken_url}\n\nFecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return True
            
        except Exception as e:
            self.log_error("BROKEN_LINK_FILE", f"Could not create broken link file: {str(e)}", broken_url)
            return False
    
    def download_documents_from_links(self, links: List[str], destination_folder: str, 
                                    record_id: str = "") -> Dict[str, any]:
        """Download multiple documents from a list of links"""
        result = {
            'total_links': len(links),
            'successful_downloads': 0,
            'failed_downloads': 0,
            'broken_links': 0,
            'downloaded_files': [],
            'broken_link_files': [],
            'errors': []
        }
        
        if not links:
            return result
        
        os.makedirs(destination_folder, exist_ok=True)
        
        for i, url in enumerate(links):
            if not url or url.strip() == '':
                result['failed_downloads'] += 1
                continue
            
            try:
                # Extract filename
                filename = self.extract_filename_from_url(url)
                destination_path = os.path.join(destination_folder, filename)
                
                # Download file
                download_result = self.download_file(url, destination_path)
                
                if download_result['success']:
                    result['successful_downloads'] += 1
                    result['downloaded_files'].append(destination_path)
                    
                else:
                    # Create broken link file
                    if self.create_broken_link_file(destination_path, url):
                        result['broken_links'] += 1
                        result['broken_link_files'].append(destination_path.replace('.pdf', '_LINK_ROTO.txt'))
                    
                    result['failed_downloads'] += 1
                    result['errors'].append(f"Link {i+1}: {download_result['error']}")
                    
                    # Log the error
                    self.log_error("DOWNLOAD_FAILED", 
                                 f"Failed to download {url}: {download_result['error']}", 
                                 record_id)
                
            except Exception as e:
                result['failed_downloads'] += 1
                result['errors'].append(f"Link {i+1}: Unexpected error - {str(e)}")
                self.log_error("DOWNLOAD_ERROR", f"Error processing {url}: {str(e)}", record_id)
        
        return result
    
    def process_provider_documents(self, provider_data: Dict, base_folder: str) -> Dict[str, any]:
        """Process documents for a single provider"""
        
        # Extract provider info
        cuit = provider_data.get('Información General_CUIT del Usuario', 'unknown_cuit')
        company_name = provider_data.get('Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado', 'Unknown_Company')
        
        # Extract document links (handle both old and new format)
        links = []
        
        # Document link columns (may vary between formats)
        document_columns = [
            'Información General_Formulario de Adhesión a Notificaciones',
            'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario',
            'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Acta de Designación del Administrador legitimado'
        ]
        
        for col in document_columns:
            if col in provider_data and pd.notna(provider_data[col]):
                link = str(provider_data[col]).strip()
                if link and link.lower() not in ['nan', 'null', '']:
                    links.append(link)
        
        if not links:
            return {
                'provider_cuit': cuit,
                'provider_company': company_name,
                'total_links': 0,
                'successful_downloads': 0,
                'failed_downloads': 0,
                'broken_links': 0,
                'folder_path': None,
                'message': 'No document links found'
            }
        
        # Create provider folder
        safe_company_name = self.sanitize_filename(company_name)
        provider_folder = os.path.join(base_folder, safe_company_name)
        
        # Download documents
        download_result = self.download_documents_from_links(links, provider_folder, cuit)
        
        # Add provider info to result
        download_result.update({
            'provider_cuit': cuit,
            'provider_company': company_name,
            'folder_path': provider_folder if download_result['successful_downloads'] > 0 or download_result['broken_links'] > 0 else None
        })
        
        return download_result
    
    def batch_process_providers(self, providers_data: List[Dict], base_folder: str) -> Dict[str, any]:
        """Process documents for multiple providers"""
        
        batch_result = {
            'total_providers': len(providers_data),
            'processed_providers': 0,
            'providers_with_documents': 0,
            'total_downloads': 0,
            'total_broken_links': 0,
            'provider_results': [],
            'summary': {}
        }
        
        for provider_data in providers_data:
            try:
                result = self.process_provider_documents(provider_data, base_folder)
                batch_result['provider_results'].append(result)
                batch_result['processed_providers'] += 1
                
                if result.get('total_links', 0) > 0:
                    batch_result['providers_with_documents'] += 1
                    batch_result['total_downloads'] += result.get('successful_downloads', 0)
                    batch_result['total_broken_links'] += result.get('broken_links', 0)
                
            except Exception as e:
                cuit = provider_data.get('Información General_CUIT del Usuario', 'unknown')
                self.log_error("PROVIDER_PROCESSING", f"Failed to process provider {cuit}: {str(e)}", cuit)
                batch_result['provider_results'].append({
                    'provider_cuit': cuit,
                    'error': str(e),
                    'success': False
                })
        
        # Create summary
        batch_result['summary'] = {
            'success_rate': f"{(batch_result['total_downloads'] / max(1, batch_result['total_downloads'] + batch_result['total_broken_links'])) * 100:.1f}%",
            'providers_processed': f"{batch_result['processed_providers']}/{batch_result['total_providers']}",
            'documents_downloaded': batch_result['total_downloads'],
            'broken_links_handled': batch_result['total_broken_links']
        }
        
        return batch_result