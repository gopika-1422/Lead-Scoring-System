# =============================================================================
# database.py - SQLite Database Architecture
# Adz4Needz Lead Scoring CRM Platform
# =============================================================================

import sqlite3
from datetime import datetime
from config import DATABASE_PATH


# =============================================================================
# CONNECTION HELPER
# =============================================================================

def get_db_connection():
    """Create and return a SQLite database connection with row factory."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# =============================================================================
# SCHEMA INITIALIZATION
# =============================================================================

def init_db():
    """Initialize all database tables."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # ------------------------------------------------------------------
    # TABLE: predictions
    # Stores every lead prediction result
    # ------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            business_name     TEXT NOT NULL,
            business_type     TEXT,
            company_size      TEXT,
            location          TEXT,
            contact_person    TEXT,
            designation       TEXT,
            email             TEXT,
            phone_number      TEXT,
            alternate_phone   TEXT,
            whatsapp_number   TEXT,
            website_url       TEXT,
            address           TEXT,
            city              TEXT,
            state             TEXT,
            postal_code       TEXT,
            has_website       INTEGER,
            has_facebook      INTEGER,
            has_instagram     INTEGER,
            google_rating     REAL,
            google_reviews    INTEGER,
            running_ads       INTEGER,
            previous_interaction INTEGER,
            online_engagement INTEGER,
            score             REAL,
            priority          TEXT,
            recommendation    TEXT,
            status            TEXT DEFAULT 'New',
            owner             TEXT DEFAULT 'Unassigned',
            assigned_date     TEXT,
            next_followup     TEXT,
            last_contact      TEXT,
            reminder          TEXT,
            prediction_date   TEXT,
            prediction_time   TEXT,
            created_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at        DATETIME DEFAULT CURRENT_TIMESTAMP,
            upload_id         INTEGER,
            FOREIGN KEY (upload_id) REFERENCES upload_history(id)
        )
    """)

    # ------------------------------------------------------------------
    # TABLE: upload_history
    # Tracks every file upload session
    # ------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS upload_history (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            filename      TEXT NOT NULL,
            rows_uploaded INTEGER,
            upload_date   TEXT,
            upload_time   TEXT,
            status        TEXT DEFAULT 'Success',
            notes         TEXT,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ------------------------------------------------------------------
    # TABLE: lead_notes
    # Stores unlimited CRM notes per lead
    # ------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS lead_notes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id     INTEGER NOT NULL,
            note_date   TEXT,
            note_time   TEXT,
            author      TEXT DEFAULT 'Sales Team',
            note_text   TEXT NOT NULL,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id) REFERENCES predictions(id)
        )
    """)

    # ------------------------------------------------------------------
    # TABLE: activity_logs
    # Records every CRM action for the activity timeline
    # ------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id      INTEGER,
            action_type  TEXT NOT NULL,
            action_desc  TEXT,
            performed_by TEXT DEFAULT 'System',
            created_at   DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id) REFERENCES predictions(id)
        )
    """)

    # ------------------------------------------------------------------
    # TABLE: model_metrics
    # Stores training metrics after model training
    # ------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS model_metrics (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            accuracy        REAL,
            precision_score REAL,
            recall_score    REAL,
            f1_score        REAL,
            roc_auc         REAL,
            trained_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            notes           TEXT
        )
    """)

    # ------------------------------------------------------------------
    # TABLE: follow_ups
    # Stand-alone follow-up tasks (no email involved). Optionally linked
    # to a lead in the `predictions` table for quick context/navigation.
    # ------------------------------------------------------------------
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS follow_ups (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            lead_id         INTEGER,
            title           TEXT NOT NULL,
            business_name   TEXT,
            contact_person  TEXT,
            phone_number    TEXT,
            notes           TEXT,
            due_date        TEXT NOT NULL,
            owner           TEXT DEFAULT 'Unassigned',
            status          TEXT DEFAULT 'Pending',
            completed_at    DATETIME,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (lead_id) REFERENCES predictions(id)
        )
    """)

    conn.commit()
    conn.close()
    print("[DB] Database initialized successfully.")


# =============================================================================
# UPLOAD HISTORY HELPERS
# =============================================================================

def insert_upload_history(filename, rows_uploaded, status="Success", notes=""):
    """Insert a new upload history record. Returns the new row ID."""
    conn = get_db_connection()
    now = datetime.now()
    cursor = conn.execute(
        """INSERT INTO upload_history (filename, rows_uploaded, upload_date, upload_time, status, notes)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (filename, rows_uploaded, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), status, notes),
    )
    upload_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return upload_id


