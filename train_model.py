# =============================================================================
# train_model.py - Random Forest Model Training
# Adz4Needz Lead Scoring CRM Platform
# =============================================================================
# USAGE: python train_model.py
# Run this ONCE before starting the Flask app.
# =============================================================================

import os
import sys
import json
import numpy as np
import pandas as pd
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix,
    classification_report,
)

# --- Local imports ---
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import (
    TRAINING_DATA_PATH,
    MODEL_PATH,
    MODEL_COLUMNS_PATH,
    MODEL_DIR,
    DATA_DIR,
    TRAINING_FEATURES,
    TARGET_COLUMN,
    RF_N_ESTIMATORS,
    RF_MAX_DEPTH,
    RF_RANDOM_STATE,
    RF_TEST_SIZE,
)
from utils import generate_training_data
from database import init_db, save_model_metrics


# =============================================================================
# STAGE 1: LOAD TRAINING DATA
# =============================================================================

def load_training_data():
    """Load training dataset; auto-generate if not found."""
    if not os.path.exists(TRAINING_DATA_PATH):
        print(f"[Train] Training data not found at {TRAINING_DATA_PATH}. Generating synthetic data...")
        os.makedirs(DATA_DIR, exist_ok=True)
        df = generate_training_data(TRAINING_DATA_PATH, n_samples=600)
    else:
        df = pd.read_csv(TRAINING_DATA_PATH)
        print(f"[Train] Training data loaded: {len(df)} rows, {len(df.columns)} columns")

    # Validate target column
    if TARGET_COLUMN not in df.columns:
        raise ValueError(f"Target column '{TARGET_COLUMN}' not found in training data.")

    return df


# =============================================================================
# STAGE 2: FEATURE ENGINEERING
# =============================================================================

def prepare_features(df: pd.DataFrame):
    """
    Preprocess the training DataFrame:
    - Select training feature columns
    - One-hot encode categorical variables
    - Handle missing values
    Returns: X (feature matrix), y (target), model_columns (list)
    """
    print("[Train] Preparing features...")

    # Select only available feature columns
    available_features = [c for c in TRAINING_FEATURES if c in df.columns]
    missing_features = [c for c in TRAINING_FEATURES if c not in df.columns]
    if missing_features:
        print(f"[Train] Warning: Missing feature columns: {missing_features}")

    df_features = df[available_features].copy()

    # One-hot encode categorical columns
    cat_cols = ["Business_Type", "Company_Size", "Location"]
    existing_cats = [c for c in cat_cols if c in df_features.columns]
    df_encoded = pd.get_dummies(df_features, columns=existing_cats, drop_first=False)

    # Ensure numeric types for all remaining columns
    numeric_cols = [
        "Has_Website", "Has_Facebook", "Has_Instagram",
        "Google_Rating", "Google_Reviews",
        "Running_Ads", "Previous_Interaction", "Online_Engagement",
    ]
    for col in numeric_cols:
        if col in df_encoded.columns:
            df_encoded[col] = pd.to_numeric(df_encoded[col], errors="coerce").fillna(0)

    # Fill any remaining NaN
    df_encoded = df_encoded.fillna(0)

    # Target variable
    y = df[TARGET_COLUMN].astype(int)

    model_columns = list(df_encoded.columns)
    print(f"[Train] Feature matrix shape: {df_encoded.shape}")
    print(f"[Train] Feature columns ({len(model_columns)}): {model_columns[:5]}...")

    return df_encoded.values, y.values, model_columns


# =============================================================================
# STAGE 3: MODEL TRAINING
# =============================================================================

def train_model(X_train, y_train):
    """Train the Random Forest Classifier."""
    print("[Train] Training Random Forest Classifier...")
    print(f"[Train] Parameters: n_estimators={RF_N_ESTIMATORS}, max_depth={RF_MAX_DEPTH}")

    model = RandomForestClassifier(
        n_estimators=RF_N_ESTIMATORS,
        max_depth=RF_MAX_DEPTH,
        random_state=RF_RANDOM_STATE,
        n_jobs=-1,
        class_weight="balanced",
    )
    model.fit(X_train, y_train)
    print("[Train] Model training complete.")
    return model


