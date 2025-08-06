"""
Module 1: CSV Processing & Validation
Handles IDDI CSV files with structure validation and data mapping
"""

import pandas as pd
import os
import glob
import logging
from typing import Dict, List, Tuple, Optional
from datetime import datetime


class CSVProcessor:
    def __init__(self, log_file_path: str = "logs/csv_processing.csv"):
        self.log_file_path = log_file_path
        self.setup_logging()
        
        # Expected columns for validation
        self.required_columns = [
            'Título',
            'Folio / Expediente', 
            'Solicitante',
            'Información General_CUIT del Usuario',
            'Completar en caso de representar a un tercero (Persona Física o Jurídica)_CUIT del Representado',
            'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Nombre o Razón Social del representado'
        ]
        
        # Document link columns (may vary between formats)
        self.document_columns = [
            'Información General_Formulario de Adhesión a Notificaciones',
            'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario',
            'Completar en caso de representar a un tercero (Persona Física o Jurídica)_Acta de Designación del Administrador legitimado'
        ]
    
    def setup_logging(self):
        """Setup structured logging to CSV format"""
        os.makedirs(os.path.dirname(self.log_file_path), exist_ok=True)
        
        # Create log file with headers if it doesn't exist
        if not os.path.exists(self.log_file_path):
            with open(self.log_file_path, 'w', encoding='utf-8') as f:
                f.write("Date,Time,Module,Error_Type,Details,Record_ID\n")
    
    def log_error(self, error_type: str, details: str, record_id: str = ""):
        """Log error to structured CSV format"""
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        
        with open(self.log_file_path, 'a', encoding='utf-8') as f:
            f.write(f"{date_str},{time_str},CSV_Processor,{error_type},{details},{record_id}\n")
    
    def validate_csv_structure(self, df: pd.DataFrame, file_path: str) -> Dict:
        """Validate CSV structure and detect changes"""
        result = {
            'valid': True,
            'missing_columns': [],
            'extra_columns': [],
            'document_columns_found': [],
            'warnings': []
        }
        
        current_columns = set(df.columns)
        required_columns = set(self.required_columns)
        
        # Check for missing required columns
        missing = required_columns - current_columns
        if missing:
            result['missing_columns'] = list(missing)
            result['valid'] = False
            self.log_error("MISSING_COLUMNS", f"Missing columns: {missing}", file_path)
        
        # Check which document columns are present
        for doc_col in self.document_columns:
            if doc_col in current_columns:
                result['document_columns_found'].append(doc_col)
        
        # Log if document columns structure changed
        if len(result['document_columns_found']) != len(self.document_columns):
            missing_docs = set(self.document_columns) - set(result['document_columns_found'])
            result['warnings'].append(f"Document columns missing: {missing_docs}")
            self.log_error("STRUCTURE_CHANGE", 
                         f"Expected {len(self.document_columns)} document columns, found {len(result['document_columns_found'])}", 
                         file_path)
        
        return result
    
    def normalize_cuit(self, cuit: str) -> str:
        """Normalize CUIT format (remove dashes and spaces)"""
        if pd.isna(cuit):
            return ""
        
        cuit_str = str(cuit).strip().replace('-', '').replace(' ', '')
        return cuit_str if cuit_str.isdigit() else ""
    
    def clean_numeric_fields(self, value):
        """Clean numeric fields (handle floats that should be integers)"""
        if pd.notna(value):
            if isinstance(value, float) and value.is_integer():
                return int(value)
            elif isinstance(value, str) and value.replace('.', '').replace('-', '').isdigit():
                try:
                    num = float(value)
                    if num.is_integer():
                        return int(num)
                except:
                    pass
        return value
    
    def extract_document_links(self, row: pd.Series, available_columns: List[str]) -> List[str]:
        """Extract document links from available columns"""
        links = []
        
        for col in available_columns:
            if col in self.document_columns and col in row.index:
                if pd.notna(row[col]):
                    value = str(row[col]).strip()
                    if value and value.lower() not in ['nan', 'null', '']:
                        links.append(value)
        
        return links
    
    def consolidate_csv_files(self, csv_folder: str, 
                            inconsistent_files: List[str] = None) -> pd.DataFrame:
        """Consolidate multiple CSV files into one dataset"""
        if inconsistent_files is None:
            inconsistent_files = [
                'Bandeja de entrada 08-2023.csv',
                'Bandeja de entrada 09-2023.csv', 
                'Bandeja de entrada 11-2023.csv'
            ]
        
        csv_files = glob.glob(os.path.join(csv_folder, "*.csv"))
        dataframes = []
        
        for file_path in csv_files:
            file_name = os.path.basename(file_path)
            
            # Skip inconsistent files
            if file_name in inconsistent_files:
                self.log_error("SKIPPED_FILE", f"Inconsistent file skipped: {file_name}", file_name)
                continue
            
            try:
                df = pd.read_csv(file_path, encoding='utf-8')
                
                # Validate structure
                validation = self.validate_csv_structure(df, file_name)
                if not validation['valid']:
                    self.log_error("INVALID_STRUCTURE", f"File has invalid structure", file_name)
                    continue
                
                # Add metadata
                df['archivo_origen'] = file_name
                
                # Extract date from filename (MM-YYYY format)
                try:
                    parts = file_name.replace('Bandeja de entrada ', '').replace('.csv', '').split('-')
                    mes, año = int(parts[0]), int(parts[1])
                    df['año_origen'] = año
                    df['mes_origen'] = mes
                except Exception as e:
                    self.log_error("DATE_EXTRACTION", f"Could not extract date from filename: {e}", file_name)
                
                dataframes.append(df)
                
            except Exception as e:
                self.log_error("FILE_READ_ERROR", f"Error reading file: {str(e)}", file_name)
                continue
        
        if not dataframes:
            raise Exception("No valid CSV files found to consolidate")
        
        # Consolidate and sort
        consolidated = pd.concat(dataframes, ignore_index=True)
        consolidated = consolidated.sort_values(['año_origen', 'mes_origen', 'Fecha de recepción de solicitud'])
        consolidated = consolidated.drop(['año_origen', 'mes_origen'], axis=1)
        
        return consolidated
    
    def process_single_csv(self, file_path: str) -> pd.DataFrame:
        """Process a single CSV file (for new downloads from IDDI)"""
        try:
            df = pd.read_csv(file_path, encoding='utf-8')
            
            # Validate structure
            validation = self.validate_csv_structure(df, file_path)
            if not validation['valid']:
                raise Exception(f"Invalid CSV structure: {validation['missing_columns']}")
            
            # Clean CUIT fields
            if 'Información General_CUIT del Usuario' in df.columns:
                df['Información General_CUIT del Usuario'] = df['Información General_CUIT del Usuario'].apply(self.normalize_cuit)
            
            if 'Completar en caso de representar a un tercero (Persona Física o Jurídica)_CUIT del Representado' in df.columns:
                df['Completar en caso de representar a un tercero (Persona Física o Jurídica)_CUIT del Representado'] = \
                    df['Completar en caso de representar a un tercero (Persona Física o Jurídica)_CUIT del Representado'].apply(self.normalize_cuit)
            
            # Clean numeric fields
            if 'Folio / Expediente' in df.columns:
                df['Folio / Expediente'] = df['Folio / Expediente'].apply(self.clean_numeric_fields)
            
            return df
            
        except Exception as e:
            self.log_error("PROCESSING_ERROR", f"Error processing CSV: {str(e)}", file_path)
            raise
    
    def map_to_registry_format(self, iddi_df: pd.DataFrame, registry_df: pd.DataFrame) -> pd.DataFrame:
        """Map IDDI data to registry format using CUIT matching"""
        
        # Create CUIT mapping from IDDI data
        cuit_mapping = {}
        for idx, row in iddi_df.iterrows():
            cuit = row['Información General_CUIT del Usuario']
            if pd.notna(cuit) and str(cuit).strip():
                cuit_clean = self.normalize_cuit(cuit)
                if cuit_clean and cuit_clean not in cuit_mapping:
                    cuit_mapping[cuit_clean] = row
        
        # Create result dataframe
        result_df = registry_df.copy()
        
        # Initialize new columns if they don't exist
        if 'Carpeta' not in result_df.columns:
            result_df['Carpeta'] = None
        if 'N° de Tramite' not in result_df.columns:
            result_df['N° de Tramite'] = None
        
        # Map data
        for idx, registro in result_df.iterrows():
            cuit_registro = registro['NumeroCuit']
            
            if pd.notna(cuit_registro) and str(cuit_registro).strip():
                cuit_clean = self.normalize_cuit(str(cuit_registro))
                
                if cuit_clean in cuit_mapping:
                    iddi_data = cuit_mapping[cuit_clean]
                    
                    # Extract document links
                    validation = self.validate_csv_structure(iddi_df, "current_iddi")
                    links = self.extract_document_links(iddi_data, validation['document_columns_found'])
                    
                    if links:
                        result_df.at[idx, 'Carpeta'] = ' '.join(links)
                    
                    # Map folio/expediente
                    if 'Folio / Expediente' in iddi_data.index and pd.notna(iddi_data['Folio / Expediente']):
                        folio = self.clean_numeric_fields(iddi_data['Folio / Expediente'])
                        result_df.at[idx, 'N° de Tramite'] = folio
        
        return result_df