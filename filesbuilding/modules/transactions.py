"""
modules/transactions.py  —  المعاملات المالية
يشمل: تحصيل/مستحق للشقق + مصاريف عامة منفصلة + اشتراكات سنوية + سجل كامل
"""
import streamlit as st
import pandas as pd
from datetime import date
from utils import (section_header, show_success, show_error,
                   fmt_currency, fmt_date, save_uploaded_file,
                   FUND_LABELS, TYPE_LABELS)
import database_manager as db


# ── تسجيل تحصيل أو مستحق لشقة ───────────────────────────────────────────────
def _add_transaction_section():
    section_header("➕ تسجيل تحصيل / مستحق لشقة")
    apts   = db.get_all_apartments()
    apt_map = {f"شقة {a['apartment_number']} — {a['owner_name']}": a["apartment_number"]
               for a in apts}
    with st.container(border=True):
        col1, col2 = st.columns(2)
        selected_label = col1.selectbox("الشقة", list(apt_map.keys()), key="tx_apt")
        apt_no         = apt_map[selected_label]
        tx_type = col2.selectbox("نوع المعاملة",
                                  ["Collection", "Due"],
                                  format_func=lambda x: TYPE_LABELS[x],
                                  key="tx_type")
        col3, col4 = st.columns(2)
        fund_type = col3.selectbox("الصندوق",
                                    ["Building", "Compound"],
                                    format_func=lambda x: FUND_LABELS[x],
                                    key="tx_fund")
        amount = col4.number_input("المبلغ (ج.م)", min_value=0.0, step=50.0, key="tx_amount")
        col5, col6 = st.columns(2)
        tx_date = col5.date_input("التاريخ", value=date.today(), key="tx_date")
        desc    = col6.text_input("البيان", key="tx_desc")
        receipt = st.file_uploader("إيصال (اختياري)", type=["jpg","jpeg","png","pdf"], key="tx_receipt")

        if st.button("💾 حفظ", type="primary", use_container_width=True, key="tx_save"):
            if amount <= 0:
                show_error("يرجى إدخال مبلغ أكبر من الصفر.")
            else:
                rpath = save_uploaded_file(receipt, "receipt")
                db.add_transaction(apt_no, tx_type, amount, fund_type,
                                   desc, rpath, tx_date.isoformat())
                show_success(f"تم تسجيل {TYPE_LABELS[tx_type]} بمبلغ {fmt_currency(amount)} لشقة {apt_no}.")
                st.rerun()


# ── تسجيل مصروف عام للعمارة ──────────────────────────────────────────────────
def _add_expense_section():
    section_header("🔧 تسجيل مصروف عام للعمارة")
    st.info("المصاريف العامة (صيانة، كهرباء، نظافة...) تُسجَّل هنا وتظهر في اللوحة الرئيسية مباشرة.")
    with st.container(border=True):
        col1, col2 = st.columns(2)
        fund_type = col1.selectbox("الصندوق",
                                    ["Building", "Compound"],
                                    format_func=lambda x: FUND_LABELS[x],
                                    key="exp_fund")
        amount = col2.number_input("المبلغ (ج.م)", min_value=0.0, step=50.0, key="exp_amount")
        col3, col4 = st.columns(2)
        exp_date = col3.date_input("التاريخ", value=date.today(), key="exp_date")
        desc     = col4.text_input("البيان (مثال: صيانة مضخة، فاتورة كهرباء...)", key="exp_desc")
        receipt  = st.file_uploader("إيصال (اختياري)", type=["jpg","jpeg","png","pdf"], key="exp_receipt")

        if st.button("💾 تسجيل المصروف", type="primary", use_container_width=True, key="exp_save"):
            if amount <= 0:
                show_error("يرجى إدخال مبلغ.")
            elif not desc.strip():
                show_error("يرجى إدخال بيان المصروف.")
            else:
                rpath = save_uploaded_file(receipt, "receipt")
                db.add_general_expense(fund_type, amount, desc.strip(),
                                       rpath, exp_date.isoformat())
                show_success(f"تم تسجيل مصروف {fmt_currency(amount)} — {desc}")
                st.rerun()

    # عرض سجل المصاريف العامة
    st.divider()
    section_header("📋 سجل المصاريف العامة")
    expenses = db.get_general_expenses()
    if expenses:
        df = pd.DataFrame([{
            "التاريخ"  : fmt_date(e["date"]),
            "الصندوق"  : FUND_LABELS.get(e["fund_type"], e["fund_type"]),
            "المبلغ"   : e["amount"],
            "البيان"   : e["description"] or "—",
        } for e in expenses])
        st.dataframe(df, use_container_width=True, hide_index=True)
        total_b = sum(e["amount"] for e in expenses if e["fund_type"] == "Building")
        total_c = sum(e["amount"] for e in expenses if e["fund_type"] == "Compound")
        s1, s2 = st.columns(2)
        s1.metric("إجمالي مصاريف العمارة", fmt_currency(total_b))
        s2.metric("إجمالي مصاريف الكمبوند", fmt_currency(total_c))
    else:
        st.info("لا توجد مصاريف عامة مسجلة.")


