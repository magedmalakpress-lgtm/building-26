"""
database_manager.py  —  BMS v2
================================
يتضمن auto-migration تلقائي عند الـ startup يحل مشاكل:
  - NOT NULL constraint failed: residents.name
  - no such column: fund_type
  - no such column: apartment_number
"""

import sqlite3, os
from contextlib import contextmanager
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "database", "bms.db")


# ── Connection ────────────────────────────────────────────────────────────────
@contextmanager
def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Helpers ───────────────────────────────────────────────────────────────────
def _col_exists(conn, table, col):
    cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()]
    return col in cols

def _table_exists(conn, table):
    r = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return r is not None


# ── Auto-Migration ────────────────────────────────────────────────────────────
def _auto_migrate(conn):
    """
    يُشغَّل تلقائياً داخل init_db.
    يكتشف قاعدة البيانات القديمة ويرقّيها بدون فقد أي بيانات.
    """
    conn.execute("PRAGMA foreign_keys = OFF")

    # ── 1. residents ──────────────────────────────────────────────────────
    if _table_exists(conn, "residents"):
        cols = [r[1] for r in conn.execute("PRAGMA table_info(residents)").fetchall()]

        # إذا كان الجدول قديم (يحتوي على name بدل owner_name)
        needs_rebuild = "name" in cols or "owner_name" not in cols

        if needs_rebuild:
            old_rows = conn.execute("SELECT * FROM residents").fetchall()

            conn.execute("DROP TABLE IF EXISTS residents_new")
            conn.execute("""
                CREATE TABLE residents_new (
                    apartment_number INTEGER PRIMARY KEY,
                    owner_name       TEXT NOT NULL DEFAULT '',
                    owner_phone      TEXT DEFAULT '',
                    tenant_name      TEXT DEFAULT '',
                    tenant_phone     TEXT DEFAULT '',
                    occupants_count  INTEGER DEFAULT 1,
                    id_card_path     TEXT DEFAULT '',
                    contract_path    TEXT DEFAULT ''
                )
            """)
            for row in old_rows:
                def g(c, d=""):
                    return row[c] if c in cols and row[c] is not None else d
                apt = g("apartment_number", 0)
                if not apt:
                    continue
                oname = (g("owner_name") or g("name") or f"مالك شقة {apt}").strip() or f"مالك شقة {apt}"
                conn.execute("""
                    INSERT OR REPLACE INTO residents_new
                        (apartment_number, owner_name, owner_phone,
                         tenant_name, tenant_phone, occupants_count,
                         id_card_path, contract_path)
                    VALUES (?,?,?,?,?,?,?,?)
                """, (apt, oname,
                      g("owner_phone") or g("phone") or "",
                      g("tenant_name") or "",
                      g("tenant_phone") or "",
                      int(g("occupants_count", 1) or 1),
                      g("id_card_path") or "",
                      g("contract_path") or ""))
            conn.execute("DROP TABLE residents")
            conn.execute("ALTER TABLE residents_new RENAME TO residents")

    # ── 2. transactions ───────────────────────────────────────────────────
    if _table_exists(conn, "transactions"):
        tx_cols = [r[1] for r in conn.execute("PRAGMA table_info(transactions)").fetchall()]
        needs_tx_rebuild = ("fund_type" not in tx_cols or "apartment_number" not in tx_cols)

        if needs_tx_rebuild:
            old_tx = conn.execute("SELECT * FROM transactions").fetchall()
            conn.execute("DROP TABLE IF EXISTS transactions_new")
            conn.execute("""
                CREATE TABLE transactions_new (
                    id               INTEGER PRIMARY KEY AUTOINCREMENT,
                    apartment_number INTEGER NOT NULL DEFAULT 0,
                    type             TEXT NOT NULL DEFAULT 'Collection'
                                     CHECK(type IN ('Collection','Expense','Due')),
                    amount           REAL NOT NULL DEFAULT 0,
                    date             TEXT NOT NULL DEFAULT '',
                    fund_type        TEXT NOT NULL DEFAULT 'Building'
                                     CHECK(fund_type IN ('Building','Compound')),
                    description      TEXT DEFAULT '',
                    receipt_path     TEXT DEFAULT ''
                )
            """)
            for tx in old_tx:
                def gt(c, d=""):
                    return tx[c] if c in tx_cols and tx[c] is not None else d
                apt = gt("apartment_number", 0)
                if not apt:
                    rid = gt("resident_id", 0)
                    if rid:
                        r = conn.execute(
                            "SELECT apartment_number FROM residents WHERE rowid=?", (rid,)
                        ).fetchone()
                        apt = r[0] if r else 0
                t = gt("type", "Collection")
                if t not in ("Collection", "Expense", "Due"):
                    t = "Collection"
                f = gt("fund_type", "Building")
                if f not in ("Building", "Compound"):
                    f = "Building"
                conn.execute("""
                    INSERT INTO transactions_new
                        (id, apartment_number, type, amount, date,
                         fund_type, description, receipt_path)
                    VALUES (?,?,?,?,?,?,?,?)
                """, (gt("id"), apt, t,
                      float(gt("amount", 0) or 0),
                      gt("date", "2025-01-01"), f,
                      gt("description", ""), gt("receipt_path", "")))
            conn.execute("DROP TABLE transactions")
            conn.execute("ALTER TABLE transactions_new RENAME TO transactions")

        else:
            # الجدول موجود بالشكل الصحيح — فقط تأكد من قبول 'Due'
            try:
                conn.execute("""
                    INSERT INTO transactions
                        (apartment_number,type,amount,date,fund_type,description)
                    VALUES (0,'Due',0,'2000-01-01','Building','__test__')
                """)
                conn.execute("DELETE FROM transactions WHERE description='__test__'")
            except sqlite3.IntegrityError:
                # CHECK constraint لا يقبل Due — أعد البناء
                old_tx = conn.execute("SELECT * FROM transactions").fetchall()
                conn.execute("""
                    CREATE TABLE transactions_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        apartment_number INTEGER NOT NULL DEFAULT 0,
                        type TEXT NOT NULL DEFAULT 'Collection',
                        amount REAL NOT NULL DEFAULT 0,
                        date TEXT NOT NULL DEFAULT '',
                        fund_type TEXT NOT NULL DEFAULT 'Building',
                        description TEXT DEFAULT '',
                        receipt_path TEXT DEFAULT ''
                    )
                """)
                for tx in old_tx:
                    conn.execute("""
                        INSERT INTO transactions_new
                            (id,apartment_number,type,amount,date,
                             fund_type,description,receipt_path)
                        VALUES (?,?,?,?,?,?,?,?)
                    """, (tx["id"], tx["apartment_number"],
                          tx["type"] if tx["type"] in ("Collection","Expense","Due") else "Collection",
                          tx["amount"], tx["date"],
                          tx["fund_type"] if tx["fund_type"] in ("Building","Compound") else "Building",
                          tx["description"], tx["receipt_path"]))
                conn.execute("DROP TABLE transactions")
                conn.execute("ALTER TABLE transactions_new RENAME TO transactions")

    conn.execute("PRAGMA foreign_keys = ON")


