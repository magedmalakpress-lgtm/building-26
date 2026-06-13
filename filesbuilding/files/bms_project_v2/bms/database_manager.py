"""
database_manager.py
===================
Centralized SQLite connection and schema management for the BMS.
All database interactions are routed through this module to avoid
connection overhead and keep business logic separate from the UI.
"""

import sqlite3
import os
from contextlib import contextmanager
from datetime import date

# ── Path Configuration ────────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH  = os.path.join(BASE_DIR, "database", "bms.db")


# ── Connection Factory ────────────────────────────────────────────────────────
@contextmanager
def get_connection():
    """
    Context-managed SQLite connection.
    Yields a connection with row_factory set to sqlite3.Row so columns
    can be accessed by name (e.g. row["name"]) instead of index.
    Automatically commits on success and rolls back on error.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # named-column access
    conn.execute("PRAGMA foreign_keys = ON") # enforce FK constraints
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# ── Schema Initialisation ─────────────────────────────────────────────────────
def init_db():
    """
    Create all tables if they do not already exist.
    Safe to call on every app startup (idempotent).
    """
    # Ensure the database folder exists before connecting
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)

    with get_connection() as conn:
        cursor = conn.cursor()

        # ── residents ──────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS residents (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                apartment_number INTEGER NOT NULL UNIQUE,   -- شقة رقم
                name             TEXT    NOT NULL,           -- اسم الساكن
                status           TEXT    NOT NULL            -- Owner / Tenant
                                 CHECK(status IN ('Owner', 'Tenant')),
                phone            TEXT,                       -- رقم الهاتف
                id_card_path     TEXT,                       -- مسار صورة البطاقة
                contract_path    TEXT,                       -- مسار العقد
                balance          REAL    NOT NULL DEFAULT 0  -- الرصيد (جنيه)
            )
        """)

        # ── transactions ───────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                resident_id INTEGER NOT NULL
                            REFERENCES residents(id) ON DELETE CASCADE,
                type        TEXT    NOT NULL                  -- Collection / Expense
                            CHECK(type IN ('Collection', 'Expense')),
                amount      REAL    NOT NULL,                 -- المبلغ
                date        TEXT    NOT NULL,                 -- تاريخ العملية (YYYY-MM-DD)
                description TEXT,                            -- البيان
                receipt_path TEXT                            -- مسار الإيصال
            )
        """)

        # ── maintenance ────────────────────────────────────────────────────
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS maintenance (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                description    TEXT    NOT NULL,              -- وصف البلاغ
                status         TEXT    NOT NULL DEFAULT 'Pending'
                               CHECK(status IN ('Pending', 'In-Progress', 'Completed')),
                estimated_cost REAL    DEFAULT 0,             -- التكلفة المتوقعة
                actual_cost    REAL    DEFAULT 0              -- التكلفة الفعلية
            )
        """)

        # ── seed apartments 1-24 if residents table is empty ───────────────
        cursor.execute("SELECT COUNT(*) AS cnt FROM residents")
        if cursor.fetchone()["cnt"] == 0:
            placeholders = [(i, f"شقة {i}", "Tenant", None, None, None, 0)
                            for i in range(1, 25)]
            cursor.executemany(
                """INSERT INTO residents
                   (apartment_number, name, status, phone,
                    id_card_path, contract_path, balance)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                placeholders,
            )


# ── Resident CRUD ─────────────────────────────────────────────────────────────
def get_all_residents():
    """Return all residents ordered by apartment number."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM residents ORDER BY apartment_number"
        ).fetchall()


def get_resident_by_id(resident_id: int):
    """Return a single resident row by primary key."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM residents WHERE id = ?", (resident_id,)
        ).fetchone()


def get_resident_by_apartment(apartment_number: int):
    """Return a single resident row by apartment number."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM residents WHERE apartment_number = ?",
            (apartment_number,)
        ).fetchone()


def update_resident(resident_id: int, **fields):
    """
    Update any subset of resident fields.
    Only the keyword arguments passed will be updated.
    Example:  update_resident(3, name="Ahmed", phone="01012345678")
    """
    if not fields:
        return
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values     = list(fields.values()) + [resident_id]
    with get_connection() as conn:
        conn.execute(
            f"UPDATE residents SET {set_clause} WHERE id = ?", values
        )


