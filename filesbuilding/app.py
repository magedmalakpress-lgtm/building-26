"""
app.py  —  عمارة رقم 26 | دار مصر غرب المال والأعمال
"""
import streamlit as st
import os, sys

_BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _BASE)
os.chdir(_BASE)

st.set_page_config(
    page_title="عمارة 26 — دار مصر",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="expanded",
)

import database_manager as db
from utils import inject_rtl_css

db.init_db()
inject_rtl_css()

# ── CSS إضافي للسايدبار ───────────────────────────────────────────────────────
st.markdown("""
<style>
/* لوجو السايدبار */
.logo-circle {
    width: 90px; height: 90px;
    background: linear-gradient(135deg, #1864ab, #1971c2);
    border-radius: 50%;
    display: flex; align-items: center; justify-content: center;
    margin: 0 auto 0.5rem;
    box-shadow: 0 4px 15px rgba(24,100,171,0.35);
    font-size: 2.5rem;
}
.building-title {
    font-size: 1.05rem; font-weight: 900;
    color: #1864ab; text-align: center; line-height: 1.4;
}
.building-sub {
    font-size: 0.75rem; color: #868e96;
    text-align: center; margin-top: 0.2rem;
}
.union-badge {
    background: #e8f4fd; border: 1px solid #74c0fc;
    border-radius: 8px; padding: 0.4rem 0.6rem;
    text-align: center; margin: 0.5rem 0;
    font-size: 0.78rem; color: #1864ab; font-weight: 700;
}
</style>
""", unsafe_allow_html=True)

PAGES = [
    ("dashboard",         "📊", "لوحة التحكم"),
    ("apartment_profile", "🗂️",  "ملف الشقة الشامل"),
    ("residents",         "🏠", "تسجيل السكان والسيارات"),
    ("transactions",      "💰", "المعاملات المالية"),
    ("whatsapp_notify",   "💬", "إشعارات واتساب"),
    ("maintenance",       "🔧", "طلبات الصيانة"),
]

def render_sidebar() -> str:
    with st.sidebar:
        # ── اللوجو والعنوان ────────────────────────────────────────────
        st.markdown("""
        <div style="padding: 1rem 0 0.5rem;">
            <div class="logo-circle">🏢</div>
            <div class="building-title">
                عمارة رقم 26
            </div>
            <div class="building-title" style="font-size:0.85rem; color:#e8590c;">
                دار مصر
            </div>
            <div class="building-sub">غرب المال والأعمال</div>
            <div class="union-badge">🏘️ اتحاد الشاغلين</div>
        </div>
        """, unsafe_allow_html=True)

        st.divider()

        if "active_page" not in st.session_state:
            st.session_state.active_page = "dashboard"

        for key, icon, label in PAGES:
            is_active = st.session_state.active_page == key
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.active_page = key
                st.rerun()

        st.divider()
        st.markdown("""
        <div style="text-align:center; font-size:0.72rem; color:#adb5bd; padding-bottom:0.5rem;">
            © 2025 — عمارة 26 | دار مصر<br>
            جميع الحقوق محفوظة
        </div>
        """, unsafe_allow_html=True)

    return st.session_state.active_page


def route(page_key: str):
    if page_key == "dashboard":
        from modules.dashboard         import render
    elif page_key == "apartment_profile":
        from modules.apartment_profile import render
    elif page_key == "residents":
        from modules.residents         import render
    elif page_key == "transactions":
        from modules.transactions      import render
    elif page_key == "whatsapp_notify":
        from modules.whatsapp_notify   import render
    elif page_key == "maintenance":
        from modules.maintenance       import render
    else:
        st.error("الصفحة غير موجودة.")
        return
    render()


def main():
    active = render_sidebar()
    route(active)

if __name__ == "__main__":
    main()
