"""
modules/residents.py
====================
تسجيل وتعديل بيانات الشقق والسيارات.
الإصلاح: ربط مفاتيح الـ session_state برقم الشقة لضمان تحميل البيانات الصحيحة
         عند التنقل بين الشقق + إصلاح عرض الاسم الكامل في مربع الشقة.
"""

import streamlit as st
from utils import (section_header, show_success, show_error,
                   save_uploaded_file, fmt_currency)
import database_manager as db


# ─────────────────────────────────────────────────────────────────────────────
# السيارات — محرر ديناميكي
# ─────────────────────────────────────────────────────────────────────────────
def _load_cars(apt_no: int):
    """حمّل سيارات الشقة في session_state إذا لم تكن موجودة."""
    key = f"cars_draft_{apt_no}"
    if key not in st.session_state:
        existing = db.get_cars(apt_no)
        st.session_state[key] = [
            {"model": c["model"] or "", "color": c["color"] or "",
             "plate_number": c["plate_number"] or ""}
            for c in existing
        ]
    return key


def _car_editor(apt_no: int):
    """عرض محرر السيارات الديناميكي وإعادة القائمة الحالية."""
    key  = _load_cars(apt_no)
    cars = st.session_state[key]

    st.markdown("##### 🚗 السيارات المرتبطة بالشقة")

    if not cars:
        st.caption("لا توجد سيارات مسجلة — اضغط '➕ إضافة سيارة' لإضافة أولى.")

    to_delete = None
    for i, car in enumerate(cars):
        c1, c2, c3, c4 = st.columns([3, 2, 3, 1])
        car["model"]        = c1.text_input("الموديل",    value=car["model"],
                                             key=f"cm_{apt_no}_{i}")
        car["color"]        = c2.text_input("اللون",      value=car["color"],
                                             key=f"cc_{apt_no}_{i}")
        car["plate_number"] = c3.text_input("رقم اللوحة", value=car["plate_number"],
                                             key=f"cp_{apt_no}_{i}")
        if c4.button("🗑️", key=f"cdel_{apt_no}_{i}", help="حذف"):
            to_delete = i

    if to_delete is not None:
        cars.pop(to_delete)
        st.rerun()

    if st.button("➕ إضافة سيارة", key=f"cadd_{apt_no}"):
        cars.append({"model": "", "color": "", "plate_number": ""})
        st.rerun()

    return cars


