"""
app.py
======
Entry point for the Building Management System (BMS).
Initialises the database, injects global RTL CSS, and renders
the sidebar navigation that routes to the correct page module.

Run with:
    streamlit run app.py
"""

import streamlit as st
import os, sys

# ── Ensure project root is on the path ────────────────────────────────────────
# This makes both `database_manager`, `utils`, AND the `modules/` package
# discoverable regardless of where Streamlit is launched from.
_BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _BASE)
os.chdir(_BASE)   # ← key fix: set CWD to the folder that contains app.py

# ── Page configuration (must be the FIRST Streamlit call) ─────────────────────
st.set_page_config(
    page_title    = "نظام إدارة العقار",
    page_icon     = "🏢",
    layout        = "wide",
    initial_sidebar_state = "expanded",
)

# ── Internal imports (after set_page_config) ──────────────────────────────────
import database_manager as db
from utils import inject_rtl_css

# ── One-time DB bootstrap ─────────────────────────────────────────────────────
db.init_db()

# ── Global RTL / Arabic CSS ───────────────────────────────────────────────────
inject_rtl_css()


# ── Sidebar Navigation ────────────────────────────────────────────────────────
def render_sidebar() -> str:
    """
    Draw the sidebar logo, building info, and navigation menu.
    Returns the key of the selected page.
    """
    with st.sidebar:
        # Logo / Branding
        st.markdown(
            """
            <div style="text-align:center; padding: 1rem 0 0.5rem;">
                <div style="font-size:3rem;">🏢</div>
                <div style="font-size:1.3rem; font-weight:700; color:#1c7ed6;">
                    نظام إدارة العقار
                </div>
                <div style="font-size:0.85rem; color:#868e96;">
                    عقار يتكون من 24 شقة
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        # Navigation items  (label, icon, key)
        pages = [
            ("لوحة التحكم",     "📊", "dashboard"),
            ("إدارة السكان",    "🏠", "residents"),
            ("المعاملات المالية","💰", "transactions"),
            ("طلبات الصيانة",   "🔧", "maintenance"),
        ]

        # Store selection in session_state for persistence across reruns
        if "active_page" not in st.session_state:
            st.session_state.active_page = "dashboard"

        for label, icon, key in pages:
            is_active = st.session_state.active_page == key
            btn_style = (
                "background:#e7f5ff; border-radius:8px; color:#1c7ed6; font-weight:700;"
                if is_active else ""
            )
            if st.button(
                f"{icon}  {label}",
                key=f"nav_{key}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.active_page = key
                st.rerun()

        st.divider()
        st.caption("© 2025 — جميع الحقوق محفوظة")

    return st.session_state.active_page


# ── Page Routing ──────────────────────────────────────────────────────────────
def route(page_key: str):
    """
    Import and render the selected page module.
    Lazy imports keep startup fast and isolate each page.
    """
    if page_key == "dashboard":
        from modules.dashboard    import render
    elif page_key == "residents":
        from modules.residents    import render
    elif page_key == "transactions":
        from modules.transactions import render
    elif page_key == "maintenance":
        from modules.maintenance  import render
    else:
        st.error("الصفحة غير موجودة.")
        return

    render()


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    active_page = render_sidebar()
    route(active_page)


if __name__ == "__main__":
    main()