# ── init_db ───────────────────────────────────────────────────────────────────
def init_db():
    """
    يُشغَّل عند كل startup.
    1. يرقّي قاعدة البيانات القديمة تلقائياً إذا لزم.
    2. ينشئ الجداول الناقصة.
    3. يضمن وجود الـ 24 شقة.
    """
    os.makedirs(os.path.join(BASE_DIR, "database"), exist_ok=True)

    # فتح اتصال مباشر للـ migration (بدون context manager لأننا نحتاج PRAGMA foreign_keys OFF)
    raw = sqlite3.connect(DB_PATH)
    raw.row_factory = sqlite3.Row
    try:
        _auto_migrate(raw)
        raw.commit()
    finally:
        raw.close()

    # الآن أنشئ الجداول الناقصة بشكل طبيعي
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS residents (
                apartment_number INTEGER PRIMARY KEY,
                owner_name       TEXT NOT NULL DEFAULT '',
                owner_phone      TEXT DEFAULT '',
                tenant_name      TEXT DEFAULT '',
                tenant_phone     TEXT DEFAULT '',
                occupants_count  INTEGER DEFAULT 1,
                id_card_path     TEXT DEFAULT '',
                contract_path    TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS cars (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                apartment_number INTEGER NOT NULL
                                 REFERENCES residents(apartment_number)
                                 ON DELETE CASCADE,
                model            TEXT DEFAULT '',
                color            TEXT DEFAULT '',
                plate_number     TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                apartment_number INTEGER NOT NULL DEFAULT 0,
                type             TEXT NOT NULL DEFAULT 'Collection'
                                 CHECK(type IN ('Collection','Expense','Due')),
                amount           REAL NOT NULL DEFAULT 0,
                date             TEXT NOT NULL DEFAULT '',
                fund_type        TEXT NOT NULL DEFAULT 'Building'
                                 CHECK(fund_type IN ('Building','Compound')),
                description      TEXT DEFAULT '',
                receipt_path     TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS maintenance (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                description    TEXT NOT NULL,
                status         TEXT NOT NULL DEFAULT 'Pending'
                               CHECK(status IN ('Pending','In-Progress','Completed')),
                estimated_cost REAL DEFAULT 0,
                actual_cost    REAL DEFAULT 0
            )
        """)
        # ضمان وجود 24 شقة
        for i in range(1, 25):
            conn.execute("""
                INSERT OR IGNORE INTO residents (apartment_number, owner_name)
                VALUES (?, ?)
            """, (i, f"مالك شقة {i}"))


# ═══════════════════════════════════════════════════════════════════════════════
#  RESIDENTS
# ═══════════════════════════════════════════════════════════════════════════════

def get_all_apartments():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM residents ORDER BY apartment_number"
        ).fetchall()

def get_apartment(apt_no: int):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM residents WHERE apartment_number=?", (apt_no,)
        ).fetchone()

def upsert_apartment(apt_no, owner_name, owner_phone,
                     tenant_name, tenant_phone, occupants_count,
                     id_card_path="", contract_path=""):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO residents
                (apartment_number, owner_name, owner_phone,
                 tenant_name, tenant_phone, occupants_count,
                 id_card_path, contract_path)
            VALUES (?,?,?,?,?,?,?,?)
            ON CONFLICT(apartment_number) DO UPDATE SET
                owner_name      = excluded.owner_name,
                owner_phone     = excluded.owner_phone,
                tenant_name     = excluded.tenant_name,
                tenant_phone    = excluded.tenant_phone,
                occupants_count = excluded.occupants_count,
                id_card_path    = CASE WHEN excluded.id_card_path != ''
                                       THEN excluded.id_card_path
                                       ELSE residents.id_card_path END,
                contract_path   = CASE WHEN excluded.contract_path != ''
                                       THEN excluded.contract_path
                                       ELSE residents.contract_path END
        """, (apt_no, owner_name or f"مالك شقة {apt_no}",
              owner_phone or "", tenant_name or "", tenant_phone or "",
              int(occupants_count or 1), id_card_path or "", contract_path or ""))


# ═══════════════════════════════════════════════════════════════════════════════
#  CARS
# ═══════════════════════════════════════════════════════════════════════════════

def get_cars(apt_no):
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM cars WHERE apartment_number=? ORDER BY id", (apt_no,)
        ).fetchall()