def get_all_upload_history():
    """Retrieve all upload history records ordered by newest first."""
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM upload_history ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_today_uploads():
    """Count uploads done today."""
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    count = conn.execute(
        "SELECT COUNT(*) FROM upload_history WHERE upload_date = ?", (today,)
    ).fetchone()[0]
    conn.close()
    return count


# =============================================================================
# PREDICTION HELPERS
# =============================================================================

def insert_prediction(data: dict, upload_id: int = None):
    """Insert a single prediction record. Returns the new row ID."""
    conn = get_db_connection()
    now = datetime.now()
    cursor = conn.execute(
        """INSERT INTO predictions (
            business_name, business_type, company_size, location,
            contact_person, designation, email, phone_number,
            alternate_phone, whatsapp_number, website_url, address,
            city, state, postal_code,
            has_website, has_facebook, has_instagram,
            google_rating, google_reviews, running_ads,
            previous_interaction, online_engagement,
            score, priority, recommendation, status, owner,
            prediction_date, prediction_time, upload_id
        ) VALUES (
            :business_name, :business_type, :company_size, :location,
            :contact_person, :designation, :email, :phone_number,
            :alternate_phone, :whatsapp_number, :website_url, :address,
            :city, :state, :postal_code,
            :has_website, :has_facebook, :has_instagram,
            :google_rating, :google_reviews, :running_ads,
            :previous_interaction, :online_engagement,
            :score, :priority, :recommendation, :status, :owner,
            :prediction_date, :prediction_time, :upload_id
        )""",
        {
            "business_name": data.get("Business_Name", ""),
            "business_type": data.get("Business_Type", ""),
            "company_size": data.get("Company_Size", ""),
            "location": data.get("Location", ""),
            "contact_person": data.get("Contact_Person", ""),
            "designation": data.get("Designation", ""),
            "email": data.get("Email", ""),
            "phone_number": data.get("Phone_Number", ""),
            "alternate_phone": data.get("Alternate_Phone", ""),
            "whatsapp_number": data.get("WhatsApp_Number", ""),
            "website_url": data.get("Website_URL", ""),
            "address": data.get("Address", ""),
            "city": data.get("City", ""),
            "state": data.get("State", ""),
            "postal_code": data.get("Postal_Code", ""),
            "has_website": data.get("Has_Website", 0),
            "has_facebook": data.get("Has_Facebook", 0),
            "has_instagram": data.get("Has_Instagram", 0),
            "google_rating": data.get("Google_Rating", 0.0),
            "google_reviews": data.get("Google_Reviews", 0),
            "running_ads": data.get("Running_Ads", 0),
            "previous_interaction": data.get("Previous_Interaction", 0),
            "online_engagement": data.get("Online_Engagement", 0),
            "score": data.get("score", 0.0),
            "priority": data.get("priority", "Low"),
            "recommendation": data.get("recommendation", ""),
            "status": data.get("status", "New"),
            "owner": data.get("owner", "Unassigned"),
            "prediction_date": now.strftime("%Y-%m-%d"),
            "prediction_time": now.strftime("%H:%M:%S"),
            "upload_id": upload_id,
        },
    )
    lead_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return lead_id


def get_all_predictions(filters: dict = None):
    """Retrieve all predictions with optional filters. Returns list of dicts."""
    conn = get_db_connection()

    query = "SELECT * FROM predictions WHERE 1=1"
    params = []

    if filters:
        if filters.get("priority"):
            query += " AND priority = ?"
            params.append(filters["priority"])
        if filters.get("status"):
            query += " AND status = ?"
            params.append(filters["status"])
        if filters.get("business_type"):
            query += " AND business_type = ?"
            params.append(filters["business_type"])
        if filters.get("owner"):
            query += " AND owner = ?"
            params.append(filters["owner"])
        if filters.get("location"):
            query += " AND location LIKE ?"
            params.append(f"%{filters['location']}%")
        if filters.get("score_min") is not None:
            query += " AND score >= ?"
            params.append(filters["score_min"])
        if filters.get("score_max") is not None:
            query += " AND score <= ?"
            params.append(filters["score_max"])
        if filters.get("search"):
            s = f"%{filters['search']}%"
            query += " AND (business_name LIKE ? OR contact_person LIKE ? OR email LIKE ? OR phone_number LIKE ? OR whatsapp_number LIKE ? OR business_type LIKE ? OR location LIKE ?)"
            params.extend([s, s, s, s, s, s, s])

    sort = filters.get("sort", "score_desc") if filters else "score_desc"
    sort_map = {
        "score_desc": "score DESC",
        "score_asc": "score ASC",
        "newest": "created_at DESC",
        "oldest": "created_at ASC",
        "name": "business_name ASC",
        "location": "location ASC",
    }
    query += f" ORDER BY {sort_map.get(sort, 'score DESC')}"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_prediction_by_id(lead_id: int):
    """Fetch a single prediction by ID."""
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM predictions WHERE id = ?", (lead_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_prediction_status(lead_id: int, status: str):
    """Update the status of a lead."""
    conn = get_db_connection()
    conn.execute(
        "UPDATE predictions SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (status, lead_id),
    )
    conn.commit()
    conn.close()


