"""
modules/transactions.py
=======================
Streamlit page: Financial Transactions (المعاملات المالية).
Handles registering new collections/expenses and
displaying the full transaction log.
"""

import streamlit as st
import pandas as pd
from datetime import date
from utils import (
    section_header, show_success, show_error,
    fmt_currency, fmt_date, save_uploaded_file,
    apartment_label, TX_TYPE_LABELS,
)
import database_manager as db


def render():
    section_header("💰 المعاملات المالية")

    # ── Add new transaction ───────────────────────────────────────────────
    with st.expander("➕ تسجيل معاملة جديدة", expanded=True):
        residents = db.get_all_residents()
        res_map   = {apartment_label(r["apartment_number"], r["name"]): r["id"]
                     for r in residents}

        with st.form("new_transaction"):
            selected  = st.selectbox("الشقة", list(res_map.keys()))
            tx_type   = st.selectbox(
                "نوع المعاملة",
                ["Collection", "Expense"],
                format_func=lambda x: TX_TYPE_LABELS[x],
            )
            amount      = st.number_input("المبلغ (ج.م)", min_value=0.0, step=50.0)
            tx_date     = st.date_input("التاريخ", value=date.today())
            description = st.text_area("البيان / الملاحظات")
            receipt_file = st.file_uploader(
                "إيصال (اختياري)", type=["jpg", "jpeg", "png", "pdf"]
            )

            submitted = st.form_submit_button("💾 حفظ المعاملة")

        if submitted:
            if amount <= 0:
                show_error("يرجى إدخال مبلغ أكبر من الصفر.")
            else:
                receipt_path = save_uploaded_file(receipt_file, "receipt")
                db.add_transaction(
                    resident_id  = res_map[selected],
                    tx_type      = tx_type,
                    amount       = amount,
                    description  = description,
                    receipt_path = receipt_path,
                    tx_date      = tx_date.isoformat(),
                )
                show_success("تم تسجيل المعاملة بنجاح.")
                st.rerun()

    st.divider()

    # ── Transaction log ───────────────────────────────────────────────────
    section_header("📋 سجل جميع المعاملات")

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        filter_type = st.selectbox(
            "تصفية حسب النوع",
            ["الكل", "تحصيل", "مصروف"]
        )
    with col_f2:
        search_name = st.text_input("بحث باسم الساكن أو الشقة")

    all_txs = db.get_all_transactions()

    # Apply filters
    filtered = all_txs
    if filter_type == "تحصيل":
        filtered = [t for t in filtered if t["type"] == "Collection"]
    elif filter_type == "مصروف":
        filtered = [t for t in filtered if t["type"] == "Expense"]
    if search_name:
        filtered = [
            t for t in filtered
            if search_name in t["resident_name"]
            or search_name in str(t["apartment_number"])
        ]

    if filtered:
        rows = [
            {
                "التاريخ"     : fmt_date(t["date"]),
                "الشقة"       : f"شقة {t['apartment_number']}",
                "الساكن"      : t["resident_name"],
                "النوع"       : TX_TYPE_LABELS[t["type"]],
                "المبلغ (ج.م)": t["amount"],
                "البيان"      : t["description"] or "—",
            }
            for t in filtered
        ]
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

        # Totals
        total_col = sum(t["amount"] for t in filtered if t["type"] == "Collection")
        total_exp = sum(t["amount"] for t in filtered if t["type"] == "Expense")
        c1, c2, c3 = st.columns(3)
        c1.metric("إجمالي التحصيل", fmt_currency(total_col))
        c2.metric("إجمالي المصروفات", fmt_currency(total_exp))
        c3.metric("الصافي", fmt_currency(total_col - total_exp))
    else:
        st.info("لا توجد معاملات مطابقة للبحث.")
