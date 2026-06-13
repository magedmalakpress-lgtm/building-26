"""
utils.py
========
Shared helper utilities for the BMS Streamlit application.
Covers: file upload handling, formatting, RTL CSS injection,
and reusable UI components.
"""

import os
import uuid
import streamlit as st
from datetime import datetime

# ── Path Constants ────────────────────────────────────────────────────────────
BASE_DIR          = os.path.dirname(os.path.abspath(__file__))
UPLOAD_ID_CARDS   = os.path.join(BASE_DIR, "uploads", "id_cards")
UPLOAD_CONTRACTS  = os.path.join(BASE_DIR, "uploads", "contracts")
UPLOAD_RECEIPTS   = os.path.join(BASE_DIR, "uploads", "receipts")

STATUS_LABELS = {
    "Owner" : "مالك",
    "Tenant": "مستأجر",
}

TX_TYPE_LABELS = {
    "Collection": "تحصيل",
    "Expense"   : "مصروف",
}

MAINTENANCE_STATUS_LABELS = {
    "Pending"    : "🟡 قيد الانتظار",
    "In-Progress": "🔵 جارٍ التنفيذ",
    "Completed"  : "🟢 مكتمل",
}


# ── RTL / Arabic CSS ──────────────────────────────────────────────────────────
def inject_rtl_css():
    """
    Inject global CSS into the Streamlit page to support RTL (Arabic) layout.
    Called once at the top of app.py.
    """
    st.markdown(
        """
        <style>
            /* ── Global RTL direction ───────────────────────── */
            html, body, [class*="css"] {
                direction: rtl;
                font-family: 'Segoe UI', 'Cairo', 'Tajawal', Arial, sans-serif;
            }

            /* ── Sidebar ────────────────────────────────────── */
            [data-testid="stSidebar"] {
                direction: rtl;
            }
            [data-testid="stSidebar"] .block-container {
                padding-top: 2rem;
            }

            /* ── Main content area ──────────────────────────── */
            .main .block-container {
                padding-top: 1.5rem;
                max-width: 1200px;
            }

            /* ── Metric cards ───────────────────────────────── */
            [data-testid="stMetric"] {
                background: #f0f4ff;
                border-radius: 10px;
                padding: 1rem;
                border-right: 4px solid #3b5bdb;
            }
            [data-testid="stMetric"] label {
                font-weight: 700;
                color: #364fc7;
            }

            /* ── DataFrames ─────────────────────────────────── */
            [data-testid="stDataFrame"] {
                direction: ltr;   /* tables read better LTR */
            }

            /* ── Section headers ────────────────────────────── */
            .section-header {
                font-size: 1.4rem;
                font-weight: 700;
                color: #1c7ed6;
                border-bottom: 2px solid #1c7ed6;
                padding-bottom: 0.3rem;
                margin-bottom: 1rem;
            }

            /* ── Status badges ──────────────────────────────── */
            .badge-owner  { color: #2f9e44; font-weight: bold; }
            .badge-tenant { color: #1971c2; font-weight: bold; }
            .badge-pending     { color: #e67700; }
            .badge-inprogress  { color: #1971c2; }
            .badge-completed   { color: #2f9e44; }

            /* ── Buttons ────────────────────────────────────── */
            div[data-testid="stButton"] button {
                border-radius: 8px;
            }

            /* ── Upload widgets ─────────────────────────────── */
            [data-testid="stFileUploader"] {
                direction: ltr;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ── File Upload Helpers ───────────────────────────────────────────────────────
def _ensure_upload_dirs():
    """Create upload directories if they don't exist."""
    for folder in (UPLOAD_ID_CARDS, UPLOAD_CONTRACTS, UPLOAD_RECEIPTS):
        os.makedirs(folder, exist_ok=True)


def save_uploaded_file(uploaded_file, category: str) -> str | None:
    """
    Persist a Streamlit UploadedFile to disk.

    Parameters
    ----------
    uploaded_file : st.UploadedFile | None
    category      : 'id_card' | 'contract' | 'receipt'

    Returns the relative file path (str) or None if nothing was uploaded.
    """
    if uploaded_file is None:
        return None

    _ensure_upload_dirs()

    folder_map = {
        "id_card" : UPLOAD_ID_CARDS,
        "contract": UPLOAD_CONTRACTS,
        "receipt" : UPLOAD_RECEIPTS,
    }
    folder = folder_map.get(category, UPLOAD_RECEIPTS)

    ext      = os.path.splitext(uploaded_file.name)[1].lower()
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = os.path.join(folder, filename)

    with open(filepath, "wb") as f:
        f.write(uploaded_file.getbuffer())

    # Return path relative to BASE_DIR for portability
    return os.path.relpath(filepath, BASE_DIR)


# ── Formatting Helpers ────────────────────────────────────────────────────────
def fmt_currency(amount: float) -> str:
    """Format a float as an Egyptian Pound string. e.g. 1,500.00 ج.م"""
    return f"{amount:,.2f} ج.م"


def fmt_date(date_str: str) -> str:
    """Convert ISO date string YYYY-MM-DD to Arabic-friendly DD/MM/YYYY."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").strftime("%d/%m/%Y")
    except Exception:
        return date_str or "—"


def apartment_label(number: int, name: str) -> str:
    """Return a display label like  'شقة 5 — Ahmed Ali'."""
    return f"شقة {number} — {name}"


# ── UI Components ─────────────────────────────────────────────────────────────
def section_header(title: str):
    """Render a styled section header using HTML."""
    st.markdown(f'<div class="section-header">{title}</div>', unsafe_allow_html=True)


def show_success(msg: str):
    st.success(f"✅ {msg}")


def show_error(msg: str):
    st.error(f"❌ {msg}")


def show_info(msg: str):
    st.info(f"ℹ️ {msg}")


def balance_color(balance: float) -> str:
    """Return a coloured string for a balance value."""
    color = "#2f9e44" if balance >= 0 else "#c92a2a"
    return f'<span style="color:{color}; font-weight:bold;">{fmt_currency(balance)}</span>'
