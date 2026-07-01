# =============================================================================
# app.py - Main Flask Application
# Adz4Needz Lead Scoring CRM Platform
# =============================================================================

import os
import json
from datetime import datetime

import joblib
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
    send_file,
    session,
)
from werkzeug.utils import secure_filename

# --- Local imports ---
from config import (
    SECRET_KEY, DEBUG, HOST, PORT,
    MODEL_PATH, MODEL_COLUMNS_PATH, MODEL_DIR,
    UPLOAD_FOLDER,
    SAMPLE_CSV_PATH, SAMPLE_XLSX_PATH,
    OUTPUT_DIR,
    LEAD_STATUSES, COMPANY_NAME, COMPANY_TAGLINE,
)
from database import (
    init_db,
    insert_upload_history,
    get_all_upload_history,
    insert_prediction,
    get_all_predictions,
    get_prediction_by_id,
    update_prediction_status,
    update_prediction_owner,
    update_followup,
    get_dashboard_stats,
    get_chart_data,
    add_note,
    get_notes,
    log_activity,
    get_activity_log,
    get_recent_activities,
    get_latest_model_metrics,
    check_duplicate,
    get_distinct_values,
    insert_followup,
    get_all_followups,
    get_followup_by_id,
    update_followup_record,
    delete_followup,
    mark_followup_completed,
)
from utils import (
    allowed_file,
    validate_upload_file,
    get_priority,
    get_recommendation,
    preprocess_for_prediction,
    build_whatsapp_link,
    generate_sample_csv,
    generate_sample_xlsx,
    format_datetime_display,
)
from generate_ranked_list import generate_csv, generate_excel, generate_pdf


# =============================================================================
# APP INITIALIZATION
# =============================================================================

app = Flask(__name__)
app.secret_key = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

# Ensure required directories exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(MODEL_DIR, exist_ok=True)

# Initialize database
init_db()

# Generate sample files if not present
if not os.path.exists(SAMPLE_CSV_PATH):
    generate_sample_csv(SAMPLE_CSV_PATH)
if not os.path.exists(SAMPLE_XLSX_PATH):
    try:
        generate_sample_xlsx(SAMPLE_XLSX_PATH)
    except Exception:
        pass


# =============================================================================
# MODEL LOADER
# =============================================================================

def load_model():
    """Load trained Random Forest model and columns from disk."""
    if not os.path.exists(MODEL_PATH) or not os.path.exists(MODEL_COLUMNS_PATH):
        return None, None
    try:
        model = joblib.load(MODEL_PATH)
        model_columns = joblib.load(MODEL_COLUMNS_PATH)
        return model, model_columns
    except Exception as e:
        print(f"[App] Model load error: {e}")
        return None, None


model, model_columns = load_model()


# =============================================================================
# TEMPLATE CONTEXT PROCESSOR
# =============================================================================

@app.context_processor
def inject_globals():
    """Inject global variables into all templates."""
    return {
        "company_name": COMPANY_NAME,
        "company_tagline": COMPANY_TAGLINE,
        "now": datetime.now(),
        "model_ready": model is not None,
    }


# =============================================================================
# JINJA FILTERS
# =============================================================================

@app.template_filter("format_dt")
def format_dt_filter(value):
    return format_datetime_display(value)


@app.template_filter("score_class")
def score_class_filter(score):
    if score >= 80:
        return "text-success fw-bold"
    elif score >= 60:
        return "text-warning fw-bold"
    return "text-danger"


@app.template_filter("priority_badge")
def priority_badge_filter(priority):
    mapping = {"High": "danger", "Medium": "warning", "Low": "info"}
    cls = mapping.get(priority, "secondary")
    return f'<span class="badge bg-{cls}">{priority}</span>'


@app.template_filter("status_badge")
def status_badge_filter(status):
    mapping = {
        "New": "primary", "Contacted": "info", "Interested": "success",
        "Proposal Sent": "warning", "Negotiation": "orange",
        "Converted": "success", "Lost": "danger",
    }
    cls = mapping.get(status, "secondary")
    return f'<span class="badge bg-{cls}">{status}</span>'


# =============================================================================
# ROUTE: HOME / INDEX
# =============================================================================

@app.route("/")
def index():
    stats = get_dashboard_stats()
    return render_template("index.html", stats=stats)