def update_prediction_owner(lead_id: int, owner: str):
    """Assign a lead to a sales executive."""
    conn = get_db_connection()
    now = datetime.now().strftime("%Y-%m-%d")
    conn.execute(
        "UPDATE predictions SET owner = ?, assigned_date = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (owner, now, lead_id),
    )
    conn.commit()
    conn.close()


def update_followup(lead_id: int, next_followup: str, reminder: str = ""):
    """Update follow-up date and reminder."""
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    conn.execute(
        """UPDATE predictions SET next_followup = ?, last_contact = ?, reminder = ?,
           updated_at = CURRENT_TIMESTAMP WHERE id = ?""",
        (next_followup, today, reminder, lead_id),
    )
    conn.commit()
    conn.close()


def get_today_predictions():
    """Count predictions created today."""
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")
    count = conn.execute(
        "SELECT COUNT(*) FROM predictions WHERE prediction_date = ?", (today,)
    ).fetchone()[0]
    conn.close()
    return count


def get_total_predictions():
    """Count total predictions in DB."""
    conn = get_db_connection()
    count = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    conn.close()
    return count


def check_duplicate(business_name: str, email: str = "", phone: str = ""):
    """Check if a lead already exists by name, email, or phone."""
    conn = get_db_connection()
    query = "SELECT id, business_name, email, phone_number FROM predictions WHERE business_name = ?"
    params = [business_name]
    if email:
        query += " OR email = ?"
        params.append(email)
    if phone:
        query += " OR phone_number = ?"
        params.append(phone)
    row = conn.execute(query, params).fetchone()
    conn.close()
    return dict(row) if row else None


def get_dashboard_stats():
    """Aggregate all KPIs needed for the dashboard."""
    conn = get_db_connection()
    today = datetime.now().strftime("%Y-%m-%d")

    stats = {}
    stats["total_leads"] = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
    stats["today_uploads"] = conn.execute(
        "SELECT COUNT(*) FROM upload_history WHERE upload_date = ?", (today,)
    ).fetchone()[0]
    stats["today_predictions"] = conn.execute(
        "SELECT COUNT(*) FROM predictions WHERE prediction_date = ?", (today,)
    ).fetchone()[0]
    stats["high_priority"] = conn.execute(
        "SELECT COUNT(*) FROM predictions WHERE priority = 'High'"
    ).fetchone()[0]
    stats["medium_priority"] = conn.execute(
        "SELECT COUNT(*) FROM predictions WHERE priority = 'Medium'"
    ).fetchone()[0]
    stats["low_priority"] = conn.execute(
        "SELECT COUNT(*) FROM predictions WHERE priority = 'Low'"
    ).fetchone()[0]

    for status in ["New", "Contacted", "Interested", "Proposal Sent", "Negotiation", "Converted", "Lost"]:
        key = status.lower().replace(" ", "_")
        stats[f"status_{key}"] = conn.execute(
            "SELECT COUNT(*) FROM predictions WHERE status = ?", (status,)
        ).fetchone()[0]

    avg_score = conn.execute("SELECT AVG(score) FROM predictions").fetchone()[0]
    max_score = conn.execute("SELECT MAX(score) FROM predictions").fetchone()[0]
    min_score = conn.execute("SELECT MIN(score) FROM predictions").fetchone()[0]
    stats["avg_score"] = round(avg_score, 1) if avg_score else 0
    stats["highest_score"] = round(max_score, 1) if max_score else 0
    stats["lowest_score"] = round(min_score, 1) if min_score else 0

    top_type = conn.execute(
        "SELECT business_type, COUNT(*) as cnt FROM predictions GROUP BY business_type ORDER BY cnt DESC LIMIT 1"
    ).fetchone()
    stats["top_business_type"] = top_type["business_type"] if top_type else "N/A"

    conn.close()
    return stats


