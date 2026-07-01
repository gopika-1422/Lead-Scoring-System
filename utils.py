# =============================================================================
# utils.py - Utility Functions
# Adz4Needz Lead Scoring CRM Platform
# =============================================================================

import os
import re
import pandas as pd
import numpy as np
from datetime import datetime
from config import (
    HIGH_PRIORITY_THRESHOLD,
    MEDIUM_PRIORITY_THRESHOLD,
    REQUIRED_UPLOAD_COLUMNS,
    OPTIONAL_CRM_COLUMNS,
    TRAINING_FEATURES,
    ALLOWED_EXTENSIONS,
    WHATSAPP_MESSAGE,
)


# =============================================================================
# FILE VALIDATION
# =============================================================================

def allowed_file(filename: str) -> bool:
    """Check if the uploaded file has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def validate_upload_file(filepath: str) -> dict:
    """
    Validate uploaded CSV/XLSX file.
    Returns: {"valid": bool, "errors": list, "warnings": list, "df": DataFrame or None}
    """
    errors = []
    warnings = []
    df = None

    ext = filepath.rsplit(".", 1)[-1].lower()

    # --- Load file ---
    try:
        if ext == "csv":
            df = pd.read_csv(filepath)
        elif ext in ("xlsx", "xls"):
            df = pd.read_excel(filepath)
        else:
            return {"valid": False, "errors": ["Unsupported file type."], "warnings": [], "df": None}
    except Exception as e:
        return {"valid": False, "errors": [f"Could not read file: {str(e)}"], "warnings": [], "df": None}

    if df.empty:
        return {"valid": False, "errors": ["Uploaded file is empty."], "warnings": [], "df": None}

    # --- Normalize column names (strip spaces) ---
    df.columns = [str(c).strip() for c in df.columns]

    # --- Check required columns ---
    missing_cols = [c for c in REQUIRED_UPLOAD_COLUMNS if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing required columns: {', '.join(missing_cols)}")
        return {"valid": False, "errors": errors, "warnings": warnings, "df": None}

    # --- Check for blank Business_Name ---
    blank_names = df["Business_Name"].isna().sum() + (df["Business_Name"] == "").sum()
    if blank_names > 0:
        warnings.append(f"{blank_names} row(s) have blank Business_Name and will be skipped.")
        df = df[df["Business_Name"].notna() & (df["Business_Name"] != "")]

    # --- Check numeric columns ---
    numeric_cols = ["Google_Rating", "Google_Reviews", "Has_Website", "Has_Facebook",
                    "Has_Instagram", "Running_Ads", "Previous_Interaction", "Online_Engagement"]
    for col in numeric_cols:
        if col in df.columns:
            non_numeric = pd.to_numeric(df[col], errors="coerce").isna().sum()
            if non_numeric > 0:
                warnings.append(f"{non_numeric} row(s) in '{col}' have non-numeric values (will be set to 0).")
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # --- Add missing optional columns as empty ---
    for col in OPTIONAL_CRM_COLUMNS:
        if col not in df.columns:
            df[col] = ""

    # --- Check duplicates within the file ---
    dup_count = df.duplicated(subset=["Business_Name"], keep=False).sum()
    if dup_count > 0:
        warnings.append(f"{dup_count} duplicate Business_Name(s) found within the file.")

    return {"valid": True, "errors": errors, "warnings": warnings, "df": df}


# =============================================================================
# PRIORITY & RECOMMENDATION LOGIC
# =============================================================================

def get_priority(score: float) -> str:
    """Assign priority label based on conversion score."""
    if score >= HIGH_PRIORITY_THRESHOLD:
        return "High"
    elif score >= MEDIUM_PRIORITY_THRESHOLD:
        return "Medium"
    return "Low"


def get_recommendation(score: float) -> str:
    """Generate a recommendation string based on conversion score."""
    if score >= HIGH_PRIORITY_THRESHOLD:
        return "Call Immediately"
    elif score >= MEDIUM_PRIORITY_THRESHOLD:
        return "Schedule Sales Meeting"
    return "Add to Nurture Campaign"


def get_priority_badge_class(priority: str) -> str:
    """Return Bootstrap badge class for a priority level."""
    mapping = {
        "High": "badge-high",
        "Medium": "badge-medium",
        "Low": "badge-low",
    }
    return mapping.get(priority, "badge-secondary")


def get_score_color(score: float) -> str:
    """Return color string for score meter."""
    if score >= 71:
        return "#28a745"  # green
    elif score >= 41:
        return "#fd7e14"  # orange
    return "#dc3545"  # red


# =============================================================================
# DATA PREPROCESSING FOR ML
# =============================================================================

def preprocess_for_prediction(df: pd.DataFrame, model_columns: list) -> pd.DataFrame:
    """
    Encode and align a DataFrame to match the trained model's expected columns.
    Uses one-hot encoding consistent with training.
    """
    df = df.copy()

    # Keep only training feature columns
    feature_cols = [c for c in TRAINING_FEATURES if c in df.columns]
    df_features = df[feature_cols].copy()

    # One-hot encode categorical columns
    cat_cols = ["Business_Type", "Company_Size", "Location"]
    existing_cats = [c for c in cat_cols if c in df_features.columns]
    df_encoded = pd.get_dummies(df_features, columns=existing_cats, drop_first=False)

    # Numeric columns: ensure proper types
    numeric_cols = [
        "Has_Website", "Has_Facebook", "Has_Instagram",
        "Google_Rating", "Google_Reviews",
        "Running_Ads", "Previous_Interaction", "Online_Engagement",
    ]
    for col in numeric_cols:
        if col in df_encoded.columns:
            df_encoded[col] = pd.to_numeric(df_encoded[col], errors="coerce").fillna(0)

    # Align to model columns: add missing, drop extra
    for col in model_columns:
        if col not in df_encoded.columns:
            df_encoded[col] = 0
    df_encoded = df_encoded[model_columns]

    return df_encoded


# =============================================================================
# CONTACT LINK BUILDERS
# =============================================================================

def build_whatsapp_link(phone: str, message: str = None) -> str:
    """Build a WhatsApp Web link with prefilled message."""
    if not phone:
        return "#"
    # Clean phone number
    phone_clean = re.sub(r"[^\d+]", "", str(phone))
    if not phone_clean.startswith("+"):
        phone_clean = "+91" + phone_clean.lstrip("0")
    msg = message or WHATSAPP_MESSAGE
    from urllib.parse import quote
    return f"https://wa.me/{phone_clean}?text={quote(msg)}"


# =============================================================================
# SAMPLE FILE GENERATORS
# =============================================================================

def generate_sample_csv(filepath: str):
    """Generate a sample upload CSV for users to download."""
    data = [
        {
            "Business_Name": "Sunrise Bakery",
            "Business_Type": "Food & Beverage",
            "Company_Size": "Small",
            "Location": "Chennai",
            "Contact_Person": "Ravi Kumar",
            "Designation": "Owner",
            "Email": "ravi@sunrisebakery.com",
            "Phone_Number": "9876543210",
            "Alternate_Phone": "",
            "WhatsApp_Number": "9876543210",
            "Website_URL": "https://sunrisebakery.com",
            "Address": "12 Anna Salai",
            "City": "Chennai",
            "State": "Tamil Nadu",
            "Postal_Code": "600001",
            "Has_Website": 1,
            "Has_Facebook": 1,
            "Has_Instagram": 1,
            "Google_Rating": 4.5,
            "Google_Reviews": 120,
            "Running_Ads": 0,
            "Previous_Interaction": 1,
            "Online_Engagement": 3,
        },
        {
            "Business_Name": "Tech Solutions Ltd",
            "Business_Type": "IT Services",
            "Company_Size": "Medium",
            "Location": "Coimbatore",
            "Contact_Person": "Priya Sharma",
            "Designation": "CEO",
            "Email": "priya@techsolutions.in",
            "Phone_Number": "9123456789",
            "Alternate_Phone": "9111111111",
            "WhatsApp_Number": "9123456789",
            "Website_URL": "https://techsolutions.in",
            "Address": "45 Avinashi Road",
            "City": "Coimbatore",
            "State": "Tamil Nadu",
            "Postal_Code": "641001",
            "Has_Website": 1,
            "Has_Facebook": 1,
            "Has_Instagram": 0,
            "Google_Rating": 4.2,
            "Google_Reviews": 85,
            "Running_Ads": 1,
            "Previous_Interaction": 2,
            "Online_Engagement": 4,
        },
        {
            "Business_Name": "Green Pharma Store",
            "Business_Type": "Pharmacy",
            "Company_Size": "Small",
            "Location": "Madurai",
            "Contact_Person": "Anand Raj",
            "Designation": "Manager",
            "Email": "anand@greenpharma.com",
            "Phone_Number": "9988776655",
            "Alternate_Phone": "",
            "WhatsApp_Number": "9988776655",
            "Website_URL": "",
            "Address": "7 South Street",
            "City": "Madurai",
            "State": "Tamil Nadu",
            "Postal_Code": "625001",
            "Has_Website": 0,
            "Has_Facebook": 1,
            "Has_Instagram": 0,
            "Google_Rating": 3.8,
            "Google_Reviews": 30,
            "Running_Ads": 0,
            "Previous_Interaction": 0,
            "Online_Engagement": 1,
        },
    ]
    df = pd.DataFrame(data)
    df.to_csv(filepath, index=False)


def generate_sample_xlsx(filepath: str):
    """Generate a sample upload Excel file for users to download."""
    generate_sample_csv(filepath.replace(".xlsx", ".csv"))
    df = pd.read_csv(filepath.replace(".xlsx", ".csv"))
    df.to_excel(filepath, index=False)


# =============================================================================
# TRAINING DATA GENERATOR
# =============================================================================

def generate_training_data(filepath: str, n_samples: int = 500):
    """
    Generate realistic synthetic training data for model training.
    Only called if business_leads.csv does not exist.
    """
    np.random.seed(42)

    business_types = [
        "Restaurant", "Retail Store", "IT Services", "Healthcare",
        "Education", "Real Estate", "Hotel", "Salon", "Gym", "Pharmacy",
        "Automobile", "Food & Beverage", "Textile", "Jewelry",
    ]
    sizes = ["Small", "Medium", "Large"]
    locations = [
        "Chennai", "Coimbatore", "Madurai", "Tiruchirappalli",
        "Salem", "Vellore", "Tirunelveli", "Erode", "Dindigul",
    ]

    records = []
    for _ in range(n_samples):
        btype = np.random.choice(business_types)
        size = np.random.choice(sizes)
        loc = np.random.choice(locations)
        has_website = np.random.choice([0, 1], p=[0.4, 0.6])
        has_fb = np.random.choice([0, 1], p=[0.3, 0.7])
        has_ig = np.random.choice([0, 1], p=[0.5, 0.5])
        rating = round(np.random.uniform(2.5, 5.0), 1)
        reviews = int(np.random.exponential(50))
        running_ads = np.random.choice([0, 1], p=[0.7, 0.3])
        prev_int = np.random.choice([0, 1, 2, 3], p=[0.4, 0.3, 0.2, 0.1])
        engagement = np.random.choice([0, 1, 2, 3, 4, 5], p=[0.2, 0.2, 0.2, 0.2, 0.1, 0.1])

        # Conversion probability influenced by features
        score = (
            has_website * 15
            + has_fb * 10
            + has_ig * 8
            + (rating - 2.5) * 10
            + min(reviews / 10, 15)
            + running_ads * 20
            + prev_int * 10
            + engagement * 5
            + np.random.normal(0, 10)
        )
        converted = 1 if score > 50 else 0

        records.append({
            "Business_Name": f"Business_{_+1}",
            "Business_Type": btype,
            "Company_Size": size,
            "Location": loc,
            "Has_Website": has_website,
            "Has_Facebook": has_fb,
            "Has_Instagram": has_ig,
            "Google_Rating": rating,
            "Google_Reviews": reviews,
            "Running_Ads": running_ads,
            "Previous_Interaction": prev_int,
            "Online_Engagement": engagement,
            "Converted": converted,
        })

    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    df.to_csv(filepath, index=False)
    print(f"[Utils] Training data generated: {filepath} ({n_samples} rows)")
    return df


# =============================================================================
# FORMATTING HELPERS
# =============================================================================

def format_score(score: float) -> str:
    """Format score as percentage string."""
    return f"{round(score, 1)}%"


def format_datetime_display(dt_str: str) -> str:
    """Format a datetime string for display."""
    if not dt_str:
        return "N/A"
    try:
        dt = datetime.fromisoformat(str(dt_str))
        return dt.strftime("%d %b %Y, %I:%M %p")
    except Exception:
        return str(dt_str)


def sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from a filename."""
    return re.sub(r"[^\w\s.-]", "", filename).strip()


def get_score_badge(score: float) -> str:
    """Return colored score text for HTML display."""
    if score >= 80:
        return f'<span class="score-high">{score:.1f}%</span>'
    elif score >= 60:
        return f'<span class="score-medium">{score:.1f}%</span>'
    return f'<span class="score-low">{score:.1f}%</span>'