# ── اشتراكات سنوية ───────────────────────────────────────────────────────────
def _annual_dues_section():
    section_header("📅 توليد الاشتراكات السنوية")
    with st.container(border=True):
        st.markdown("**⚙️ هذا الإجراء يُنشئ معاملة «مستحق» لكل الشقق الـ24 دفعةً واحدة.**")
        col_amt, col_yr, col_fund = st.columns(3)
        amount    = col_amt.number_input("المبلغ لكل شقة (ج.م)", min_value=1.0, step=50.0,
                                          value=1200.0, key="dues_amount")
        year      = col_yr.number_input("السنة", min_value=2020, max_value=2100,
                                         value=date.today().year, key="dues_year")
        fund_type = col_fund.selectbox("الصندوق", ["Compound", "Building"],
                                        format_func=lambda x: FUND_LABELS[x], key="dues_fund")
        confirm = st.checkbox(
            f"✅ أؤكد إنشاء اشتراكات {FUND_LABELS[fund_type]} لسنة {int(year)} "
            f"بمبلغ {fmt_currency(amount)} لكل شقة", key="dues_confirm")
        if st.button("🚀 توليد الاشتراكات الآن", type="primary",
                     disabled=not confirm, use_container_width=True, key="dues_btn"):
            count = db.generate_annual_dues(amount=amount, year=int(year), fund_type=fund_type)
            show_success(f"تم إنشاء {count} اشتراك سنوي — {FUND_LABELS[fund_type]} — {int(year)}")
            st.rerun()


# ── سجل المعاملات ────────────────────────────────────────────────────────────
def _log_section():
    section_header("📋 سجل جميع معاملات الشقق")
    all_txs = db.get_all_transactions()
    fc1, fc2, fc3 = st.columns(3)
    f_type = fc1.selectbox("النوع", ["الكل", "Collection", "Due"],
                            format_func=lambda x: "الكل" if x == "الكل" else TYPE_LABELS[x],
                            key="log_type")
    f_fund = fc2.selectbox("الصندوق", ["الكل", "Building", "Compound"],
                            format_func=lambda x: "الكل" if x == "الكل" else FUND_LABELS[x],
                            key="log_fund")
    f_apt  = fc3.text_input("بحث برقم الشقة أو الاسم", key="log_search")
    filtered = all_txs
    if f_type != "الكل":
        filtered = [t for t in filtered if t["type"] == f_type]
    if f_fund != "الكل":
        filtered = [t for t in filtered if t["fund_type"] == f_fund]
    if f_apt:
        filtered = [t for t in filtered
                    if f_apt in str(t["apartment_number"]) or f_apt in (t["owner_name"] or "")]
    if filtered:
        df = pd.DataFrame([{
            "التاريخ" : fmt_date(t["date"]),
            "الشقة"   : f"شقة {t['apartment_number']}",
            "الساكن"  : t["owner_name"],
            "النوع"   : TYPE_LABELS.get(t["type"], t["type"]),
            "الصندوق" : FUND_LABELS.get(t["fund_type"], t["fund_type"]),
            "المبلغ"  : t["amount"],
            "البيان"  : t["description"] or "—",
        } for t in filtered])
        st.dataframe(df, use_container_width=True, hide_index=True)
        tc = sum(t["amount"] for t in filtered if t["type"] == "Collection")
        td = sum(t["amount"] for t in filtered if t["type"] == "Due")
        s1, s2, s3 = st.columns(3)
        s1.metric("تحصيل", fmt_currency(tc))
        s2.metric("مستحق", fmt_currency(td))
        s3.metric("صافي", fmt_currency(tc - td))
    else:
        st.info("لا توجد معاملات مطابقة.")


def render():
    tab1, tab2, tab3, tab4 = st.tabs([
        "💵 تحصيل / مستحق",
        "🔧 مصاريف عامة",
        "📅 اشتراكات سنوية",
        "📋 سجل المعاملات",
    ])
    with tab1: _add_transaction_section()
    with tab2: _add_expense_section()
    with tab3: _annual_dues_section()
    with tab4: _log_section()
