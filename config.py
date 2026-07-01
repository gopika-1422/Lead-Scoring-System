# =============================================================================
# config.py - Application Configuration
# Adz4Needz Lead Scoring CRM Platform
# =============================================================================

import os

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# --- Flask Settings ---
SECRET_KEY = "adz4needz-crm-secret-2024"
DEBUG = True
HOST = "0.0.0.0"
PORT = 5000

# --- Database ---
DATABASE_PATH = os.path.join(BASE_DIR, "lead_scoring.db")

# --- Model Paths ---
MODEL_DIR = os.path.join(BASE_DIR, "models")
MODEL_PATH = os.path.join(MODEL_DIR, "lead_scoring_model.pkl")
MODEL_COLUMNS_PATH = os.path.join(MODEL_DIR, "model_columns.pkl")

# --- Data Paths ---
DATA_DIR = os.path.join(BASE_DIR, "data")
TRAINING_DATA_PATH = os.path.join(DATA_DIR, "business_leads.csv")
DAILY_LEADS_PATH = os.path.join(DATA_DIR, "daily_leads.csv")
SAMPLE_CSV_PATH = os.path.join(DATA_DIR, "sample_upload.csv")
SAMPLE_XLSX_PATH = os.path.join(DATA_DIR, "sample_upload.xlsx")

# --- Output Paths ---
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
RANKED_CSV_PATH = os.path.join(OUTPUT_DIR, "ranked_prospects.csv")
RANKED_XLSX_PATH = os.path.join(OUTPUT_DIR, "ranked_prospects.xlsx")
REPORT_PDF_PATH = os.path.join(OUTPUT_DIR, "lead_report.pdf")

# --- Upload Settings ---
UPLOAD_FOLDER = os.path.join(BASE_DIR, "data")
ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

# --- Company Info ---
COMPANY_NAME = "Adz4Needz"
COMPANY_TAGLINE = "Digital Marketing Solutions"
COMPANY_EMAIL = "sales@adz4needz.com"
COMPANY_PHONE = "+91-9999999999"
COMPANY_WEBSITE = "https://www.adz4needz.com"

# --- Priority Thresholds ---
HIGH_PRIORITY_THRESHOLD = 80
MEDIUM_PRIORITY_THRESHOLD = 60

# --- Training Dataset Columns (features used for ML) ---
TRAINING_FEATURES = [
    "Business_Type",
    "Company_Size",
    "Location",
    "Has_Website",
    "Has_Facebook",
    "Has_Instagram",
    "Google_Rating",
    "Google_Reviews",
    "Running_Ads",
    "Previous_Interaction",
    "Online_Engagement",
]

TARGET_COLUMN = "Converted"

# --- Required columns in uploaded prediction file ---
REQUIRED_UPLOAD_COLUMNS = [
    "Business_Name",
    "Business_Type",
    "Company_Size",
    "Location",
    "Has_Website",
    "Has_Facebook",
    "Has_Instagram",
    "Google_Rating",
    "Google_Reviews",
    "Running_Ads",
    "Previous_Interaction",
    "Online_Engagement",
]

# --- Optional CRM columns in uploaded file ---
OPTIONAL_CRM_COLUMNS = [
    "Contact_Person",
    "Designation",
    "Email",
    "Phone_Number",
    "Alternate_Phone",
    "WhatsApp_Number",
    "Website_URL",
    "Address",
    "City",
    "State",
    "Postal_Code",
]

# --- All upload columns ---
ALL_UPLOAD_COLUMNS = REQUIRED_UPLOAD_COLUMNS + OPTIONAL_CRM_COLUMNS

# --- WhatsApp Prefilled Message ---
WHATSAPP_MESSAGE = (
    "Hello,\n\nWe noticed your business and believe our digital marketing solutions "
    "can help increase your online presence.\n\nWould you be available for a quick discussion?\n\n"
    "Regards,\nAdz4Needz Sales Team"
)

# --- Lead Statuses ---
LEAD_STATUSES = [
    "New",
    "Contacted",
    "Interested",
    "Proposal Sent",
    "Negotiation",
    "Converted",
    "Lost",
]

# --- Random Forest Parameters ---
RF_N_ESTIMATORS = 200
RF_MAX_DEPTH = 10
RF_RANDOM_STATE = 42
RF_TEST_SIZE = 0.2


