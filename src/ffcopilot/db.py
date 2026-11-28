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


# Root categories that are not consumption. Everything under INCOME counts as
# income, everything under SAVING_AND_INVESTING is money put aside.
INCOME_ROOT = "INCOME"
SAVING_ROOT = "SAVING_AND_INVESTING"
_UNCATEGORIZED = {None, "UNKNOWN"}


def classify(slug: str | None, parents: dict[str, str | None]) -> str:
    """Return "income", "saving", "expense" or "unknown" for a category slug."""
    if slug is None or slug in _UNCATEGORIZED or slug not in parents:
        return "unknown"  # not synced yet: caller falls back to the sign
    root: str = slug
    seen: set[str] = set()
    while (parent := parents.get(root)) and root not in seen:
        seen.add(root)
        root = parent
    if root == INCOME_ROOT:
        return "income"
    if root == SAVING_ROOT:
        return "saving"
    return "expense"


def summarize(rows: list[tuple[float, str | None]], parents: dict[str, str | None]) -> dict:
    """Split (amount, category_slug) rows into income, expenses and savings.

    Expenses are netted per category, so a refund or a friend paying back
    their share lowers spending instead of showing up as income.
    Uncategorized rows fall back to their sign.
    """
    income = expenses = saved = 0.0
    for amount, slug in rows:
        kind = classify(slug, parents)
        if kind == "unknown":
            kind = "income" if amount > 0 else "expense"
        if kind == "income":
            income += amount
        elif kind == "saving":
            saved += amount
        else:
            expenses += amount
    left = income + expenses
    return {
        "income": round(income, 2),
        "expenses": round(expenses, 2),
        "net": round(left, 2),
        "saved": round(-saved, 2),
        "cash_flow": round(left + saved, 2),
        "savings_rate": round(left / income * 100, 1) if income > 0 else None,
        "transaction_count": len(rows),
    }


def get_category_parents() -> dict[str, str | None]:
    conn = _conn()
    rows = conn.execute("SELECT slug, parent_slug FROM categories").fetchall()
    conn.close()
    return {r["slug"]: r["parent_slug"] for r in rows}


def query_report(min_date: str, max_date: str) -> dict:
    """Compute income/expense/saving totals from local DB for a date range."""
    conn = _conn()
    rows = conn.execute(
        """
        SELECT amount, category_slug FROM transactions
        WHERE booking_date BETWEEN ? AND ?
          AND is_transfer = 0
        """,
        (min_date, max_date),
    ).fetchall()
    conn.close()
    return summarize([(r["amount"], r["category_slug"]) for r in rows], get_category_parents())


def query_top_expenses(min_date: str, max_date: str, limit: int = 10) -> list[dict]:
    """Top N expenses (most negative) from local DB for a date range."""
    conn = _conn()
    rows = conn.execute(
        """
        SELECT t.id, t.booking_date, t.amount, t.counterpart_name, t.purpose
        FROM transactions t
        LEFT JOIN categories c ON c.slug = t.category_slug
        LEFT JOIN categories p ON p.slug = c.parent_slug
        WHERE t.booking_date BETWEEN ? AND ?
          AND t.is_transfer = 0
          AND t.amount < 0
          AND COALESCE(p.slug, c.slug, '') NOT IN ('SAVING_AND_INVESTING', 'INCOME')
        ORDER BY t.amount ASC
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