# =============================================================================
# ROUTE: DASHBOARD
# =============================================================================

@app.route("/dashboard")
def dashboard():
    stats = get_dashboard_stats()
    chart_data = get_chart_data()
    recent_activities = get_recent_activities(10)
    top_leads = get_all_predictions()[:5]  # Top 5 by score

    return render_template(
        "dashboard.html",
        stats=stats,
        chart_data=json.dumps(chart_data),
        recent_activities=recent_activities,
        top_leads=top_leads,
    )


# =============================================================================
# ROUTE: UPLOAD & PREDICT
# =============================================================================

@app.route("/upload", methods=["GET", "POST"])
def upload():
    """
    GET  - Show upload form
    POST - Validate file, run predictions, save to DB, redirect to results
    """
    global model, model_columns

    if request.method == "GET":
        return render_template("upload.html", statuses=LEAD_STATUSES)

    # --- MODEL CHECK ---
    if model is None or model_columns is None:
        model, model_columns = load_model()
        if model is None:
            flash(
                "⚠️ Machine Learning model not found. Please run `python train_model.py` first.",
                "danger",
            )
            return render_template("upload.html", statuses=LEAD_STATUSES)

    # --- FILE CHECK ---
    if "file" not in request.files or request.files["file"].filename == "":
        flash("Please upload a valid CSV or Excel file before prediction.", "warning")
        return render_template("upload.html", statuses=LEAD_STATUSES)

    file = request.files["file"]

    if not allowed_file(file.filename):
        flash("Invalid file type. Only CSV and XLSX files are accepted.", "danger")
        return render_template("upload.html", statuses=LEAD_STATUSES)

    # --- SAVE FILE ---
    filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_name = f"{timestamp}_{filename}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], saved_name)
    file.save(filepath)

    # --- VALIDATE FILE ---
    validation = validate_upload_file(filepath)
    if not validation["valid"]:
        os.remove(filepath)
        upload_id = insert_upload_history(filename, 0, "Failed", "; ".join(validation["errors"]))
        flash("❌ File validation failed: " + " | ".join(validation["errors"]), "danger")
        return render_template("upload.html", statuses=LEAD_STATUSES)

    df = validation["df"]
    warnings = validation["warnings"]
    row_count = len(df)

    # --- LOG UPLOAD ---
    upload_id = insert_upload_history(filename, row_count, "Processing", "; ".join(warnings))

    # --- STAGE: DUPLICATE DETECTION ---
    duplicate_info = []
    valid_rows = []
    for _, row in df.iterrows():
        dup = check_duplicate(
            str(row.get("Business_Name", "")),
            str(row.get("Email", "")),
            str(row.get("Phone_Number", "")),
        )
        if dup:
            duplicate_info.append({
                "business_name": row.get("Business_Name", ""),
                "existing_id": dup["id"],
            })
        valid_rows.append(row)  # Insert all (handle as new)

    # --- STAGE: PREPROCESSING ---
    X_pred = preprocess_for_prediction(df, model_columns)

    # --- STAGE: PREDICTION ---
    probabilities = model.predict_proba(X_pred)[:, 1] * 100  # 0–100%
    predictions_made = 0
    results = []

    for i, (_, row) in enumerate(df.iterrows()):
        score = round(float(probabilities[i]), 2)
        priority = get_priority(score)
        recommendation = get_recommendation(score)

        record = {
            **row.to_dict(),
            "score": score,
            "priority": priority,
            "recommendation": recommendation,
            "status": "New",
            "owner": "Unassigned",
        }

        lead_id = insert_prediction(record, upload_id)
        log_activity(lead_id, "Prediction Created",
                     f"Score: {score:.1f}%, Priority: {priority}", "System")
        predictions_made += 1
        results.append({**record, "id": lead_id})

    # --- UPDATE UPLOAD RECORD STATUS ---
    from database import get_db_connection
    conn = get_db_connection()
    conn.execute(
        "UPDATE upload_history SET status = 'Success', notes = ? WHERE id = ?",
        (f"Processed {predictions_made} leads. {'; '.join(warnings)}", upload_id),
    )
    conn.commit()
    conn.close()

    # --- GENERATE EXPORTS ---
    all_predictions = get_all_predictions()
    generate_csv(all_predictions)
    generate_excel(all_predictions)
    generate_pdf(all_predictions)
    log_activity(None, "Export Generated",
                 f"CSV, Excel, PDF exports updated after upload {filename}", "System")

    # --- FLASH MESSAGES ---
    flash(f"✅ {predictions_made} leads predicted successfully from '{filename}'!", "success")
    for w in warnings:
        flash(f"⚠️ {w}", "warning")
    if duplicate_info:
        flash(f"ℹ️ {len(duplicate_info)} duplicate lead(s) detected (inserted as new).", "info")

    session["last_upload_id"] = upload_id
    return redirect(url_for("history"))