# =============================================================================
# STAGE 4: MODEL EVALUATION
# =============================================================================

def evaluate_model(model, X_test, y_test, model_columns):
    """Evaluate model performance and print metrics."""
    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    roc_auc = roc_auc_score(y_test, y_proba)
    cm = confusion_matrix(y_test, y_pred)
    report = classification_report(y_test, y_pred, zero_division=0)

    print("\n" + "=" * 60)
    print("  MODEL PERFORMANCE METRICS")
    print("=" * 60)
    print(f"  Accuracy  : {accuracy:.4f} ({accuracy*100:.2f}%)")
    print(f"  Precision : {precision:.4f}")
    print(f"  Recall    : {recall:.4f}")
    print(f"  F1 Score  : {f1:.4f}")
    print(f"  ROC AUC   : {roc_auc:.4f}")
    print(f"\n  Confusion Matrix:\n{cm}")
    print(f"\n  Classification Report:\n{report}")
    print("=" * 60)

    # --- Feature Importance ---
    importances = model.feature_importances_
    feature_imp_df = pd.DataFrame({
        "Feature": model_columns,
        "Importance": importances,
    }).sort_values("Importance", ascending=False).head(10)

    print("\n  Top 10 Feature Importances:")
    print(feature_imp_df.to_string(index=False))

    # Save feature importance to JSON
    fi_path = os.path.join(MODEL_DIR, "feature_importance.json")
    feature_imp_df.to_json(fi_path, orient="records")
    print(f"[Train] Feature importance saved to {fi_path}")

    # Save metrics to JSON
    metrics = {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "roc_auc": round(roc_auc, 4),
        "confusion_matrix": cm.tolist(),
        "classification_report": report,
        "trained_at": pd.Timestamp.now().isoformat(),
        "n_samples_train": len(X_test),
    }
    metrics_path = os.path.join(MODEL_DIR, "model_metrics.json")
    with open(metrics_path, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"[Train] Metrics saved to {metrics_path}")

    # Save metrics to SQLite
    try:
        save_model_metrics(accuracy, precision, recall, f1, roc_auc)
        print("[Train] Metrics saved to database.")
    except Exception as e:
        print(f"[Train] Could not save metrics to DB: {e}")

    return metrics


# =============================================================================
# STAGE 5: SAVE MODEL
# =============================================================================

def save_model(model, model_columns):
    """Persist the trained model and column list to disk."""
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(model_columns, MODEL_COLUMNS_PATH)
    print(f"[Train] Model saved to {MODEL_PATH}")
    print(f"[Train] Model columns saved to {MODEL_COLUMNS_PATH}")


# =============================================================================
# MAIN PIPELINE
# =============================================================================

def main():
    print("\n" + "=" * 60)
    print("  ADZ4NEEDZ LEAD SCORING MODEL TRAINING")
    print("=" * 60 + "\n")

    # Stage 0: Init DB
    print("[Train] Initializing database...")
    init_db()

    # Stage 1: Load Data
    df = load_training_data()

    # Stage 2: Feature Engineering
    X, y, model_columns = prepare_features(df)

    # Stage 3: Train/Test Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=RF_TEST_SIZE, random_state=RF_RANDOM_STATE, stratify=y
    )
    print(f"[Train] Split: {len(X_train)} train, {len(X_test)} test")

    # Stage 4: Train Model
    model = train_model(X_train, y_train)

    # Stage 5: Evaluate
    metrics = evaluate_model(model, X_test, y_test, model_columns)

    # Stage 6: Save
    save_model(model, model_columns)

    print("\n[Train] ✅ Training complete! Run `python app.py` to start the CRM.")


if __name__ == "__main__":
    main()
