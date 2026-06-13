"""
migrate_db.py
=============
يُشغَّل مرة واحدة فقط لترقية قاعدة البيانات القديمة إلى المخطط الجديد.
Run once:  python migrate_db.py

ماذا يفعل:
1. يُضيف الأعمدة الناقصة لجدول residents (owner_name, owner_phone, إلخ)
2. يُنشئ جدول cars إذا لم يكن موجوداً
3. يُضيف عمود fund_type لجدول transactions
4. يُضيف عمود type القيمة Due إذا لم تكن موجودة
5. يُعيد تسمية العمود القديم name → owner_name
"""

import sqlite3, os, sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "database", "bms.db")

def col_exists(conn, table, col):
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    return col in cols

def table_exists(conn, table):
    r = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return r is not None

def migrate():
    if not os.path.exists(DB_PATH):
        print("❌ لم يتم العثور على قاعدة البيانات في:", DB_PATH)
        print("   تأكد أن migrate_db.py موجود في نفس مجلد app.py")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = OFF")   # نوقف FKs أثناء التعديل

    print("🔄 بدء الترقية...")

    # ══════════════════════════════════════════════════════════════════════
    # 1. جدول residents — إضافة الأعمدة الجديدة
    # ══════════════════════════════════════════════════════════════════════
    res_cols_to_add = [
        ("owner_name",      "TEXT DEFAULT ''"),
        ("owner_phone",     "TEXT DEFAULT ''"),
        ("tenant_name",     "TEXT DEFAULT ''"),
        ("tenant_phone",    "TEXT DEFAULT ''"),
        ("occupants_count", "INTEGER DEFAULT 1"),
        ("id_card_path",    "TEXT DEFAULT ''"),
        ("contract_path",   "TEXT DEFAULT ''"),
    ]
    for col, definition in res_cols_to_add:
        if not col_exists(conn, "residents", col):
            conn.execute(f"ALTER TABLE residents ADD COLUMN {col} {definition}")
            print(f"   ✅ residents: أُضيف عمود {col}")
        else:
            print(f"   ⏭️  residents: العمود {col} موجود مسبقاً")

    # نسخ القيم القديمة من name → owner_name إذا كان name موجوداً
    if col_exists(conn, "residents", "name"):
        conn.execute("""
            UPDATE residents
            SET owner_name = name
            WHERE owner_name = '' AND name IS NOT NULL AND name != ''
        """)
        print("   ✅ residents: تم نسخ name → owner_name")

    # نسخ phone القديم → owner_phone
    if col_exists(conn, "residents", "phone"):
        conn.execute("""
            UPDATE residents
            SET owner_phone = phone
            WHERE owner_phone = '' AND phone IS NOT NULL AND phone != ''
        """)
        print("   ✅ residents: تم نسخ phone → owner_phone")

    # ══════════════════════════════════════════════════════════════════════
    # 2. جدول cars — إنشاء إذا لم يكن موجوداً
    # ══════════════════════════════════════════════════════════════════════
    if not table_exists(conn, "cars"):
        conn.execute("""
            CREATE TABLE cars (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                apartment_number INTEGER NOT NULL,
                model            TEXT DEFAULT '',
                color            TEXT DEFAULT '',
                plate_number     TEXT DEFAULT ''
            )
        """)
        print("   ✅ تم إنشاء جدول cars")
    else:
        print("   ⏭️  جدول cars موجود مسبقاً")

    # ══════════════════════════════════════════════════════════════════════
    # 3. جدول transactions — إضافة fund_type و apartment_number
    # ══════════════════════════════════════════════════════════════════════
    tx_cols_to_add = [
        ("fund_type",        "TEXT DEFAULT 'Building'"),
        ("apartment_number", "INTEGER DEFAULT 0"),
    ]
    for col, definition in tx_cols_to_add:
        if not col_exists(conn, "transactions", col):
            conn.execute(f"ALTER TABLE transactions ADD COLUMN {col} {definition}")
            print(f"   ✅ transactions: أُضيف عمود {col}")
        else:
            print(f"   ⏭️  transactions: العمود {col} موجود مسبقاً")

    # ربط apartment_number من resident_id إذا كان الجدول القديم يستخدم resident_id
    if col_exists(conn, "transactions", "resident_id"):
        conn.execute("""
            UPDATE transactions
            SET apartment_number = (
                SELECT apartment_number FROM residents
                WHERE residents.id = transactions.resident_id
            )
            WHERE apartment_number = 0 AND resident_id IS NOT NULL
        """)
        print("   ✅ transactions: تم ربط resident_id → apartment_number")

    # ══════════════════════════════════════════════════════════════════════
    # 4. تحديث CHECK constraint على type لقبول 'Due'
    #    SQLite لا يدعم تعديل الـ CHECK مباشرة، لكن يتجاهله عند INSERT
    #    الحل: إعادة بناء الجدول بالكامل بطريقة آمنة
    # ══════════════════════════════════════════════════════════════════════
    try:
        # نختبر إذا كان الجدول يقبل 'Due' أم لا
        conn.execute("""
            INSERT INTO transactions (apartment_number, type, amount, date, fund_type, description)
            VALUES (0, 'Due', 0, '2000-01-01', 'Building', '__test__')
        """)
        # إذا نجح، نمسح السجل التجريبي
        conn.execute("DELETE FROM transactions WHERE description='__test__'")
        print("   ✅ transactions: نوع 'Due' مقبول")
    except sqlite3.IntegrityError:
        # الـ CHECK constraint قديم — نعيد بناء الجدول
        print("   🔄 transactions: إعادة بناء الجدول لدعم نوع 'Due'...")
        conn.execute("""
            CREATE TABLE transactions_new (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                apartment_number INTEGER NOT NULL DEFAULT 0,
                type             TEXT    NOT NULL CHECK(type IN ('Collection','Expense','Due')),
                amount           REAL    NOT NULL DEFAULT 0,
                date             TEXT    NOT NULL DEFAULT '',
                fund_type        TEXT    NOT NULL DEFAULT 'Building'
                                 CHECK(fund_type IN ('Building','Compound')),
                description      TEXT    DEFAULT '',
                receipt_path     TEXT    DEFAULT ''
            )
        """)
        # نسخ البيانات القديمة
        old_cols = [r[1] for r in conn.execute("PRAGMA table_info(transactions)").fetchall()]
        common = [c for c in
                  ["id","apartment_number","type","amount","date",
                   "fund_type","description","receipt_path"]
                  if c in old_cols]
        conn.execute(f"""
            INSERT INTO transactions_new ({','.join(common)})
            SELECT {','.join(common)} FROM transactions
        """)
        conn.execute("DROP TABLE transactions")
        conn.execute("ALTER TABLE transactions_new RENAME TO transactions")
        print("   ✅ transactions: تم إعادة البناء بنجاح")

    # ══════════════════════════════════════════════════════════════════════
    # 5. جدول maintenance — التأكد من وجوده
    # ══════════════════════════════════════════════════════════════════════
    if not table_exists(conn, "maintenance"):
        conn.execute("""
            CREATE TABLE maintenance (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                description    TEXT    NOT NULL,
                status         TEXT    NOT NULL DEFAULT 'Pending',
                estimated_cost REAL    DEFAULT 0,
                actual_cost    REAL    DEFAULT 0
            )
        """)
        print("   ✅ تم إنشاء جدول maintenance")
    else:
        print("   ⏭️  جدول maintenance موجود مسبقاً")

    conn.execute("PRAGMA foreign_keys = ON")
    conn.commit()
    conn.close()

    print()
    print("🎉 تمت الترقية بنجاح! شغّل الآن:  streamlit run app.py")

if __name__ == "__main__":
    migrate()