# =============================================================================
# ROUTE: PREDICTION HISTORY
# =============================================================================

@app.route("/history")
def history():
    """Show prediction history with filters, search, and sorting."""
    filters = {
        "search": request.args.get("search", ""),
        "priority": request.args.get("priority", ""),
        "status": request.args.get("status", ""),
        "business_type": request.args.get("business_type", ""),
        "location": request.args.get("location", ""),
        "owner": request.args.get("owner", ""),
        "score_min": request.args.get("score_min", type=float),
        "score_max": request.args.get("score_max", type=float),
        "sort": request.args.get("sort", "score_desc"),
    }

    predictions = get_all_predictions(filters)
    business_types = get_distinct_values("business_type")
    locations = get_distinct_values("location")
    owners = get_distinct_values("owner")

    return render_template(
        "history.html",
        predictions=predictions,
        filters=filters,
        statuses=LEAD_STATUSES,
        business_types=business_types,
        locations=locations,
        owners=owners,
        total_count=len(predictions),
        build_whatsapp_link=build_whatsapp_link,
    )


# =============================================================================
# ROUTE: LEAD DETAIL (CRM View)
# =============================================================================

@app.route("/lead/<int:lead_id>")
def lead_detail(lead_id):
    """Full CRM view for a single lead."""
    lead = get_prediction_by_id(lead_id)
    if not lead:
        flash("Lead not found.", "warning")
        return redirect(url_for("history"))

    notes = get_notes(lead_id)
    activities = get_activity_log(lead_id)
    wa_link = build_whatsapp_link(lead.get("whatsapp_number") or lead.get("phone_number"))

    return render_template(
        "lead_detail.html",
        lead=lead,
        notes=notes,
        activities=activities,
        wa_link=wa_link,
        statuses=LEAD_STATUSES,
    )


# =============================================================================
# ROUTE: UPDATE STATUS
# =============================================================================

@app.route("/lead/<int:lead_id>/status", methods=["POST"])
def update_status(lead_id):
    """Update lead status via POST."""
    status = request.form.get("status")
    if status and status in LEAD_STATUSES:
        update_prediction_status(lead_id, status)
        log_activity(lead_id, "Status Updated", f"Status changed to: {status}", "Sales Team")
        flash(f"Status updated to '{status}'.", "success")
    else:
        flash("Invalid status.", "danger")
    return redirect(request.referrer or url_for("history"))


# =============================================================================
# ROUTE: UPDATE OWNER
# =============================================================================

@app.route("/lead/<int:lead_id>/owner", methods=["POST"])
def update_owner(lead_id):
    """Assign a lead to a sales executive."""
    owner = request.form.get("owner", "").strip()
    if owner:
        update_prediction_owner(lead_id, owner)
        log_activity(lead_id, "Owner Assigned", f"Lead assigned to: {owner}", "Manager")
        flash(f"Lead assigned to '{owner}'.", "success")
    return redirect(request.referrer or url_for("history"))


# =============================================================================
# ROUTE: UPDATE FOLLOW-UP
# =============================================================================

@app.route("/lead/<int:lead_id>/followup", methods=["POST"])
def update_followup_route(lead_id):
    """Update follow-up date and reminder."""
    next_followup = request.form.get("next_followup", "")
    reminder = request.form.get("reminder", "")
    update_followup(lead_id, next_followup, reminder)
    log_activity(lead_id, "Follow-up Set", f"Next follow-up: {next_followup}", "Sales Team")
    flash("Follow-up date updated.", "success")
    return redirect(request.referrer or url_for("history"))


# =============================================================================
# ROUTE: ADD NOTE
# =============================================================================

