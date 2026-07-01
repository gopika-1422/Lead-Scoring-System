# Adz4Needz Lead Scoring CRM Platform

AI-powered CRM platform that predicts business conversion probability using a Random Forest Classifier.

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Train the model (run once)
python train_model.py

# 3. Start the Flask app
python app.py
```

Open **http://localhost:5000** in your browser.

No SMTP/email configuration is required — this build has no email automation module.

---

## Deployment

This project is deployment-ready for **Render**, **Railway**, **Vercel** (via a Python/WSGI adapter), or **PythonAnywhere**:

- No SMTP/email credentials to configure.
- SQLite database (`lead_scoring.db`) is created automatically on first run via `init_db()`.
- Entry point: `app.py` (`app = Flask(__name__)`), production server: `gunicorn app:app`.
- Set `DEBUG = False` in `config.py` before deploying to production.
- **Python version is pinned to 3.11.9** via the `.python-version` file (Render's supported mechanism) and `render.yaml`'s `PYTHON_VERSION` env var. This avoids build failures on platforms that default to a newer Python (e.g. 3.13/3.14) for which `pandas==2.2.2` has no prebuilt wheel and would otherwise try to compile from source and fail.
  - If you're deploying as a plain Web Service (not via the Blueprint/`render.yaml`), also set `PYTHON_VERSION=3.11.9` manually under your service's **Environment** tab on Render — an env var set there takes priority over `.python-version`.
- `render.yaml` and `Procfile` are included so Render/Railway auto-detect the build (`pip install -r requirements.txt && python train_model.py`) and start (`gunicorn app:app`) commands.

---

## Features

- **ML Prediction** — Random Forest scores leads 0–100%
- **Upload & Predict** — CSV/XLSX file upload triggers prediction
- **CRM Dashboard** — KPI cards, Plotly charts, activity feed
- **Leaderboard** — Ranked leads by conversion probability
- **Contact Actions** — Call, WhatsApp, Website buttons
- **Status Tracking** — New → Converted pipeline
- **Notes** — Unlimited CRM notes per lead
- **Follow-ups** — Dedicated Follow-ups page (Due Today, Due Tomorrow, Upcoming, Completed) with full Add/Edit/Delete/Complete — stored entirely in SQLite, no email required
- **Exports** — CSV, Excel (color-coded), PDF report
- **Dark Mode** — Toggle in top navbar

---

## Upload File Format

Required columns: `Business_Name`, `Business_Type`, `Company_Size`, `Location`, `Has_Website`, `Has_Facebook`, `Has_Instagram`, `Google_Rating`, `Google_Reviews`, `Running_Ads`, `Previous_Interaction`, `Online_Engagement`

Optional CRM columns: `Contact_Person`, `Designation`, `Email`, `Phone_Number`, `Alternate_Phone`, `WhatsApp_Number`, `Website_URL`, `Address`, `City`, `State`, `Postal_Code`

Download sample files from the Upload page.

---

## Priority Logic

| Score | Priority | Action |
|-------|----------|--------|
| 80–100% | 🔴 High | Call Immediately |
| 60–79% | 🟡 Medium | Schedule Sales Meeting |
| 0–59% | 🔵 Low | Add to Nurture Campaign |

---

## Tech Stack

- **Backend**: Python, Flask, SQLite
- **ML**: Scikit-Learn (Random Forest Classifier)
- **Frontend**: Bootstrap 5, Plotly.js, Bootstrap Icons
- **Exports**: OpenPyXL (Excel), ReportLab (PDF)

---

## Folder Structure

```
project/
├── app.py              # Flask routes
├── train_model.py      # Model training (run once)
├── database.py         # SQLite schema & helpers
├── config.py           # All configuration
├── utils.py            # Utility functions
├── generate_ranked_list.py  # CSV/Excel/PDF export
├── data/               # CSV files & uploads
├── models/             # Saved ML model files
├── static/             # CSS, JS, images
├── templates/          # Jinja2 HTML templates
└── output/             # Generated export files
```

---

## Company

**Adz4Needz** — Digital Marketing Solutions
