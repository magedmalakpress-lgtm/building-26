"""
modules/dashboard.py
====================
Streamlit page: Main Dashboard (لوحة التحكم).
Displays high-level KPIs and apartment status overview.
"""

import streamlit as st
import pandas as pd
from utils import section_header, fmt_currency, balance_color
import database_manager as db


def render():
    section_header("📊 لوحة التحكم الرئيسية")
    st.caption("نظرة عامة على الوضع المالي والسكاني للعقار")

    # ── KPI Cards ─────────────────────────────────────────────────────────
    summary = db.get_financial_summary()

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي التحصيل",  fmt_currency(summary["total_collected"]))
    k2.metric("إجمالي المصروفات", fmt_currency(summary["total_expenses"]))
    k3.metric("الرصيد الصافي",    fmt_currency(summary["net_balance"]))
    k4.metric("شقق متأخرة",       f'{summary["outstanding"]} شقة')

    st.divider()

    # ── Apartments Status Grid ────────────────────────────────────────────
    section_header("🏢 حالة الشقق (1 → 24)")
    residents = db.get_all_residents()

    cols_per_row = 4
    rows = [residents[i:i+cols_per_row]
            for i in range(0, len(residents), cols_per_row)]

    for row in rows:
        cols = st.columns(cols_per_row)
        for col, r in zip(cols, row):
            balance    = r["balance"]
            bg_color   = "#d3f9d8" if balance >= 0 else "#ffe3e3"
            txt_color  = "#2f9e44" if balance >= 0 else "#c92a2a"
            status_ar  = "مالك" if r["status"] == "Owner" else "مستأجر"
            with col:
                st.markdown(
                    f"""
                    <div style="
                        background:{bg_color};
                        border-radius:10px;
                        padding:0.75rem 0.5rem;
                        text-align:center;
                        margin-bottom:0.5rem;
                    ">
                        <div style="font-size:1.1rem;font-weight:700;">شقة {r['apartment_number']}</div>
                        <div style="font-size:0.8rem;color:#555;">{r['name']}</div>
                        <div style="font-size:0.75rem;color:#777;">{status_ar}</div>
                        <div style="font-size:0.9rem;font-weight:bold;color:{txt_color};">
                            {fmt_currency(balance)}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

    st.divider()

    # ── Recent Transactions ───────────────────────────────────────────────
    section_header("🕐 آخر المعاملات")
    all_txs = db.get_all_transactions()[:10]   # latest 10
    if all_txs:
        df = pd.DataFrame([
            {
                "التاريخ": t["date"],
                "الشقة"  : f"شقة {t['apartment_number']}",
                "الساكن" : t["resident_name"],
                "النوع"  : "تحصيل" if t["type"] == "Collection" else "مصروف",
                "المبلغ" : t["amount"],
                "البيان" : t["description"] or "—",
            }
            for t in all_txs
        ])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد معاملات مسجلة حتى الآن.")
