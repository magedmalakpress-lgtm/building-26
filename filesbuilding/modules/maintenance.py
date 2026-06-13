"""
modules/maintenance.py
=======================
Maintenance Requests — log new issues, update status & costs.
"""

import streamlit as st
import pandas as pd
from utils import section_header, show_success, show_error, fmt_currency
import database_manager as db

STATUS_MAP = {
    "Pending"    : ("🟡", "قيد الانتظار"),
    "In-Progress": ("🔵", "جارٍ التنفيذ"),
    "Completed"  : ("🟢", "مكتمل"),
}


def render():
    section_header("🔧 طلبات الصيانة")

    # ── Add new request ───────────────────────────────────────────────────
    with st.expander("➕ تسجيل طلب صيانة جديد", expanded=False):
        with st.container(border=True):
            desc = st.text_area("وصف المشكلة", key="maint_desc")
            cost = st.number_input("التكلفة المتوقعة (ج.م)",
                                    min_value=0.0, step=50.0, key="maint_cost")
            if st.button("💾 تسجيل", type="primary", key="maint_submit"):
                if not desc.strip():
                    show_error("يرجى إدخال وصف المشكلة.")
                else:
                    db.add_maintenance(desc.strip(), cost)
                    show_success("تم تسجيل طلب الصيانة.")
                    st.rerun()

    st.divider()
    section_header("📋 قائمة طلبات الصيانة")

    # Filter
    status_filter = st.selectbox(
        "تصفية الحالة",
        ["الكل", "Pending", "In-Progress", "Completed"],
        format_func=lambda x: "الكل" if x == "الكل"
                               else f"{STATUS_MAP[x][0]} {STATUS_MAP[x][1]}",
        key="maint_filter",
    )

    records = db.get_all_maintenance()
    if status_filter != "الكل":
        records = [r for r in records if r["status"] == status_filter]

    if not records:
        st.info("لا توجد طلبات صيانة مطابقة.")
        return

    for rec in records:
        icon, label = STATUS_MAP[rec["status"]]
        with st.container(border=True):
            h1, h2 = st.columns([4, 1])
            h1.markdown(f"**{rec['description']}**")
            h2.markdown(f"{icon} **{label}**")

            e1, e2, e3, e4 = st.columns([3, 2, 2, 1])
            new_status = e1.selectbox(
                "تغيير الحالة",
                ["Pending", "In-Progress", "Completed"],
                index=["Pending","In-Progress","Completed"].index(rec["status"]),
                key=f"mst_{rec['id']}",
                format_func=lambda x: f"{STATUS_MAP[x][0]} {STATUS_MAP[x][1]}",
                label_visibility="collapsed",
            )
            new_est = e2.number_input(
                "متوقع", value=float(rec["estimated_cost"]),
                min_value=0.0, step=50.0,
                key=f"est_{rec['id']}", label_visibility="collapsed"
            )
            new_act = e3.number_input(
                "فعلي", value=float(rec["actual_cost"]),
                min_value=0.0, step=50.0,
                key=f"act_{rec['id']}", label_visibility="collapsed"
            )
            if e4.button("💾", key=f"msave_{rec['id']}", help="حفظ"):
                db.update_maintenance(
                    rec["id"],
                    status=new_status,
                    estimated_cost=new_est,
                    actual_cost=new_act,
                )
                show_success("تم التحديث.")
                st.rerun()
