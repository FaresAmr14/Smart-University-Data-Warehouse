from pathlib import Path

# ============================================================
# PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "data" / "sources"

# ============================================================
# SQL SERVER CONFIGURATION
# ============================================================

SERVER = "10.211.55.3,1433"
DATABASE = "SmartUniversityDW"
DRIVER = "ODBC Driver 18 for SQL Server"
USERNAME = "sa"

# ============================================================
# SOURCE ETL CONFIGURATION
# ============================================================

SOURCE_SYSTEM = "CSV_JSON_Files"
SOURCE_PIPELINE = "Smart University ETL Pipeline"
BATCH_SIZE = 5000

# ============================================================
# DATA WAREHOUSE CONFIGURATION
# ============================================================

DW_PIPELINE = "DW_Transformation_Load"
BASELINE_STAGING_BATCH_ID = 4

MAX_DATE = "9999-12-31 23:59:59.9999999"