def get_chart_data():
    """Retrieve aggregated data for all dashboard charts."""
    conn = get_db_connection()
    data = {}

    # Priority distribution
    rows = conn.execute(
        "SELECT priority, COUNT(*) as cnt FROM predictions GROUP BY priority"
    ).fetchall()
    data["priority_dist"] = {r["priority"]: r["cnt"] for r in rows}

    # Business type distribution
    rows = conn.execute(
        "SELECT business_type, COUNT(*) as cnt FROM predictions GROUP BY business_type ORDER BY cnt DESC LIMIT 10"
    ).fetchall()
    data["biz_type_dist"] = {"labels": [r["business_type"] for r in rows], "values": [r["cnt"] for r in rows]}

    # Location distribution
    rows = conn.execute(
        "SELECT location, COUNT(*) as cnt FROM predictions GROUP BY location ORDER BY cnt DESC LIMIT 10"
    ).fetchall()
    data["location_dist"] = {"labels": [r["location"] for r in rows], "values": [r["cnt"] for r in rows]}

    # Score distribution buckets
    buckets = [(0, 20), (21, 40), (41, 60), (61, 80), (81, 100)]
    score_labels, score_values = [], []
    for low, high in buckets:
        cnt = conn.execute(
            "SELECT COUNT(*) FROM predictions WHERE score >= ? AND score <= ?", (low, high)
        ).fetchone()[0]
        score_labels.append(f"{low}-{high}%")
        score_values.append(cnt)
    data["score_dist"] = {"labels": score_labels, "values": score_values}

    # Status distribution
    rows = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM predictions GROUP BY status"
    ).fetchall()
    data["status_dist"] = {"labels": [r["status"] for r in rows], "values": [r["cnt"] for r in rows]}

    # Daily prediction trend (last 14 days)
    rows = conn.execute(
        """SELECT prediction_date, COUNT(*) as cnt FROM predictions
           WHERE prediction_date >= date('now', '-14 days')
           GROUP BY prediction_date ORDER BY prediction_date ASC"""
    ).fetchall()
    data["daily_trend"] = {"labels": [r["prediction_date"] for r in rows], "values": [r["cnt"] for r in rows]}

    conn.close()
    return data


# =============================================================================
# NOTES HELPERS
# =============================================================================

def add_note(lead_id: int, note_text: str, author: str = "Sales Team"):
    """Add a CRM note to a lead."""
    conn = get_db_connection()
    now = datetime.now()
    conn.execute(
        """INSERT INTO lead_notes (lead_id, note_date, note_time, author, note_text)
           VALUES (?, ?, ?, ?, ?)""",
        (lead_id, now.strftime("%Y-%m-%d"), now.strftime("%H:%M:%S"), author, note_text),
    )
    conn.commit()
    conn.close()
    log_activity(lead_id, "Note Added", f"Note added by {author}", author)


def get_notes(lead_id: int):
    """Get all notes for a lead ordered by newest first."""
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM lead_notes WHERE lead_id = ? ORDER BY created_at DESC", (lead_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =============================================================================
# ACTIVITY LOG HELPERS
# =============================================================================

def log_activity(lead_id: int, action_type: str, action_desc: str, performed_by: str = "System"):
    """Log a CRM activity to the timeline."""
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO activity_logs (lead_id, action_type, action_desc, performed_by)
           VALUES (?, ?, ?, ?)""",
        (lead_id, action_type, action_desc, performed_by),
    )
    conn.commit()
    conn.close()


def get_activity_log(lead_id: int):
    """Get all activity logs for a lead."""
    conn = get_db_connection()
    rows = conn.execute(
        "SELECT * FROM activity_logs WHERE lead_id = ? ORDER BY created_at DESC", (lead_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_recent_activities(limit: int = 20):
    """Get the most recent system-wide activities."""
    conn = get_db_connection()
    rows = conn.execute(
        """SELECT al.*, p.business_name FROM activity_logs al
           LEFT JOIN predictions p ON al.lead_id = p.id
           ORDER BY al.created_at DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# =============================================================================
# MODEL METRICS HELPERS
# =============================================================================