@app.route("/lead/<int:lead_id>/note", methods=["POST"])
def add_lead_note(lead_id):
    """Add a CRM note to a lead."""
    note_text = request.form.get("note_text", "").strip()
    author = request.form.get("author", "Sales Team").strip() or "Sales Team"
    if note_text:
        add_note(lead_id, note_text, author)
        flash("Note added successfully.", "success")
    else:
        flash("Note cannot be empty.", "warning")
    return redirect(request.referrer or url_for("lead_detail", lead_id=lead_id))


# =============================================================================
# ROUTE: LEADERBOARD
# =============================================================================

@app.route("/leaderboard")
def leaderboard():
    """Show ranked leaderboard of all leads."""
    search = request.args.get("search", "")
    priority_filter = request.args.get("priority", "")
    status_filter = request.args.get("status", "")

    filters = {
        "sort": "score_desc",
        "search": search,
        "priority": priority_filter,
        "status": status_filter,
    }
    predictions = get_all_predictions(filters)

    return render_template(
        "leaderboard.html",
        predictions=predictions,
        statuses=LEAD_STATUSES,
        search=search,
        priority_filter=priority_filter,
        status_filter=status_filter,
        build_whatsapp_link=build_whatsapp_link,
        total=len(predictions),
    )


# =============================================================================
# ROUTE: UPLOAD HISTORY
# =============================================================================

@app.route("/upload-history")
def upload_history():
    """Show all file upload sessions."""
    uploads = get_all_upload_history()
    return render_template("upload_history.html", uploads=uploads)


# =============================================================================
# ROUTE: MODEL PERFORMANCE
# =============================================================================

@app.route("/performance")
def performance():
    """Display model evaluation metrics."""
    metrics_path = os.path.join(MODEL_DIR, "model_metrics.json")
    metrics = None
    fi_data = []

    if os.path.exists(metrics_path):
        with open(metrics_path) as f:
            metrics = json.load(f)

    fi_path = os.path.join(MODEL_DIR, "feature_importance.json")
    if os.path.exists(fi_path):
        with open(fi_path) as f:
            fi_data = json.load(f)

    db_metrics = get_latest_model_metrics()

    return render_template(
        "performance.html",
        metrics=metrics,
        fi_data=fi_data,
        db_metrics=db_metrics,
    )


# =============================================================================
# ROUTE: FEATURE IMPORTANCE
# =============================================================================

@app.route("/feature-importance")
def feature_importance():
    """Display feature importance chart and table."""
    fi_path = os.path.join(MODEL_DIR, "feature_importance.json")
    fi_data = []
    if os.path.exists(fi_path):
        with open(fi_path) as f:
            fi_data = json.load(f)
    return render_template("feature_importance.html", fi_data=fi_data)


# =============================================================================
# ROUTE: REPORT PAGE
# =============================================================================

@app.route("/report")
def report():
    """Display report generation page with stats."""
    stats = get_dashboard_stats()
    predictions = get_all_predictions()[:10]
    return render_template("report.html", stats=stats, top_leads=predictions)


# =============================================================================
# EXPORT ROUTES
# =============================================================================

@app.route("/export/csv")
def export_csv():
    """Generate and download CSV export."""
    predictions = get_all_predictions()
    path = generate_csv(predictions)
    log_activity(None, "Export Generated", "CSV export downloaded", "User")
    return send_file(path, as_attachment=True, download_name="ranked_prospects.csv")


@app.route("/export/excel")
def export_excel():
    """Generate and download Excel export."""
    predictions = get_all_predictions()
    path = generate_excel(predictions)
    log_activity(None, "Export Generated", "Excel export downloaded", "User")
    return send_file(path, as_attachment=True, download_name="ranked_prospects.xlsx")


@app.route("/export/pdf")
def export_pdf():
    """Generate and download PDF report."""
    predictions = get_all_predictions()
    path = generate_pdf(predictions)
    if path and os.path.exists(path):
        log_activity(None, "Export Generated", "PDF report downloaded", "User")
        return send_file(path, as_attachment=True, download_name="lead_report.pdf")
    flash("PDF generation failed. Please ensure ReportLab is installed.", "danger")
    return redirect(url_for("report"))


# =============================================================================
# SAMPLE FILE DOWNLOADS
# =============================================================================