def add_car(apt_no, model, color, plate_number):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO cars (apartment_number,model,color,plate_number) VALUES (?,?,?,?)",
            (apt_no, model, color, plate_number)
        )
        return cur.lastrowid

def delete_car(car_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM cars WHERE id=?", (car_id,))

def replace_cars(apt_no, cars):
    with get_connection() as conn:
        conn.execute("DELETE FROM cars WHERE apartment_number=?", (apt_no,))
        conn.executemany(
            "INSERT INTO cars (apartment_number,model,color,plate_number) VALUES (?,?,?,?)",
            [(apt_no, c["model"], c["color"], c["plate_number"]) for c in cars]
        )


# ═══════════════════════════════════════════════════════════════════════════════
#  TRANSACTIONS
# ═══════════════════════════════════════════════════════════════════════════════

def add_transaction(apt_no, tx_type, amount, fund_type,
                    description="", receipt_path="", tx_date=None):
    if tx_date is None:
        tx_date = date.today().isoformat()
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO transactions
                (apartment_number,type,amount,date,fund_type,description,receipt_path)
            VALUES (?,?,?,?,?,?,?)
        """, (apt_no, tx_type, amount, tx_date, fund_type, description, receipt_path))
        return cur.lastrowid

def get_transactions_by_apartment(apt_no):
    with get_connection() as conn:
        return conn.execute("""
            SELECT * FROM transactions
            WHERE apartment_number=?
            ORDER BY date DESC, id DESC
        """, (apt_no,)).fetchall()

def get_all_transactions():
    with get_connection() as conn:
        return conn.execute("""
            SELECT t.*, r.owner_name
            FROM transactions t
            JOIN residents r ON t.apartment_number = r.apartment_number
            ORDER BY t.date DESC, t.id DESC
        """).fetchall()

def get_apartment_balance(apt_no):
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT fund_type,
                   COALESCE(SUM(CASE WHEN type='Collection' THEN amount ELSE 0 END),0) AS collected,
                   COALESCE(SUM(CASE WHEN type='Due'        THEN amount ELSE 0 END),0) AS dues,
                   COALESCE(SUM(CASE WHEN type='Expense'    THEN amount ELSE 0 END),0) AS expenses
            FROM transactions
            WHERE apartment_number=?
            GROUP BY fund_type
        """, (apt_no,)).fetchall()
    result = {
        "Building": {"collected":0,"dues":0,"expenses":0,"net":0},
        "Compound": {"collected":0,"dues":0,"expenses":0,"net":0},
    }
    for r in rows:
        ft = r["fund_type"]
        if ft in result:
            result[ft]["collected"] = r["collected"]
            result[ft]["dues"]      = r["dues"]
            result[ft]["expenses"]  = r["expenses"]
    for ft in result:
        result[ft]["net"] = result[ft]["collected"] - result[ft]["dues"]
    return result