def save_model_metrics(accuracy, precision, recall, f1, roc_auc):
    """Save ML model performance metrics."""
    conn = get_db_connection()
    conn.execute(
        """INSERT INTO model_metrics (accuracy, precision_score, recall_score, f1_score, roc_auc)
           VALUES (?, ?, ?, ?, ?)""",
        (accuracy, precision, recall, f1, roc_auc),
    )
    conn.commit()
    conn.close()


def get_latest_model_metrics():
    """Retrieve the most recent model metrics."""
    conn = get_db_connection()
    row = conn.execute(
        "SELECT * FROM model_metrics ORDER BY trained_at DESC LIMIT 1"
    ).fetchone()
    conn.close()
    return dict(row) if row else None


# =============================================================================
# DISTINCT VALUE HELPERS (for filter dropdowns)
# =============================================================================

def get_distinct_values(column: str):
    """Get distinct non-null values from a predictions column."""
    allowed = {
        "business_type", "location", "priority", "status",
        "owner", "city", "state",
    }
    if column not in allowed:
        return []
    conn = get_db_connection()
    rows = conn.execute(
        f"SELECT DISTINCT {column} FROM predictions WHERE {column} IS NOT NULL AND {column} != '' ORDER BY {column}"
    ).fetchall()
    conn.close()
    return [r[0] for r in rows]


# =============================================================================
# FOLLOW-UPS HELPERS (SQLite only — no email involved)
# =============================================================================

def insert_followup(data: dict):
    """Create a new follow-up task. Returns the new row ID."""
    conn = get_db_connection()
    cursor = conn.execute(
        """INSERT INTO follow_ups (
            lead_id, title, business_name, contact_person, phone_number,
            notes, due_date, owner, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            data.get("lead_id") or None,
            data.get("title", ""),
            data.get("business_name", ""),
            data.get("contact_person", ""),
            data.get("phone_number", ""),
            data.get("notes", ""),
            data.get("due_date", ""),
            data.get("owner", "Unassigned"),
            data.get("status", "Pending"),
        ),
    )
    followup_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return followup_id


def get_all_followups(filters: dict = None):
    """Retrieve follow-ups with optional filters. Returns list of dicts."""
    conn = get_db_connection()

    query = "SELECT * FROM follow_ups WHERE 1=1"
    params = []

    if filters:
        if filters.get("status"):
            query += " AND status = ?"
            params.append(filters["status"])
        if filters.get("owner"):
            query += " AND owner = ?"
            params.append(filters["owner"])
        if filters.get("search"):
            s = f"%{filters['search']}%"
            query += " AND (title LIKE ? OR business_name LIKE ? OR contact_person LIKE ? OR notes LIKE ?)"
            params.extend([s, s, s, s])

    query += " ORDER BY due_date ASC, created_at DESC"

    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_followup_by_id(followup_id: int):
    """Fetch a single follow-up by ID."""
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM follow_ups WHERE id = ?", (followup_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_followup_record(followup_id: int, data: dict):
    """Update an existing follow-up task."""
    conn = get_db_connection()
    conn.execute(
        """UPDATE follow_ups SET
            title=?, business_name=?, contact_person=?, phone_number=?,
            notes=?, due_date=?, owner=?, status=?, updated_at=CURRENT_TIMESTAMP
           WHERE id=?""",
        (
            data.get("title", ""),
            data.get("business_name", ""),
            data.get("contact_person", ""),
            data.get("phone_number", ""),
            data.get("notes", ""),
            data.get("due_date", ""),
            data.get("owner", "Unassigned"),
            data.get("status", "Pending"),
            followup_id,
        ),
    )
    conn.commit()
    conn.close()


def delete_followup(followup_id: int):
    """Delete a follow-up task."""
    conn = get_db_connection()
    conn.execute("DELETE FROM follow_ups WHERE id = ?", (followup_id,))
    conn.commit()
    conn.close()


def mark_followup_completed(followup_id: int, completed: bool = True):
    """Mark a follow-up as Completed or reopen it as Pending."""
    conn = get_db_connection()
    if completed:
        conn.execute(
            "UPDATE follow_ups SET status='Completed', completed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (followup_id,),
        )
    else:
        conn.execute(
            "UPDATE follow_ups SET status='Pending', completed_at=NULL, updated_at=CURRENT_TIMESTAMP WHERE id=?",
            (followup_id,),
        )
    conn.commit()
    conn.close()