@app.route("/sample/csv")
def download_sample_csv():
    """Download sample CSV upload template."""
    if not os.path.exists(SAMPLE_CSV_PATH):
        generate_sample_csv(SAMPLE_CSV_PATH)
    return send_file(SAMPLE_CSV_PATH, as_attachment=True, download_name="sample_upload.csv")


@app.route("/sample/xlsx")
def download_sample_xlsx():
    """Download sample Excel upload template."""
    if not os.path.exists(SAMPLE_XLSX_PATH):
        generate_sample_xlsx(SAMPLE_XLSX_PATH)
    return send_file(SAMPLE_XLSX_PATH, as_attachment=True, download_name="sample_upload.xlsx")


# =============================================================================
# API ENDPOINTS (JSON)
# =============================================================================

@app.route("/api/stats")
def api_stats():
    """Return dashboard stats as JSON."""
    return jsonify(get_dashboard_stats())


@app.route("/api/chart-data")
def api_chart_data():
    """Return chart data as JSON."""
    return jsonify(get_chart_data())


@app.route("/api/lead/<int:lead_id>")
def api_lead(lead_id):
    """Return lead data as JSON."""
    lead = get_prediction_by_id(lead_id)
    if lead:
        return jsonify(lead)
    return jsonify({"error": "Not found"}), 404


@app.route("/api/lead/<int:lead_id>/status", methods=["POST"])
def api_update_status(lead_id):
    """AJAX endpoint to update lead status."""
    data = request.get_json()
    status = data.get("status")
    if status and status in LEAD_STATUSES:
        update_prediction_status(lead_id, status)
        log_activity(lead_id, "Status Updated", f"Status changed to: {status}", "AJAX")
        return jsonify({"success": True, "status": status})
    return jsonify({"success": False, "error": "Invalid status"}), 400


@app.route("/api/whatsapp-link")
def api_whatsapp_link():
    """Build WhatsApp link dynamically."""
    phone = request.args.get("phone", "")
    link = build_whatsapp_link(phone)
    return jsonify({"link": link})


@app.route("/api/activities")
def api_activities():
    """Return recent activities as JSON."""
    limit = request.args.get("limit", 20, type=int)
    activities = get_recent_activities(limit)
    return jsonify(activities)


# =============================================================================
# CONTACT ACTION LOG ROUTES
# =============================================================================

@app.route("/lead/<int:lead_id>/log-whatsapp")
def log_whatsapp_open(lead_id):
    """Log when user opens WhatsApp."""
    log_activity(lead_id, "WhatsApp Opened", "WhatsApp chat opened", "User")
    lead = get_prediction_by_id(lead_id)
    phone = lead.get("whatsapp_number") or lead.get("phone_number", "") if lead else ""
    link = build_whatsapp_link(phone)
    return redirect(link)


# =============================================================================
# ROUTE: DELETE LEAD (AJAX)
# =============================================================================

