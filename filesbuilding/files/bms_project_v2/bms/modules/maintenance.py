"""
modules/maintenance.py
======================
Streamlit page: Maintenance Requests (طلبات الصيانة).
Log new maintenance issues and update their status.
"""

import streamlit as st
import pandas as pd
from utils import (
    section_header, show_success, show_error,
    fmt_currency, MAINTENANCE_STATUS_LABELS,
)
import database_manager as db


def render():
    section_header("🔧 طلبات الصيانة")

    # ── Add new request ───────────────────────────────────────────────────
    with st.expander("➕ تسجيل طلب صيانة جديد", expanded=True):
        with st.form("new_maintenance"):
            description    = st.text_area("وصف المشكلة")
            estimated_cost = st.number_input(
                "التكلفة المتوقعة (ج.م)", min_value=0.0, step=50.0
            )
            if st.form_submit_button("💾 تسجيل الطلب"):
                if not description.strip():
                    show_error("يرجى إدخال وصف المشكلة.")
                else:
                    db.add_maintenance(description.strip(), estimated_cost)
                    show_success("تم تسجيل طلب الصيانة.")
                    st.rerun()

    st.divider()
    section_header("📋 قائمة طلبات الصيانة")

    records = db.get_all_maintenance()
    if not records:
        st.info("لا توجد طلبات صيانة.")
        return

    # Filter by status
    status_filter = st.selectbox(
        "تصفية حسب الحالة",
        ["الكل", "Pending", "In-Progress", "Completed"],
        format_func=lambda x: "الكل" if x == "الكل" else MAINTENANCE_STATUS_LABELS[x],
    )
    filtered = records if status_filter == "الكل" \
               else [r for r in records if r["status"] == status_filter]

    for record in filtered:
        with st.container(border=True):
            c1, c2, c3 = st.columns([3, 1, 1])

            with c1:
                st.markdown(f"**{record['description']}**")
                st.caption(
                    f"التكلفة المتوقعة: {fmt_currency(record['estimated_cost'])} | "
                    f"الفعلية: {fmt_currency(record['actual_cost'])}"
                )

            with c2:
                st.markdown(MAINTENANCE_STATUS_LABELS[record["status"]])

            with c3:
                # Inline status update
                new_status = st.selectbox(
                    "تغيير الحالة",
                    ["Pending", "In-Progress", "Completed"],
                    index=["Pending", "In-Progress", "Completed"].index(record["status"]),
                    key=f"status_{record['id']}",
                    format_func=lambda x: MAINTENANCE_STATUS_LABELS[x],
                    label_visibility="collapsed",
                )
                actual = st.number_input(
                    "التكلفة الفعلية",
                    value=float(record["actual_cost"]),
                    min_value=0.0, step=50.0,
                    key=f"actual_{record['id']}",
                    label_visibility="collapsed",
                )
                if st.button("💾", key=f"save_{record['id']}", help="حفظ التعديل"):
                    db.update_maintenance(
                        record["id"],
                        status=new_status,
                        actual_cost=actual,
                    )
                    show_success("تم التحديث.")
                    st.rerun()
