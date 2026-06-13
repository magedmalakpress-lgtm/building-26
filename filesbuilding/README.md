# 🏢 نظام إدارة العقار — Building Management System

A Streamlit-based BMS for a residential building with 24 apartments.
Supports Arabic (RTL) layout and runs on SQLite.

---

## 📁 Project Structure

```
bms/
├── app.py                  # Entry point — page config + sidebar navigation
├── database_manager.py     # All SQLite logic (connection, schema, CRUD)
├── utils.py                # Helpers: RTL CSS, file upload, formatting
├── requirements.txt
│
├── modules/                # One file per page
│   ├── __init__.py
│   ├── dashboard.py        # 📊 KPI overview + apartment grid
│   ├── residents.py        # 🏠 Resident details + document upload
│   ├── transactions.py     # 💰 Record & browse financial transactions
│   └── maintenance.py      # 🔧 Maintenance requests & status tracking
│
├── database/
│   └── bms.db              # SQLite file (auto-created on first run)
│
└── uploads/
    ├── id_cards/           # Resident ID card images/PDFs
    ├── contracts/          # Rental contract files
    └── receipts/           # Transaction receipt attachments
```

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the app
streamlit run app.py
```

The database and all upload directories are created automatically on first run.

---

## 🗄️ Database Schema

### `residents`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | Auto-increment |
| apartment_number | INTEGER UNIQUE | 1–24 |
| name | TEXT | Resident full name |
| status | TEXT | `Owner` or `Tenant` |
| phone | TEXT | |
| id_card_path | TEXT | Relative path to uploaded file |
| contract_path | TEXT | Relative path to uploaded file |
| balance | REAL | Running balance (EGP) |

### `transactions`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| resident_id | INTEGER FK | → residents.id |
| type | TEXT | `Collection` or `Expense` |
| amount | REAL | |
| date | TEXT | ISO `YYYY-MM-DD` |
| description | TEXT | |
| receipt_path | TEXT | Optional attached receipt |

### `maintenance`
| Column | Type | Notes |
|---|---|---|
| id | INTEGER PK | |
| description | TEXT | Problem description |
| status | TEXT | `Pending` / `In-Progress` / `Completed` |
| estimated_cost | REAL | |
| actual_cost | REAL | |

---

## 📌 Design Decisions

- **RTL first**: CSS injected globally via `utils.inject_rtl_css()`.
- **Lazy page routing**: each module is imported only when selected, keeping startup fast.
- **Context-managed DB connections**: `get_connection()` auto-commits/rolls back.
- **Auto-seeded apartments**: on first run, apartments 1–24 are created with placeholder names so the grid is never empty.