@app.route("/api/lead/<int:lead_id>/delete", methods=["DELETE", "POST"])
def delete_lead(lead_id):
    """Delete a lead from the database."""
    try:
        from database import get_db_connection
        conn = get_db_connection()
        # Delete related records first
        conn.execute("DELETE FROM lead_notes WHERE lead_id = ?", (lead_id,))
        conn.execute("DELETE FROM activity_logs WHERE lead_id = ?", (lead_id,))
        conn.execute("DELETE FROM predictions WHERE id = ?", (lead_id,))
        conn.commit()
        conn.close()
        # Regenerate exports
        all_predictions = get_all_predictions()
        generate_csv(all_predictions)
        generate_excel(all_predictions)
        return jsonify({"success": True, "message": "Lead deleted successfully"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# =============================================================================
# ROUTE: EDIT LEAD (AJAX GET + POST)
# =============================================================================

@app.route("/api/lead/<int:lead_id>/edit", methods=["GET", "POST"])
def edit_lead(lead_id):
    """Edit an existing lead and re-score it."""
    global model, model_columns

    if request.method == "GET":
        lead = get_prediction_by_id(lead_id)
        if not lead:
            return jsonify({"error": "Not found"}), 404
        return jsonify(lead)

    # POST: update the lead
    try:
        data = request.get_json()
        from database import get_db_connection
        conn = get_db_connection()

        # Re-score if ML features changed
        new_score = data.get("score")
        new_priority = data.get("priority")
        new_recommendation = data.get("recommendation")

        if model is not None and model_columns is not None:
            import pandas as pd
            row_data = {
                "Business_Type": data.get("business_type", ""),
                "Company_Size": data.get("company_size", ""),
                "Location": data.get("location", ""),
                "Has_Website": int(data.get("has_website", 0)),
                "Has_Facebook": int(data.get("has_facebook", 0)),
                "Has_Instagram": int(data.get("has_instagram", 0)),
                "Google_Rating": float(data.get("google_rating", 0)),
                "Google_Reviews": int(data.get("google_reviews", 0)),
                "Running_Ads": int(data.get("running_ads", 0)),
                "Previous_Interaction": int(data.get("previous_interaction", 0)),
                "Online_Engagement": int(data.get("online_engagement", 0)),
            }
            df_row = pd.DataFrame([row_data])
            X = preprocess_for_prediction(df_row, model_columns)
            prob = model.predict_proba(X)[0][1] * 100
            new_score = round(float(prob), 2)
            new_priority = get_priority(new_score)
            new_recommendation = get_recommendation(new_score)

        conn.execute("""
            UPDATE predictions SET
                business_name=?, business_type=?, company_size=?, location=?,
                contact_person=?, designation=?, email=?, phone_number=?,
                alternate_phone=?, whatsapp_number=?, website_url=?,
                address=?, city=?, state=?, postal_code=?,
                has_website=?, has_facebook=?, has_instagram=?,
                google_rating=?, google_reviews=?, running_ads=?,
                previous_interaction=?, online_engagement=?,
                score=?, priority=?, recommendation=?,
                status=?, owner=?, next_followup=?, reminder=?,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=?
        """, (
            data.get("business_name"), data.get("business_type"), data.get("company_size"),
            data.get("location"), data.get("contact_person"), data.get("designation"),
            data.get("email"), data.get("phone_number"), data.get("alternate_phone"),
            data.get("whatsapp_number"), data.get("website_url"), data.get("address"),
            data.get("city"), data.get("state"), data.get("postal_code"),
            int(data.get("has_website", 0)), int(data.get("has_facebook", 0)),
            int(data.get("has_instagram", 0)), float(data.get("google_rating", 0)),
            int(data.get("google_reviews", 0)), int(data.get("running_ads", 0)),
            int(data.get("previous_interaction", 0)), int(data.get("online_engagement", 0)),
            new_score, new_priority, new_recommendation,
            data.get("status", "New"), data.get("owner", "Unassigned"),
            data.get("next_followup", ""), data.get("reminder", ""),
            lead_id,
        ))
        conn.commit()
        conn.close()

        log_activity(lead_id, "Lead Updated", f"Lead details edited. New score: {new_score:.1f}%", "User")

        # Regenerate exports
        all_predictions = get_all_predictions()
        generate_csv(all_predictions)
        generate_excel(all_predictions)

        return jsonify({
            "success": True,
            "score": new_score,
            "priority": new_priority,
            "recommendation": new_recommendation,
        })
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500




# =============================================================================
# FOLLOW-UPS (SQLite only — no email involved)
# =============================================================================

@app.route("/followups")
def followups_page():
    """Follow-ups management page — Due Today, Due Tomorrow, Upcoming, Completed."""
    from datetime import date, timedelta

    search = request.args.get("search", "")
    owner_filter = request.args.get("owner", "")

    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()

    base_filters = {"search": search, "owner": owner_filter}

    pending_filters = dict(base_filters, status="Pending")
    all_pending = get_all_followups(pending_filters)

    todays = [f for f in all_pending if f["due_date"] == today]
    tomorrows = [f for f in all_pending if f["due_date"] == tomorrow]
    overdue = [f for f in all_pending if f["due_date"] and f["due_date"] < today]
    upcoming = [f for f in all_pending if f["due_date"] and f["due_date"] > tomorrow]

    completed_filters = dict(base_filters, status="Completed")
    completed = get_all_followups(completed_filters)

    owners = get_distinct_values("owner")
    leads = get_all_predictions()

    return render_template(
        "followups.html",
        todays=todays,
        tomorrows=tomorrows,
        overdue=overdue,
        upcoming=upcoming,
        completed=completed,
        owners=owners,
        leads=leads,
        search=search,
        owner_filter=owner_filter,
    )


@app.route("/api/followups/add", methods=["POST"])
def api_add_followup():
    """Create a new follow-up task."""
    data = request.get_json(silent=True) or request.form
    title = (data.get("title") or "").strip()
    due_date = (data.get("due_date") or "").strip()

    if not title or not due_date:
        return jsonify({"success": False, "error": "Title and due date are required."}), 400

    lead_id = data.get("lead_id") or None
    business_name = data.get("business_name", "")
    contact_person = data.get("contact_person", "")
    phone_number = data.get("phone_number", "")

    # If linked to an existing lead, auto-fill business context
    if lead_id:
        lead = get_prediction_by_id(int(lead_id))
        if lead:
            business_name = business_name or lead.get("business_name", "")
            contact_person = contact_person or lead.get("contact_person", "")
            phone_number = phone_number or lead.get("phone_number", "")

    followup_id = insert_followup({
        "lead_id": lead_id,
        "title": title,
        "business_name": business_name,
        "contact_person": contact_person,
        "phone_number": phone_number,
        "notes": data.get("notes", ""),
        "due_date": due_date,
        "owner": data.get("owner", "Unassigned") or "Unassigned",
        "status": "Pending",
    })
    if lead_id:
        log_activity(int(lead_id), "Follow-up Created", f"Follow-up task created: {title}", "User")

    return jsonify({"success": True, "id": followup_id})


@app.route("/api/followups/<int:followup_id>", methods=["GET"])
def api_get_followup(followup_id):
    """Return a single follow-up as JSON (used by the Edit modal)."""
    followup = get_followup_by_id(followup_id)
    if not followup:
        return jsonify({"error": "Not found"}), 404
    return jsonify(followup)


@app.route("/api/followups/<int:followup_id>/edit", methods=["POST"])
def api_edit_followup(followup_id):
    """Update an existing follow-up task."""
    followup = get_followup_by_id(followup_id)
    if not followup:
        return jsonify({"success": False, "error": "Follow-up not found"}), 404

    data = request.get_json(silent=True) or request.form
    title = (data.get("title") or "").strip()
    due_date = (data.get("due_date") or "").strip()
    if not title or not due_date:
        return jsonify({"success": False, "error": "Title and due date are required."}), 400

    update_followup_record(followup_id, {
        "title": title,
        "business_name": data.get("business_name", followup.get("business_name", "")),
        "contact_person": data.get("contact_person", followup.get("contact_person", "")),
        "phone_number": data.get("phone_number", followup.get("phone_number", "")),
        "notes": data.get("notes", ""),
        "due_date": due_date,
        "owner": data.get("owner", "Unassigned") or "Unassigned",
        "status": followup.get("status", "Pending"),
    })
    return jsonify({"success": True})


@app.route("/api/followups/<int:followup_id>/delete", methods=["POST", "DELETE"])
def api_delete_followup(followup_id):
    """Delete a follow-up task."""
    followup = get_followup_by_id(followup_id)
    if not followup:
        return jsonify({"success": False, "error": "Follow-up not found"}), 404
    delete_followup(followup_id)
    return jsonify({"success": True})


@app.route("/api/followups/<int:followup_id>/complete", methods=["POST"])
def api_complete_followup(followup_id):
    """Mark a follow-up as Completed (or reopen it as Pending)."""
    followup = get_followup_by_id(followup_id)
    if not followup:
        return jsonify({"success": False, "error": "Follow-up not found"}), 404

    data = request.get_json(silent=True) or {}
    completed = data.get("completed", True)
    mark_followup_completed(followup_id, bool(completed))
    return jsonify({"success": True})


# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html"), 404


@app.errorhandler(413)
def too_large(e):
    flash("File too large. Maximum size is 16 MB.", "danger")
    return redirect(url_for("upload"))


@app.errorhandler(500)
def internal_error(e):
    return render_template("500.html", error=str(e)), 500


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    print(f"\n{'='*60}")
    print(f"  {COMPANY_NAME} Lead Scoring CRM")
    print(f"  Starting Flask server at http://{HOST}:{PORT}")
    print(f"{'='*60}\n")
    app.run(host=HOST, port=PORT, debug=DEBUG)
