"""
Module 4: Document Download & Upload (Minimal version for testing)
Core functionality without external dependencies
"""

import os
import time
from typing import List, Dict, Tuple, Optional
from urllib.parse import urlparse
import pandas as pd
from datetime import datetime


class DocumentDownloader:
    def __init__(self, log_file_path: str = "logs/document_downloader.csv"):
        self.log_file_path = log_file_path
        self.setup_logging()
    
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
    
    def process_provider_documents(self, provider_data: Dict, base_folder: str) -> Dict[str, any]:
        """Process documents for a single provider (structure analysis only)"""
        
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
        
        # Create provider folder structure (but don't download)
        safe_company_name = self.sanitize_filename(company_name)
        provider_folder = os.path.join(base_folder, safe_company_name)
        
        return {
            'provider_cuit': cuit,
            'provider_company': company_name,
            'total_links': len(links),
            'successful_downloads': 0,  # Would be set after actual download
            'failed_downloads': 0,
            'broken_links': 0,
            'folder_path': provider_folder,
            'extracted_links': links,
            'message': f'Found {len(links)} document links (download functionality requires requests module)'
        }