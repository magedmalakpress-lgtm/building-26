"""
modules/dashboard.py  —  لوحة التحكم الرئيسية
إصلاح: عرض الاسم الكامل في مربعات الشقق بدون قطع
"""
import streamlit as st
import pandas as pd
from utils import section_header, fmt_currency
import database_manager as db


def render():
    section_header("📊 لوحة التحكم الرئيسية")
    st.caption("نظرة عامة على الوضع المالي والسكاني للعقار")

    summary = db.get_financial_summary()
    b = summary["building"]
    c = summary["compound"]

    # ── مصاريف العمارة ────────────────────────────────────────────────────
    st.markdown("#### 🏢 مصاريف العمارة")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("إجمالي التحصيل",   fmt_currency(b["collected"]))
    k2.metric("إجمالي المستحقات", fmt_currency(b["dues"]))
    k3.metric("المصروفات العامة", fmt_currency(b["expenses"]))
    delta_b = b["collected"] - b["dues"] - b["expenses"]
    k4.metric("الصافي (عمارة)",
              fmt_currency(abs(delta_b)),
              delta="✅ فائض" if delta_b >= 0 else "⚠️ عجز")

    # ── اتحاد الكمبوند ────────────────────────────────────────────────────
    st.markdown("#### 🏘️ اتحاد الكمبوند")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("إجمالي التحصيل",   fmt_currency(c["collected"]))
    c2.metric("إجمالي المستحقات", fmt_currency(c["dues"]))
    c3.metric("المصروفات العامة", fmt_currency(c["expenses"]))
    delta_c = c["collected"] - c["dues"] - c["expenses"]
    c4.metric("الصافي (كمبوند)",
              fmt_currency(abs(delta_c)),
              delta="✅ فائض" if delta_c >= 0 else "⚠️ عجز")

    st.divider()

    # ── آخر المصاريف ─────────────────────────────────────────────────────
    expenses = db.get_general_expenses(limit=5)
    if expenses:
        with st.expander("📋 آخر المصاريف العامة", expanded=False):
            df_exp = pd.DataFrame([{
                "التاريخ" : e["date"],
                "الصندوق" : "عمارة" if e["fund_type"] == "Building" else "كمبوند",
                "المبلغ"  : e["amount"],
                "البيان"  : e["description"] or "—",
            } for e in expenses])
            st.dataframe(df_exp, use_container_width=True, hide_index=True)

    st.divider()

    # ── حالة الشقق — 4 في كل صف ──────────────────────────────────────────
    section_header("🏠 حالة الشقق (1 → 24)")
    apts = db.get_all_apartments()

    COLS = 4  # 4 شقق في الصف الواحد → مساحة أكبر للاسم

    rows = [apts[i:i+COLS] for i in range(0, len(apts), COLS)]
    for row in rows:
        cols = st.columns(COLS)
        for col, apt in zip(cols, row):
            bal  = db.get_apartment_balance(apt["apartment_number"])
            net  = bal["Building"]["net"] + bal["Compound"]["net"]
            bg   = "#d3f9d8" if net >= 0 else "#ffe3e3"
            tc   = "#2f9e44" if net >= 0 else "#c92a2a"
            raw  = (apt["owner_name"] or "").strip()
            # لا تعرض الاسم التلقائي المولّد
            name = raw if raw and not raw.startswith("مالك شقة") else "—"
            with col:
                st.markdown(
                    f"""<div style="
                            background:{bg};
                            border-radius:12px;
                            padding:0.8rem 0.6rem;
                            text-align:center;
                            margin-bottom:0.5rem;
                            box-shadow:0 1px 4px rgba(0,0,0,.1);
                        ">
                        <div style="font-size:1rem;font-weight:900;color:#1864ab;">
                            شقة {apt['apartment_number']}
                        </div>
                        <div style="
                            font-size:0.82rem;color:#444;
                            margin:0.25rem 0;
                            word-break:break-word;
                            line-height:1.3;
                        ">{name}</div>
                        <div style="font-size:0.9rem;font-weight:800;color:{tc};">
                            {fmt_currency(net)}
                        </div>
                    </div>""",
                    unsafe_allow_html=True,
                )

    st.divider()

    # ── آخر 10 معاملات ───────────────────────────────────────────────────
    section_header("🕐 آخر 10 معاملات")
    txs = db.get_all_transactions()[:10]
    if txs:
        type_map = {"Collection": "تحصيل", "Expense": "مصروف", "Due": "مستحق"}
        fund_map = {"Building": "عمارة", "Compound": "كمبوند"}
        df = pd.DataFrame([{
            "التاريخ" : t["date"],
            "الشقة"   : f"شقة {t['apartment_number']}",
            "الساكن"  : t["owner_name"],
            "النوع"   : type_map.get(t["type"], t["type"]),
            "الصندوق" : fund_map.get(t["fund_type"], t["fund_type"]),
            "المبلغ"  : t["amount"],
            "البيان"  : t["description"] or "—",
        } for t in txs])
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("لا توجد معاملات مسجلة حتى الآن.")
