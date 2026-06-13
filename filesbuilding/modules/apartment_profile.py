"""
modules/apartment_profile.py
=============================
Comprehensive Apartment Profile — the "deep dive" view for a single apartment.
Shows owner/tenant with WhatsApp links, cars, dual-fund financials, documents.
"""

import os
import streamlit as st
import pandas as pd
from utils import (
    section_header, profile_field, fmt_currency, fmt_date,
    fmt_phone_wa, balance_html, show_info, BASE_DIR,
    FUND_LABELS, TYPE_LABELS,
)
import database_manager as db


def _doc_button(label: str, path: str):
    """Show a link-style button that opens the file if it exists."""
    if not path:
        st.caption(f"{label}: *غير مرفق*")
        return
    full = os.path.join(BASE_DIR, path)
    if os.path.exists(full):
        with open(full, "rb") as f:
            st.download_button(
                label=f"📥 تنزيل {label}",
                data=f.read(),
                file_name=os.path.basename(full),
                mime="application/octet-stream",
                use_container_width=True,
            )
    else:
        st.caption(f"{label}: *الملف غير موجود على الخادم*")


def render():
    section_header("🗂️ ملف الشقة الشامل")

    # ── Apartment selector ────────────────────────────────────────────────
    selected = st.selectbox(
        "اختر رقم الشقة",
        list(range(1, 25)),
        format_func=lambda x: f"شقة {x}",
        key="profile_apt_selector",
    )

    apt = db.get_apartment(selected)
    if not apt:
        show_info("لا توجد بيانات مسجلة لهذه الشقة.")
        return

    st.divider()

    # ══════════════════════════════════════════════════════════════════════
    #  ROW 1: Owner | Tenant | Occupants
    # ══════════════════════════════════════════════════════════════════════
    col_owner, col_tenant, col_info = st.columns([2, 2, 1])

    with col_owner:
        with st.container(border=True):
            st.markdown("#### 👤 المالك")
            profile_field("الاسم", apt["owner_name"])
            st.markdown(
                fmt_phone_wa(apt["owner_phone"], "واتساب المالك"),
                unsafe_allow_html=True,
            )

    with col_tenant:
        with st.container(border=True):
            st.markdown("#### 🧑 المستأجر")
            if apt["tenant_name"]:
                profile_field("الاسم", apt["tenant_name"])
                st.markdown(
                    fmt_phone_wa(apt["tenant_phone"], "واتساب المستأجر"),
                    unsafe_allow_html=True,
                )
            else:
                st.info("لا يوجد مستأجر مسجل.")

    with col_info:
        with st.container(border=True):
            st.markdown("#### ℹ️ معلومات")
            st.metric("عدد السكان", apt["occupants_count"] or 1)

    st.divider()

    # ══════════════════════════════════════════════════════════════════════
    #  ROW 2: Financial Summary (two fund cards)
    # ══════════════════════════════════════════════════════════════════════
    section_header("💰 الملخص المالي")
    bal = db.get_apartment_balance(selected)

    fcol1, fcol2 = st.columns(2)

    for col, fund_key, icon, border_color in [
        (fcol1, "Building", "🏢", "#ffd43b"),
        (fcol2, "Compound", "🏘️", "#66d9e8"),
    ]:
        fd = bal[fund_key]
        net = fd["net"]
        with col:
            with st.container(border=True):
                st.markdown(
                    f"<div style='font-size:1.1rem;font-weight:800;"
                    f"border-right:4px solid {border_color};padding-right:.5rem'>"
                    f"{icon} {FUND_LABELS[fund_key]}</div>",
                    unsafe_allow_html=True,
                )
                m1, m2, m3 = st.columns(3)
                m1.metric("تحصيل",   fmt_currency(fd["collected"]))
                m2.metric("مستحق",   fmt_currency(fd["dues"]))
                m3.metric("مصروف",   fmt_currency(fd["expenses"]))

                status_txt  = "✅ لا توجد متأخرات" if net >= 0 else "⚠️ متأخر"
                status_color = "#2f9e44" if net >= 0 else "#c92a2a"
                st.markdown(
                    f"<div style='text-align:center;margin-top:.5rem;"
                    f"font-size:1rem;font-weight:800;color:{status_color}'>"
                    f"الصافي: {balance_html(net)}&nbsp;&nbsp;{status_txt}</div>",
                    unsafe_allow_html=True,
                )

    st.divider()

    # ══════════════════════════════════════════════════════════════════════
    #  ROW 3: Cars
    # ══════════════════════════════════════════════════════════════════════
    with st.expander("🚗 السيارات المسجلة", expanded=True):
        cars = db.get_cars(selected)
        if cars:
            for car in cars:
                st.markdown(
                    f'<span class="car-tag">🚘 {car["model"]} &bull; '
                    f'{car["color"]} &bull; {car["plate_number"]}</span>',
                    unsafe_allow_html=True,
                )
            st.write("")  # spacing
        else:
            st.info("لا توجد سيارات مسجلة لهذه الشقة.")

    # ══════════════════════════════════════════════════════════════════════
    #  ROW 4: Documents
    # ══════════════════════════════════════════════════════════════════════
    with st.expander("📎 المستندات", expanded=False):
        dcol1, dcol2 = st.columns(2)
        with dcol1:
            _doc_button("بطاقة الهوية", apt["id_card_path"])
        with dcol2:
            _doc_button("العقد", apt["contract_path"])

    # ══════════════════════════════════════════════════════════════════════
    #  ROW 5: Full Transaction History
    # ══════════════════════════════════════════════════════════════════════
    with st.expander("📋 سجل المعاملات الكامل", expanded=False):
        txs = db.get_transactions_by_apartment(selected)
        if txs:
            df = pd.DataFrame([{
                "التاريخ" : fmt_date(t["date"]),
                "النوع"   : TYPE_LABELS.get(t["type"], t["type"]),
                "الصندوق" : FUND_LABELS.get(t["fund_type"], t["fund_type"]),
                "المبلغ"  : t["amount"],
                "البيان"  : t["description"] or "—",
            } for t in txs])
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("لا توجد معاملات مسجلة.")
