"""
modules/whatsapp_notify.py
===========================
إرسال إشعارات واتساب جماعية للسكان.
الطريقة: توليد روابط wa.me مع الرسالة المشفرة — تفتح واتساب مباشرة.
"""

import streamlit as st
import urllib.parse
from datetime import date
from utils import section_header, show_success, show_error, fmt_currency
import database_manager as db


def _normalise_phone(phone: str) -> str:
    """تحويل رقم مصري لصيغة دولية +20."""
    digits = phone.strip().replace(" ", "").replace("-", "")
    if not digits:
        return ""
    digits = digits.lstrip("+")
    if digits.startswith("0"):
        digits = "20" + digits[1:]
    elif not digits.startswith("20"):
        digits = "20" + digits
    return digits


def _wa_link(phone: str, message: str) -> str:
    """إنشاء رابط واتساب مع الرسالة."""
    number  = _normalise_phone(phone)
    encoded = urllib.parse.quote(message)
    return f"https://wa.me/{number}?text={encoded}"


def _build_payment_message(apt_no: int, owner_name: str,
                            amount: float, fund: str,
                            month: str, year: int) -> str:
    """بناء نص رسالة التنبيه بالدفع."""
    fund_ar = "مصاريف العمارة" if fund == "Building" else "اتحاد الكمبوند"
    return (
        f"السلام عليكم ورحمة الله 🏢\n"
        f"أ/ {owner_name}\n\n"
        f"تنبيه بموعد سداد:\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"📍 الشقة: {apt_no}\n"
        f"💰 المبلغ: {fmt_currency(amount)}\n"
        f"📋 البيان: {fund_ar} — {month} {year}\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"يرجى السداد في أقرب وقت.\n"
        f"شكراً لتعاونكم 🙏"
    )


def _build_custom_message(apt_no: int, owner_name: str, body: str) -> str:
    return (
        f"السلام عليكم ورحمة الله 🏢\n"
        f"أ/ {owner_name} — شقة {apt_no}\n\n"
        f"{body}\n\n"
        f"إدارة العقار"
    )


