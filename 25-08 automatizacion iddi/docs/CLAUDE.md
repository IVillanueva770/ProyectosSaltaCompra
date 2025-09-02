# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

# IDDI Automation Project - Current Status & Plan

## 🎯 Project Objective
Automate the complete IDDI (government procurement verification) workflow:
1. **Scrape** updated data from https://iddi.salta.gob.ar/
2. **Process** CSV files with validation and mapping
3. **Download** documents from Firebase URLs  
4. **Organize** documents in Google Drive folders
5. **Update** Google Sheets with folder links
6. **Schedule** periodic execution (weekly)

## 📊 Current Status (August 2025)

### ✅ COMPLETED MODULES

#### **Module 1: CSV Processing & Validation** 
- **Status**: Production Ready ✓
- **Location**: `modules/csv_processor.py`
- **Test**: `tests/test_csv_processor.py`
- **Capabilities**:
  - Processes 348+ IDDI records successfully
  - Detects CSV structure changes (old format: 3 docs, new format: 2 docs)
  - CUIT normalization and matching
  - Maps 239 Carpeta entries + 266 Tramite numbers
  - Structured error logging to CSV

#### **Module 4: Document Download & Upload**
- **Status**: Core Logic Complete ✓
- **Location**: `modules/document_downloader.py` (full) + `document_downloader_minimal.py` (working)
- **Test**: `tests/test_document_downloader_working.py`
- **Capabilities**:
  - Firebase URL processing and filename extraction
  - Broken link handling (creates LINK_ROTO.txt files)
  - Batch document processing
  - Provider data structure analysis
  - **Note**: Full download requires `pip install requests` (SSL cert issue)

### 🔄 IN PROGRESS
- **Module 3**: Google Drive Management (folder creation, document upload)

### ⏳ PLANNED MODULES
- **Module 2**: Google Sheets Integration (update Carpeta column)
- **Module 5**: IDDI Web Scraping (login, navigate, download CSV)  
- **Module 6**: Orchestration & Logging (coordinate all modules)

## 🏗️ Technical Architecture

### **Modular Design**
```
modules/
├── csv_processor.py          # ✅ Data validation & mapping
├── document_downloader.py    # ✅ Firebase downloads & broken links
├── google_drive_manager.py   # 🔄 Folder creation & uploads  
├── google_sheets_api.py      # ⏳ Sheet updates & link insertion
├── iddi_scraper.py          # ⏳ Web automation
└── orchestrator.py          # ⏳ Workflow coordination
```

### **Data Flow**
```
IDDI Website → CSV Download → Structure Validation → 
Provider Matching → Document Download → Drive Upload → 
Folder Creation → Google Sheets Update → Logging
```

## 🔍 Real Data Performance (Validated)
- **IDDI Records**: 348 successfully processed
- **Provider Registry**: 1,091 providers loaded
- **Document Links**: Firebase URLs successfully extracted
- **Mapping Success**: 68% of providers have document links
- **Structure Detection**: Automatically detected format changes

## 💾 Key Data Sources & Outputs

### **Input Files**
- `tramitesContrataciones/Bandeja de entrada XX-YYYY.csv`: Historical monthly data (348 records)
- `data/Registro de Expedientes - SPC - IDDI Proveedores.csv`: Provider registry (1,091 providers)
- `data/nuevo formato.csv`: New IDDI format for structure validation

### **Output Files**  
- `data/iddi_todos.csv`: Consolidated IDDI data
- `data/registro_mapeado.csv`: Final mapped registry with process data
- `logs/`: Structured error logs in CSV format

### **Google Integration Targets**
- **Google Sheets**: Provider registry (source of truth)
- **Google Drive**: Parent folder `1W0-7baHWaHXXe_s3ZJxRZsvy5Qggvzum`
- **Folder Structure**: `RazonSocial/Apellido_Nombre/` with 3 documents each

## 🛠️ Development Commands

### **Testing Modules**
```bash
# Test completed modules
python tests/test_csv_processor.py
python tests/test_document_downloader_working.py

# Integration test with real data  
python scripts/integration_test.py
```

### **Dependencies**
```bash
pip install -r requirements.txt
# Core: pandas, requests, google-api-python-client, gspread
```

### **Historical Processing (Jupyter)**
```bash
jupyter notebook notebooks/proceso_resumido.ipynb
```

## 🔧 Technical Decisions Made

### **Data Processing**
- **Primary Key**: CUIT matching (`Información General_CUIT del Usuario` ↔ `NumeroCuit`)
- **Document Handling**: 3 Firebase links per provider (old format) vs 2 (new format)
- **Broken Links**: Create `LINK_ROTO.txt` files with original URL
- **Folder Naming**: `RazonSocial/Apellido_Nombre/` structure

### **Error Handling & Logging**
- **Format**: Structured CSV logs (Date, Time, Module, Error_Type, Details, Record_ID)
- **Strategy**: Cancel on critical failure, log everything, continue on minor errors
- **Validation**: Dynamic column detection for CSV format changes

### **Security & Credentials**
- **Storage**: `.env` file (gitignored) with IDDI login credentials
- **Google Auth**: Service account or personal account OAuth
- **Backup**: Google Sheets backup before major updates

## 🎯 Next Development Session Priorities

1. **Complete Module 3** (Google Drive): Folder creation, document upload
2. **Implement Module 2** (Google Sheets): API integration, Carpeta column updates
3. **Build Module 5** (IDDI Scraping): Web automation, CSV download
4. **Create Module 6** (Orchestration): Full workflow coordination
5. **Install Dependencies**: Resolve `requests` SSL certificate issue
6. **Deploy & Schedule**: Windows server deployment, weekly automation

## 🚀 Deployment Plan
- **Platform**: Windows server
- **Scheduling**: Weekly execution
- **Packaging**: Virtual environment + batch script (PyInstaller as backup)
- **Monitoring**: CSV logs + Google Sheets updates for status tracking

---
*Last Updated: August 6, 2025*  
*Modules 1 & 4 Complete | Integration Tested with Real Data*