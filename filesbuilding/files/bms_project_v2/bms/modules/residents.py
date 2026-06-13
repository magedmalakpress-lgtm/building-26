"""
modules/residents.py
====================
Streamlit page: Residents Management (إدارة السكان).
Allows viewing, editing resident info, uploading documents,
and browsing per-apartment transaction history.
"""

import streamlit as st
import pandas as pd
from utils import (
    section_header, show_success, show_error,
    fmt_currency, fmt_date, balance_color,
    save_uploaded_file, apartment_label,
    STATUS_LABELS,
)
import database_manager as db


def render():
    section_header("🏠 إدارة السكان")

    residents = db.get_all_residents()
    if not residents:
        st.warning("لا يوجد سكان مسجلون.")
        return

    # ── Apartment selector ────────────────────────────────────────────────
    options = {apartment_label(r["apartment_number"], r["name"]): r["id"]
               for r in residents}
    selected_label = st.selectbox("اختر الشقة", list(options.keys()))
    resident_id    = options[selected_label]
    resident       = db.get_resident_by_id(resident_id)

    st.divider()

    # ── Two-column layout: Info | Documents ──────────────────────────────
    col_info, col_docs = st.columns([2, 1])

    with col_info:
        st.subheader("بيانات الساكن")
        with st.form(f"edit_resident_{resident_id}"):
            name   = st.text_input("الاسم الكامل", value=resident["name"])
            status = st.selectbox(
                "النوع",
                ["Owner", "Tenant"],
                index=0 if resident["status"] == "Owner" else 1,
                format_func=lambda x: STATUS_LABELS[x],
            )
            phone  = st.text_input("رقم الهاتف", value=resident["phone"] or "")

            st.markdown("**الرصيد الحالي:**")
            st.markdown(balance_color(resident["balance"]), unsafe_allow_html=True)

            if st.form_submit_button("💾 حفظ التعديلات"):
                db.update_resident(resident_id, name=name, status=status, phone=phone)
                show_success("تم تحديث بيانات الساكن.")
                st.rerun()

    with col_docs:
        st.subheader("المستندات")

        # ID Card upload
        id_card = st.file_uploader(
            "بطاقة الهوية", type=["jpg", "jpeg", "png", "pdf"],
            key=f"id_{resident_id}"
        )
        if id_card:
            path = save_uploaded_file(id_card, "id_card")
            db.update_resident(resident_id, id_card_path=path)
            show_success("تم رفع بطاقة الهوية.")

        if resident["id_card_path"]:
            st.caption(f"📎 {resident['id_card_path'].split('/')[-1]}")

        # Contract upload
        contract = st.file_uploader(
            "العقد", type=["jpg", "jpeg", "png", "pdf"],
            key=f"contract_{resident_id}"
        )
        if contract:
            path = save_uploaded_file(contract, "contract")
            db.update_resident(resident_id, contract_path=path)
            show_success("تم رفع العقد.")

        if resident["contract_path"]:
            st.caption(f"📎 {resident['contract_path'].split('/')[-1]}")

    st.divider()

    # ── Transaction history for this resident ─────────────────────────────
    st.subheader("📋 سجل المعاملات")
    txs = db.get_transactions_by_resident(resident_id)
    if txs:
        rows = [
            {
                "التاريخ"  : fmt_date(t["date"]),
                "النوع"    : "تحصيل" if t["type"] == "Collection" else "مصروف",
                "المبلغ"   : fmt_currency(t["amount"]),
                "البيان"   : t["description"] or "—",
            }
            for t in txs
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد معاملات مسجلة لهذه الشقة.")
