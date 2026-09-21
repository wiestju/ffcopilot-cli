"""Local SQLite cache for transactions.

ffcopilot sync downloads every transaction per category and stores it here.
Subsequent budget/report commands can then query this DB instead of the API,
making them ~30x faster.
"""

import sqlite3
from datetime import UTC, datetime

from ffcopilot.cache import DB_FILE

_SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id              INTEGER PRIMARY KEY,
    account_id      INTEGER,
    type            TEXT,
    amount          REAL NOT NULL,
    booking_date    TEXT NOT NULL,
    purpose         TEXT,
    counterpart_name        TEXT,
    counterpart_account     TEXT,
    is_transfer     INTEGER NOT NULL DEFAULT 0,
    category_slug   TEXT,
    synced_at       TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_booking_date ON transactions (booking_date);
CREATE INDEX IF NOT EXISTS idx_category     ON transactions (category_slug);

CREATE TABLE IF NOT EXISTS sync_meta (
    key     TEXT PRIMARY KEY,
    value   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    slug        TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    parent_slug TEXT
);
"""


def _conn() -> sqlite3.Connection:
    DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE))
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA)
    return conn


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def upsert_transactions(transactions: list[dict], category_slug: str | None) -> None:
    now = datetime.now(UTC).isoformat()
    with _conn() as conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO transactions
                (id, account_id, type, amount, booking_date, purpose,
                 counterpart_name, counterpart_account, is_transfer,
                 category_slug, synced_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            """,
            [
                (
                    tx["id"],
                    tx.get("accountId"),
                    tx.get("type"),
                    tx["amount"],
                    tx["bookingDate"],
                    tx.get("purpose"),
                    tx.get("counterpartName"),
                    tx.get("counterpartAccountNumber"),
                    1 if tx.get("isInterAccountTransfer") else 0,
                    category_slug,
                    now,
                )
                for tx in transactions
            ],
        )


def save_categories(categories: list[dict]) -> None:
    """Persist all categories so offline mode can show human-readable names."""
    with _conn() as conn:
        conn.executemany(
            "INSERT OR REPLACE INTO categories (slug, name, parent_slug) VALUES (?,?,?)",
            [(c["slug"], c["name"], c.get("parentSlug")) for c in categories],
        )


def set_meta(key: str, value: str) -> None:
    with _conn() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO sync_meta (key, value) VALUES (?, ?)", (key, value)
        )


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------

def get_meta(key: str) -> str | None:
    conn = _conn()
    row = conn.execute("SELECT value FROM sync_meta WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else None


def last_sync() -> str | None:
    return get_meta("last_sync")


def get_invested_cost_basis(account_id: int) -> float | None:
    """Net cost basis (buys minus sells) for a depot's cash sub-account.

    The Finanzfluss `/accounts` endpoint never populates `balance` for
    `01_depot` accounts — securities trades are booked as cash-flow
    transactions on the depot's linked cash account (its `contraAccountId`),
    not on the depot account itself, and no endpoint we could find exposes
    live market values. This nets every transaction there whose purpose
    matches a known broker trade pattern ("description: <security>" for
    Scalable Capital, "type: buy/sell" for Bitvavo-style crypto), giving how
    much of your own money is still invested — not the current market value.

    Returns None if there's no local transaction history for this account
    (run `ffcopilot sync` first), so callers can distinguish "0 invested"
    from "unknown".
    """
    conn = _conn()
    has_data = conn.execute(
        "SELECT 1 FROM transactions WHERE account_id = ? LIMIT 1", (account_id,)
    ).fetchone()
    if not has_data:
        conn.close()
        return None
    row = conn.execute(
        """
        SELECT COALESCE(SUM(amount), 0) AS total FROM transactions
        WHERE account_id = ?
          AND (purpose LIKE 'description:%' OR purpose LIKE 'type: buy%' OR purpose LIKE 'type: sell%')
        """,
        (account_id,),
    ).fetchone()
    conn.close()
    return round(-row["total"], 2)


def get_category_names() -> dict[str, str]:
    """Return slug→name mapping from the local DB (populated by sync)."""
    conn = _conn()
    rows = conn.execute("SELECT slug, name FROM categories").fetchall()
    conn.close()
    return {r["slug"]: r["name"] for r in rows}


def transaction_count() -> int:
    conn = _conn()
    row = conn.execute("SELECT COUNT(*) AS n FROM transactions").fetchone()
    conn.close()
    return row["n"]


def query_report(min_date: str, max_date: str) -> dict:
    """Compute income/expense totals from local DB for a date range."""
    conn = _conn()
    rows = conn.execute(
        """
        SELECT amount FROM transactions
        WHERE booking_date BETWEEN ? AND ?
          AND is_transfer = 0
        """,
        (min_date, max_date),
    ).fetchall()
    conn.close()

    income = sum(r["amount"] for r in rows if r["amount"] > 0)
    expenses = sum(r["amount"] for r in rows if r["amount"] < 0)
    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "net": round(income + expenses, 2),
        "transaction_count": len(rows),
    }


def query_top_expenses(min_date: str, max_date: str, limit: int = 10) -> list[dict]:
    """Top N expenses (most negative) from local DB for a date range."""
    conn = _conn()
    rows = conn.execute(
        """
        SELECT id, booking_date, amount, counterpart_name, purpose
        FROM transactions
        WHERE booking_date BETWEEN ? AND ?
          AND is_transfer = 0
          AND amount < 0
        ORDER BY amount ASC
        LIMIT ?
        """,
        (min_date, max_date, limit),
    ).fetchall()
    conn.close()
    return [
        {
            "id": r["id"],
            "bookingDate": r["booking_date"],
            "amount": r["amount"],
            "counterpartName": r["counterpart_name"],
            "purpose": r["purpose"],
        }
        for r in rows
    ]


def query_budget(min_date: str, max_date: str) -> list[dict]:
    """Category-level totals from local DB, sorted by total ascending."""
    conn = _conn()
    rows = conn.execute(
        """
        SELECT category_slug, SUM(amount) AS total, COUNT(*) AS cnt
        FROM transactions
        WHERE booking_date BETWEEN ? AND ?
          AND is_transfer = 0
          AND category_slug IS NOT NULL
          AND category_slug != 'ACCOUNT_TRANSFER'
        GROUP BY category_slug
        ORDER BY total ASC
        """,
        (min_date, max_date),
    ).fetchall()
    conn.close()
    return [
        {"slug": r["category_slug"], "total": round(r["total"], 2), "count": r["cnt"]}
        for r in rows
        if r["total"] != 0
    ]