def update_resident_balance(resident_id: int, delta: float):
    """
    Adjust a resident's balance by *delta* (positive = credit, negative = debit).
    """
    with get_connection() as conn:
        conn.execute(
            "UPDATE residents SET balance = balance + ? WHERE id = ?",
            (delta, resident_id)
        )


# ── Transaction CRUD ──────────────────────────────────────────────────────────
def add_transaction(
    resident_id: int,
    tx_type: str,
    amount: float,
    description: str = "",
    receipt_path: str = None,
    tx_date: str = None,
) -> int:
    """
    Insert a new transaction and update the resident's balance accordingly.
    Returns the new transaction id.
    tx_type must be 'Collection' or 'Expense'.
    """
    if tx_date is None:
        tx_date = date.today().isoformat()

    with get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO transactions
               (resident_id, type, amount, date, description, receipt_path)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (resident_id, tx_type, amount, tx_date, description, receipt_path),
        )
        new_id = cursor.lastrowid

        # Update balance: Collections add money, Expenses are neutral
        # (expense transactions are building-level, not per-resident)
        if tx_type == "Collection":
            conn.execute(
                "UPDATE residents SET balance = balance + ? WHERE id = ?",
                (amount, resident_id)
            )
    return new_id


def get_transactions_by_resident(resident_id: int):
    """Return all transactions for a given resident, newest first."""
    with get_connection() as conn:
        return conn.execute(
            """SELECT * FROM transactions
               WHERE resident_id = ?
               ORDER BY date DESC, id DESC""",
            (resident_id,)
        ).fetchall()


def get_all_transactions():
    """Return all transactions joined with resident info, newest first."""
    with get_connection() as conn:
        return conn.execute(
            """SELECT t.*, r.name AS resident_name, r.apartment_number
               FROM transactions t
               JOIN residents r ON t.resident_id = r.id
               ORDER BY t.date DESC, t.id DESC"""
        ).fetchall()


# ── Maintenance CRUD ──────────────────────────────────────────────────────────
def add_maintenance(description: str, estimated_cost: float = 0.0) -> int:
    """Insert a new maintenance request. Returns the new id."""
    with get_connection() as conn:
        cursor = conn.execute(
            """INSERT INTO maintenance (description, status, estimated_cost, actual_cost)
               VALUES (?, 'Pending', ?, 0)""",
            (description, estimated_cost)
        )
        return cursor.lastrowid


def get_all_maintenance():
    """Return all maintenance records ordered by id descending."""
    with get_connection() as conn:
        return conn.execute(
            "SELECT * FROM maintenance ORDER BY id DESC"
        ).fetchall()


def update_maintenance(maintenance_id: int, **fields):
    """Update maintenance record fields."""
    if not fields:
        return
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values     = list(fields.values()) + [maintenance_id]
    with get_connection() as conn:
        conn.execute(
            f"UPDATE maintenance SET {set_clause} WHERE id = ?", values
        )


# ── Dashboard / Summary ───────────────────────────────────────────────────────
def get_financial_summary():
    """
    Return a dict with:
      - total_collected  : sum of all Collection transactions
      - total_expenses   : sum of all Expense transactions
      - net_balance      : collected − expenses
      - outstanding      : residents with balance < 0 (owed to building)
    """
    with get_connection() as conn:
        row = conn.execute(
            """SELECT
                 COALESCE(SUM(CASE WHEN type='Collection' THEN amount ELSE 0 END), 0) AS total_collected,
                 COALESCE(SUM(CASE WHEN type='Expense'    THEN amount ELSE 0 END), 0) AS total_expenses
               FROM transactions"""
        ).fetchone()

        outstanding = conn.execute(
            "SELECT COUNT(*) AS cnt FROM residents WHERE balance < 0"
        ).fetchone()["cnt"]

    return {
        "total_collected": row["total_collected"],
        "total_expenses" : row["total_expenses"],
        "net_balance"    : row["total_collected"] - row["total_expenses"],
        "outstanding"    : outstanding,
    }
