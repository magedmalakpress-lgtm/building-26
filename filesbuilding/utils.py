"""
utils.py
========
Shared helpers: RTL CSS injection, file upload, formatting, UI components.
"""

import os, uuid, streamlit as st
from datetime import datetime

BASE_DIR         = os.path.dirname(os.path.abspath(__file__))
UPLOAD_ID_CARDS  = os.path.join(BASE_DIR, "uploads", "id_cards")
UPLOAD_CONTRACTS = os.path.join(BASE_DIR, "uploads", "contracts")
UPLOAD_RECEIPTS  = os.path.join(BASE_DIR, "uploads", "receipts")

FUND_LABELS = {"Building": "مصاريف العمارة", "Compound": "اتحاد الكمبوند"}
TYPE_LABELS = {"Collection": "تحصيل", "Expense": "مصروف", "Due": "مستحق"}


# ── RTL / Arabic CSS ──────────────────────────────────────────────────────────
def inject_rtl_css():
    st.markdown("""
    <style>
        /* ── Global RTL ─────────────────────────────────────── */
        html, body, [class*="css"] {
            direction: rtl;
            font-family: 'Cairo', 'Segoe UI', 'Tajawal', Arial, sans-serif;
        }
        [data-testid="stSidebar"] { direction: rtl; }
        .main .block-container { padding-top: 1.5rem; max-width: 1280px; }

        /* ── Section header ─────────────────────────────────── */
        .sec-header {
            font-size: 1.35rem; font-weight: 800; color: #1864ab;
            border-bottom: 3px solid #1864ab;
            padding-bottom: .35rem; margin-bottom: 1rem;
        }

        /* ── Metric cards ───────────────────────────────────── */
        [data-testid="stMetric"] {
            background: #f0f4ff; border-radius: 12px;
            padding: 1rem; border-right: 5px solid #1864ab;
        }
        [data-testid="stMetric"] label { font-weight: 800; color: #1864ab; }

        /* ── Apartment grid card ────────────────────────────── */
        .apt-card {
            border-radius: 12px; padding: .7rem .5rem;
            text-align: center; margin-bottom: .5rem;
            box-shadow: 0 1px 4px rgba(0,0,0,.12);
            transition: transform .15s;
        }
        .apt-card:hover { transform: translateY(-2px); }
        .apt-num  { font-size: 1.1rem; font-weight: 800; }
        .apt-name { font-size: .78rem; color: #555; white-space: nowrap;
                    overflow: hidden; text-overflow: ellipsis; }
        .apt-bal  { font-size: .9rem; font-weight: 700; margin-top: .2rem; }

        /* ── WhatsApp button ────────────────────────────────── */
        .wa-btn {
            display: inline-block;
            background: #25d366; color: #fff !important;
            border-radius: 8px; padding: .3rem .8rem;
            text-decoration: none; font-size: .85rem; font-weight: 700;
            margin-right: .4rem;
        }
        .wa-btn:hover { background: #1ebe5d; }

        /* ── Profile section box ────────────────────────────── */
        .profile-box {
            background: #f8f9fa; border-radius: 12px;
            padding: 1rem 1.2rem; margin-bottom: .8rem;
            border-right: 4px solid #74c0fc;
        }
        .profile-label { font-size: .78rem; color: #868e96; margin-bottom: 0; }
        .profile-value { font-size: 1rem; font-weight: 700; margin: 0; }

        /* ── Car tag ────────────────────────────────────────── */
        .car-tag {
            display: inline-block; background: #e7f5ff;
            border: 1px solid #74c0fc; border-radius: 20px;
            padding: .2rem .75rem; margin: .25rem;
            font-size: .85rem; font-weight: 600; color: #1864ab;
        }

        /* ── Fund badge ─────────────────────────────────────── */
        .badge-building { background:#fff9db; color:#e67700;
            border:1px solid #ffd43b; border-radius:20px;
            padding:.15rem .6rem; font-size:.78rem; font-weight:700; }
        .badge-compound { background:#e3fafc; color:#0c8599;
            border:1px solid #66d9e8; border-radius:20px;
            padding:.15rem .6rem; font-size:.78rem; font-weight:700; }

        /* ── DataFrames go LTR for readability ──────────────── */
        [data-testid="stDataFrame"] { direction: ltr; }

        /* ── Tables ─────────────────────────────────────────── */
        div[data-testid="stButton"] button { border-radius: 8px; }
        [data-testid="stFileUploader"] { direction: ltr; }
    </style>
    """, unsafe_allow_html=True)


# ── File Helpers ──────────────────────────────────────────────────────────────
def _ensure_dirs():
    for d in (UPLOAD_ID_CARDS, UPLOAD_CONTRACTS, UPLOAD_RECEIPTS):
        os.makedirs(d, exist_ok=True)

def save_uploaded_file(uploaded_file, category: str) -> str:
    """Save to disk, return relative path. Returns '' if nothing uploaded."""
    if not uploaded_file:
        return ""
    _ensure_dirs()
    folder = {"id_card": UPLOAD_ID_CARDS,
               "contract": UPLOAD_CONTRACTS,
               "receipt": UPLOAD_RECEIPTS}.get(category, UPLOAD_RECEIPTS)
    ext  = os.path.splitext(uploaded_file.name)[1].lower()
    name = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(folder, name)
    with open(path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return os.path.relpath(path, BASE_DIR)


# ── Formatting ────────────────────────────────────────────────────────────────
def fmt_currency(v: float) -> str:
    return f"{v:,.2f} ج.م"

def fmt_date(s: str) -> str:
    try:    return datetime.strptime(s, "%Y-%m-%d").strftime("%d/%m/%Y")
    except: return s or "—"

def fmt_phone_wa(phone: str, label: str = "واتساب") -> str:
    """Return an HTML anchor that opens WhatsApp for the given phone."""
    if not phone or not phone.strip():
        return "<span style='color:#aaa'>—</span>"
    # Normalise Egyptian numbers: strip leading 0, prepend +20
    digits = phone.strip().lstrip("+")
    if digits.startswith("0"):
        digits = "20" + digits[1:]
    elif not digits.startswith("20"):
        digits = "20" + digits
    return (f'<a class="wa-btn" href="https://wa.me/{digits}" target="_blank">'
            f'💬 {label}</a> '
            f'<span style="font-size:.9rem;color:#555">{phone}</span>')


# ── UI Helpers ────────────────────────────────────────────────────────────────
def section_header(title: str):
    st.markdown(f'<div class="sec-header">{title}</div>', unsafe_allow_html=True)

def profile_field(label: str, value: str):
    st.markdown(
        f'<div class="profile-box">'
        f'<p class="profile-label">{label}</p>'
        f'<p class="profile-value">{value or "—"}</p>'
        f'</div>',
        unsafe_allow_html=True
    )

def show_success(m): st.success(f"✅ {m}")
def show_error(m):   st.error(f"❌ {m}")
def show_info(m):    st.info(f"ℹ️ {m}")

def balance_html(net: float) -> str:
    c = "#2f9e44" if net >= 0 else "#c92a2a"
    sign = "+" if net >= 0 else ""
    return f'<span style="color:{c};font-weight:800">{sign}{fmt_currency(net)}</span>'