# ── واجهة المستخدم ────────────────────────────────────────────────────────────
def render():
    section_header("💬 إشعارات واتساب الجماعية")

    st.info(
        "**كيف يعمل؟** التطبيق يولّد روابط واتساب جاهزة لكل شقة. "
        "اضغط الزر بجانب كل شقة وسيفتح واتساب مباشرة برسالة جاهزة للإرسال."
    )

    tab_payment, tab_custom, tab_bulk = st.tabs([
        "📅 تنبيه بالدفع",
        "✏️ رسالة مخصصة",
        "📢 إرسال للكل دفعة واحدة",
    ])

    apts = db.get_all_apartments()
    apts_with_phone = [a for a in apts
                       if (a["owner_phone"] or "").strip()
                       or (a["tenant_phone"] or "").strip()]

    # ══════════════════════════════════════════════════════════════════════
    # TAB 1: تنبيه بالدفع
    # ══════════════════════════════════════════════════════════════════════
    with tab_payment:
        section_header("⚙️ إعدادات رسالة الدفع")

        c1, c2, c3, c4 = st.columns(4)
        amount = c1.number_input("المبلغ (ج.م)", min_value=0.0,
                                  step=50.0, value=500.0, key="wa_amount")
        fund   = c2.selectbox("الصندوق",
                               ["Building", "Compound"],
                               format_func=lambda x: "مصاريف العمارة"
                                           if x == "Building" else "اتحاد الكمبوند",
                               key="wa_fund")
        months = ["يناير","فبراير","مارس","أبريل","مايو","يونيو",
                  "يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"]
        month  = c3.selectbox("الشهر", months,
                               index=date.today().month - 1, key="wa_month")
        year   = c4.number_input("السنة", min_value=2020, max_value=2100,
                                  value=date.today().year, key="wa_year")

        st.divider()
        st.markdown(f"**{len(apts_with_phone)} شقة لديها رقم هاتف مسجل**")

        # جدول الروابط
        for apt in apts_with_phone:
            phone = (apt["owner_phone"] or apt["tenant_phone"] or "").strip()
            if not phone:
                continue

            msg  = _build_payment_message(
                apt["apartment_number"], apt["owner_name"],
                amount, fund, month, int(year)
            )
            link = _wa_link(phone, msg)
            bal  = db.get_apartment_balance(apt["apartment_number"])
            net  = bal[fund]["net"]

            col_apt, col_name, col_bal, col_btn = st.columns([1, 2, 2, 2])
            col_apt.markdown(f"**شقة {apt['apartment_number']}**")
            col_name.markdown(apt["owner_name"])

            color = "#2f9e44" if net >= 0 else "#c92a2a"
            col_bal.markdown(
                f'<span style="color:{color};font-weight:700">{fmt_currency(net)}</span>',
                unsafe_allow_html=True
            )
            col_btn.markdown(
                f'<a href="{link}" target="_blank" style="'
                f'background:#25d366;color:#fff;padding:.35rem .9rem;'
                f'border-radius:8px;text-decoration:none;font-size:.85rem;font-weight:700">'
                f'💬 فتح واتساب</a>',
                unsafe_allow_html=True
            )

    # ══════════════════════════════════════════════════════════════════════
    # TAB 2: رسالة مخصصة
    # ══════════════════════════════════════════════════════════════════════
    with tab_custom:
        section_header("✏️ اكتب رسالتك")

        body = st.text_area(
            "نص الرسالة (سيتم إضافة اسم الساكن ورقم الشقة تلقائياً)",
            height=150,
            placeholder="مثال: تذكير باجتماع الجمعة القادمة الساعة 8 مساءً في الدور الأرضي...",
            key="wa_custom_body"
        )

        # Filter: specific apartments or all
        target = st.multiselect(
            "اختر الشقق (اتركها فارغة للإرسال للكل)",
            options=[a["apartment_number"] for a in apts_with_phone],
            format_func=lambda x: f"شقة {x}",
            key="wa_custom_target"
        )
        filtered = [a for a in apts_with_phone
                    if not target or a["apartment_number"] in target]

        if body.strip():
            st.divider()
            st.markdown(f"**روابط جاهزة لـ {len(filtered)} شقة:**")
            for apt in filtered:
                phone = (apt["owner_phone"] or apt["tenant_phone"] or "").strip()
                msg   = _build_custom_message(apt["apartment_number"],
                                               apt["owner_name"], body)
                link  = _wa_link(phone, msg)
                c1, c2 = st.columns([3, 2])
                c1.markdown(f"شقة **{apt['apartment_number']}** — {apt['owner_name']}")
                c2.markdown(
                    f'<a href="{link}" target="_blank" style="'
                    f'background:#25d366;color:#fff;padding:.3rem .8rem;'
                    f'border-radius:8px;text-decoration:none;font-size:.85rem;font-weight:700">'
                    f'💬 إرسال</a>',
                    unsafe_allow_html=True
                )
        else:
            st.info("اكتب نص الرسالة أولاً.")

    # ══════════════════════════════════════════════════════════════════════
    # TAB 3: رسائل المتأخرين فقط
    # ══════════════════════════════════════════════════════════════════════
    with tab_bulk:
        section_header("⚠️ تنبيه المتأخرين في السداد")

        fund_b = st.selectbox(
            "الصندوق",
            ["Building", "Compound"],
            format_func=lambda x: "مصاريف العمارة"
                        if x == "Building" else "اتحاد الكمبوند",
            key="wa_bulk_fund"
        )
        reminder_text = st.text_area(
            "نهاية الرسالة (اختياري)",
            value="يرجى التواصل مع إدارة العقار لترتيب السداد.",
            key="wa_bulk_tail"
        )

        # الشقق المتأخرة فقط
        late = []
        for apt in apts_with_phone:
            phone = (apt["owner_phone"] or apt["tenant_phone"] or "").strip()
            if not phone:
                continue
            bal = db.get_apartment_balance(apt["apartment_number"])
            net = bal[fund_b]["net"]
            if net < 0:
                late.append((apt, net))

        if late:
            st.warning(f"⚠️ {len(late)} شقة متأخرة في سداد "
                       f"{'مصاريف العمارة' if fund_b == 'Building' else 'اتحاد الكمبوند'}")
            st.divider()

            for apt, net in late:
                phone = (apt["owner_phone"] or apt["tenant_phone"] or "").strip()
                fund_ar = "مصاريف العمارة" if fund_b == "Building" else "اتحاد الكمبوند"
                msg = (
                    f"السلام عليكم 🏢\n"
                    f"أ/ {apt['owner_name']} — شقة {apt['apartment_number']}\n\n"
                    f"⚠️ يوجد رصيد متأخر:\n"
                    f"━━━━━━━━━━━━━━━━\n"
                    f"📋 {fund_ar}\n"
                    f"💸 المتأخر: {fmt_currency(abs(net))}\n"
                    f"━━━━━━━━━━━━━━━━\n"
                    f"{reminder_text}\n\n"
                    f"شكراً 🙏"
                )
                link = _wa_link(phone, msg)
                c1, c2, c3 = st.columns([1, 2, 2])
                c1.markdown(f"**شقة {apt['apartment_number']}**")
                c2.markdown(apt["owner_name"])
                c3.markdown(
                    f'<a href="{link}" target="_blank" style="'
                    f'background:#c92a2a;color:#fff;padding:.3rem .8rem;'
                    f'border-radius:8px;text-decoration:none;font-size:.85rem;font-weight:700">'
                    f'💬 تنبيه المتأخر</a>',
                    unsafe_allow_html=True
                )
        else:
            st.success("✅ لا توجد شقق متأخرة في هذا الصندوق!")