# ─────────────────────────────────────────────────────────────────────────────
# الصفحة الرئيسية
# ─────────────────────────────────────────────────────────────────────────────
def render():
    section_header("🏠 تسجيل وتعديل بيانات الشقق")

    # ── اختيار الشقة ─────────────────────────────────────────────────────
    all_apts = db.get_all_apartments()

    # بناء قائمة الشقق مع الاسم الكامل
    def apt_label(a):
        name = (a["owner_name"] or "").strip()
        # نتأكد أن الاسم ليس اسم placeholder تلقائي
        if name and not name.startswith("مالك شقة"):
            return f"شقة {a['apartment_number']} — {name}"
        return f"شقة {a['apartment_number']}"

    apt_options = [a["apartment_number"] for a in all_apts]

    # ── الاختيار بـ selectbox بالأرقام ────────────────────────────────────
    prev_apt = st.session_state.get("res_apt_selector", 1)

    selected = st.selectbox(
        "اختر رقم الشقة",
        options=apt_options,
        format_func=lambda x: apt_label(next(a for a in all_apts if a["apartment_number"] == x)),
        key="res_apt_selector",
    )

    # لو تغير اختيار الشقة — امسح الـ form fields القديمة من session_state
    if prev_apt != selected:
        for suffix in ["owner_name", "owner_phone", "tenant_name",
                       "tenant_phone", "occupants"]:
            st.session_state.pop(f"field_{suffix}_{prev_apt}", None)

    # اجلب بيانات الشقة المختارة
    apt = db.get_apartment(selected)

    # ── بطاقة معلومات الشقة الحالية ──────────────────────────────────────
    if apt and (apt["owner_name"] or "").strip() and \
       not apt["owner_name"].startswith("مالك شقة"):
        st.success(
            f"✅ **شقة {selected}** — "
            f"المالك: **{apt['owner_name']}** | "
            f"السكان: {apt['occupants_count'] or 1} أفراد"
        )
    else:
        st.info(f"ℹ️ شقة {selected} — لم يتم تسجيل بيانات بعد")

    st.divider()

    # ── نموذج البيانات — المفاتيح مرتبطة برقم الشقة ────────────────────
    section_header("👤 بيانات المالك والمستأجر")
    col_owner, col_tenant = st.columns(2)

    # القيم الافتراضية من قاعدة البيانات
    def db_val(field, default=""):
        if apt:
            v = apt[field]
            # لا نعرض الاسم التلقائي المولّد "مالك شقة X"
            if field == "owner_name" and (v or "").startswith("مالك شقة"):
                return ""
            return v or default
        return default

    with col_owner:
        st.markdown("#### 👤 المالك")
        owner_name = st.text_input(
            "اسم المالك الكامل *",
            value=db_val("owner_name"),
            key=f"field_owner_name_{selected}",
            placeholder="مثال: محمد أحمد علي",
        )
        owner_phone = st.text_input(
            "هاتف المالك (واتساب)",
            value=db_val("owner_phone"),
            key=f"field_owner_phone_{selected}",
            placeholder="مثال: 01012345678",
        )

    with col_tenant:
        st.markdown("#### 🧑 المستأجر *(اختياري)*")
        tenant_name = st.text_input(
            "اسم المستأجر",
            value=db_val("tenant_name"),
            key=f"field_tenant_name_{selected}",
            placeholder="اتركه فارغاً إذا لم يوجد مستأجر",
        )
        tenant_phone = st.text_input(
            "هاتف المستأجر (واتساب)",
            value=db_val("tenant_phone"),
            key=f"field_tenant_phone_{selected}",
            placeholder="مثال: 01098765432",
        )

    occupants = st.number_input(
        "عدد السكان",
        min_value=0, max_value=50,
        value=int(db_val("occupants_count", 1) or 1),
        key=f"field_occupants_{selected}",
    )

    st.divider()

    # ── المستندات ─────────────────────────────────────────────────────────
    section_header("📎 المستندات")
    dcol1, dcol2 = st.columns(2)
    with dcol1:
        id_file = st.file_uploader(
            "بطاقة الهوية (صورة / PDF)",
            type=["jpg","jpeg","png","pdf"],
            key=f"id_upload_{selected}",
        )
        if apt and apt["id_card_path"]:
            fname = apt["id_card_path"].split("/")[-1].split("\\")[-1]
            st.caption(f"📄 محفوظة: {fname}")
    with dcol2:
        contract_file = st.file_uploader(
            "العقد (صورة / PDF)",
            type=["jpg","jpeg","png","pdf"],
            key=f"contract_upload_{selected}",
        )
        if apt and apt["contract_path"]:
            fname = apt["contract_path"].split("/")[-1].split("\\")[-1]
            st.caption(f"📄 محفوظ: {fname}")

    st.divider()

    # ── السيارات ──────────────────────────────────────────────────────────
    section_header("🚗 السيارات")
    cars = _car_editor(selected)

    st.divider()

    # ── زر الحفظ ──────────────────────────────────────────────────────────
    if st.button("💾 حفظ بيانات الشقة", type="primary", use_container_width=True,
                 key=f"save_btn_{selected}"):
        if not owner_name.strip():
            show_error("يرجى إدخال اسم المالك.")
            return

        id_path       = save_uploaded_file(id_file,       "id_card")
        contract_path = save_uploaded_file(contract_file, "contract")

        db.upsert_apartment(
            apt_no          = selected,
            owner_name      = owner_name.strip(),
            owner_phone     = owner_phone.strip(),
            tenant_name     = tenant_name.strip(),
            tenant_phone    = tenant_phone.strip(),
            occupants_count = int(occupants),
            id_card_path    = id_path,
            contract_path   = contract_path,
        )

        valid_cars = [c for c in cars if any(v.strip() for v in c.values())]
        db.replace_cars(selected, valid_cars)

        # امسح الـ draft حتى يُعاد تحميله من DB
        st.session_state.pop(f"cars_draft_{selected}", None)

        show_success(
            f"✅ تم حفظ بيانات شقة {selected} — "
            f"{owner_name.strip()} | {len(valid_cars)} سيارة"
        )
        st.rerun()
