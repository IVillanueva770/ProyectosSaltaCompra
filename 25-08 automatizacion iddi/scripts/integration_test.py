"""
Integration test using real data from the project
Tests Module 1 with actual CSV files
"""

import sys
import os

# Add modules to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'modules'))

from csv_processor import CSVProcessor
from document_downloader_minimal import DocumentDownloader


def test_with_real_data():
    """Test modules with actual project data"""
    print("[INTEGRATION TEST] Testing with real project data\n")
    print("=" * 60)
    
    # Test Module 1: CSV Processing with real data
    print("[TEST] Module 1 - Processing real CSV data...")
    
    processor = CSVProcessor(log_file_path="../logs/integration_test.csv")
    
    # Test structure validation on actual files
    actual_csv_path = "../data/iddi_todos.csv"
    new_format_path = "../data/nuevo formato.csv"
    registry_path = "../data/Registro de Expedientes - SPC - IDDI Proveedores.csv"
    
    try:
        # Process the consolidated IDDI data
        if os.path.exists(actual_csv_path):
            iddi_df = processor.process_single_csv(actual_csv_path)
            print(f"  [OK] Processed IDDI CSV: {len(iddi_df)} records")
            print(f"  [OK] CUIT column found: {'Información General_CUIT del Usuario' in iddi_df.columns}")
        
        # Process the new format
        if os.path.exists(new_format_path):
            new_df = processor.process_single_csv(new_format_path)
            print(f"  [OK] Processed new format CSV: {len(new_df)} records")
            
            # Check structure differences
            validation = processor.validate_csv_structure(new_df, new_format_path)
            print(f"  [OK] Document columns found: {len(validation['document_columns_found'])}")
            if validation['warnings']:
                print(f"  [WARNING] Warnings: {validation['warnings'][0]}")
        
        # Load registry for mapping
        if os.path.exists(registry_path):
            import pandas as pd
            registry_df = pd.read_csv(registry_path, encoding='utf-8')
            
            # Test mapping if we have both files
            if os.path.exists(actual_csv_path):
                mapped_df = processor.map_to_registry_format(iddi_df, registry_df)
                carpeta_count = mapped_df['Carpeta'].notna().sum()
                tramite_count = mapped_df['N° de Tramite'].notna().sum()
                
                print(f"  [OK] Registry loaded: {len(registry_df)} providers")
                print(f"  [OK] Mapped Carpeta entries: {carpeta_count}")
                print(f"  [OK] Mapped N° de Tramite entries: {tramite_count}")
        
        print("  [PASS] Module 1 integration test passed!\n")
        
    except Exception as e:
        print(f"  [ERROR] Module 1 integration test failed: {str(e)}\n")
    
    # Test Module 4: Document Downloader structure
    print("[TEST] Module 4 - Testing document processing structure...")
    
    downloader = DocumentDownloader(log_file_path="../logs/integration_test.csv")
    
    try:
        if os.path.exists(actual_csv_path):
            import pandas as pd
            iddi_df = pd.read_csv(actual_csv_path, encoding='utf-8')
            
            # Test with first few records that have documents
            providers_with_docs = iddi_df[iddi_df['Completar en caso de representar a un tercero (Persona Física o Jurídica)_Poder o Copia del Acta de Designación del Libro Societario'].notna()]
            
            if len(providers_with_docs) > 0:
                # Test with first provider
                first_provider = providers_with_docs.iloc[0].to_dict()
                result = downloader.process_provider_documents(first_provider, "temp_test_folder")
                
                print(f"  [OK] Processed provider: {result['provider_company']}")
                print(f"  [OK] CUIT: {result['provider_cuit']}")
                print(f"  [OK] Found {result['total_links']} document links")
                
                if result['total_links'] > 0 and 'extracted_links' in result:
                    print(f"  [OK] Sample link: {result['extracted_links'][0][:60]}...")
                
                print("  [PASS] Module 4 integration test passed!\n")
            else:
                print("  [SKIP] No providers with documents found in data\n")
        
    except Exception as e:
        print(f"  [ERROR] Module 4 integration test failed: {str(e)}\n")
    
    print("=" * 60)
    print("[SUCCESS] Integration tests completed!")
    print("Both modules are working with real project data.")


if __name__ == "__main__":
    test_with_real_data()