def generate_annual_dues(amount, year, fund_type="Compound"):
    apts = get_all_apartments()
    tx_date = f"{year}-01-01"
    desc    = f"اشتراك سنوي {year}"
    with get_connection() as conn:
        conn.executemany("""
            INSERT INTO transactions
                (apartment_number,type,amount,date,fund_type,description,receipt_path)
            VALUES (?,?,?,?,?,?,?)
        """, [(a["apartment_number"],"Due",amount,tx_date,fund_type,desc,"")
              for a in apts])
    return len(apts)

def get_financial_summary():
    """يشمل المصاريف العامة من جدول general_expenses."""
    _ensure_expenses_table()
    with get_connection() as conn:
        row = conn.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN type='Collection' AND fund_type='Building' THEN amount END),0) AS b_collected,
                COALESCE(SUM(CASE WHEN type='Due'        AND fund_type='Building' THEN amount END),0) AS b_dues,
                COALESCE(SUM(CASE WHEN type='Collection' AND fund_type='Compound' THEN amount END),0) AS c_collected,
                COALESCE(SUM(CASE WHEN type='Due'        AND fund_type='Compound' THEN amount END),0) AS c_dues
            FROM transactions
        """).fetchone()
        exp = conn.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN fund_type='Building' THEN amount END),0) AS b_exp,
                COALESCE(SUM(CASE WHEN fund_type='Compound' THEN amount END),0) AS c_exp
            FROM general_expenses
        """).fetchone()
        out = conn.execute("""
            SELECT COUNT(DISTINCT apartment_number) AS cnt
            FROM transactions
            GROUP BY apartment_number
            HAVING SUM(CASE WHEN type='Collection' THEN amount ELSE 0 END)
                 < SUM(CASE WHEN type='Due'        THEN amount ELSE 0 END)
        """).fetchone()
    return {
        "building": {"collected":row["b_collected"],"dues":row["b_dues"],
                     "expenses":exp["b_exp"],
                     "net":row["b_collected"]-row["b_dues"]-exp["b_exp"]},
        "compound": {"collected":row["c_collected"],"dues":row["c_dues"],
                     "expenses":exp["c_exp"],
                     "net":row["c_collected"]-row["c_dues"]-exp["c_exp"]},
        "outstanding": out["cnt"] if out else 0,
    }


# ═══════════════════════════════════════════════════════════════════════════════
#  MAINTENANCE
# ═══════════════════════════════════════════════════════════════════════════════

def add_maintenance(description, estimated_cost=0.0):
    with get_connection() as conn:
        cur = conn.execute(
            "INSERT INTO maintenance (description,estimated_cost) VALUES (?,?)",
            (description, estimated_cost)
        )
        return cur.lastrowid

def get_all_maintenance():
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM maintenance ORDER BY id DESC"
        ).fetchall()

def update_maintenance(mid, **fields):
    if not fields:
        return
    clause = ", ".join(f"{k}=?" for k in fields)
    with get_connection() as conn:
        conn.execute(
            f"UPDATE maintenance SET {clause} WHERE id=?",
            [*fields.values(), mid]
        )


# ═══════════════════════════════════════════════════════════════════════════════
#  GENERAL EXPENSES (مصاريف عامة للعمارة — غير مرتبطة بشقة)
# ═══════════════════════════════════════════════════════════════════════════════

def _ensure_expenses_table():
    """ينشئ جدول المصاريف العامة إذا لم يكن موجوداً."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS general_expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                fund_type   TEXT NOT NULL DEFAULT 'Building'
                            CHECK(fund_type IN ('Building','Compound')),
                amount      REAL NOT NULL DEFAULT 0,
                date        TEXT NOT NULL DEFAULT '',
                description TEXT DEFAULT '',
                receipt_path TEXT DEFAULT ''
            )
        """)

def add_general_expense(fund_type, amount, description="",
                        receipt_path="", exp_date=None):
    """إضافة مصروف عام للعمارة أو الكمبوند."""
    _ensure_expenses_table()
    if exp_date is None:
        exp_date = date.today().isoformat()
    with get_connection() as conn:
        cur = conn.execute("""
            INSERT INTO general_expenses
                (fund_type, amount, date, description, receipt_path)
            VALUES (?,?,?,?,?)
        """, (fund_type, amount, exp_date, description, receipt_path))
        return cur.lastrowid

def get_general_expenses(fund_type=None, limit=None):
    """استرجاع المصاريف العامة."""
    _ensure_expenses_table()
    q = "SELECT * FROM general_expenses"
    p = []
    if fund_type:
        q += " WHERE fund_type=?"; p.append(fund_type)
    q += " ORDER BY date DESC, id DESC"
    if limit:
        q += f" LIMIT {int(limit)}"
    with get_connection() as conn:
        return conn.execute(q, p).fetchall()
