# ffcopilot-cli

[![CI](https://github.com/wiestju/ffcopilot-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/wiestju/ffcopilot-cli/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230)](https://github.com/astral-sh/ruff)

Unofficial Python CLI and AI agent skills for [Finanzfluss Copilot](https://app.finanzfluss.de/copilot) — the free German personal finance dashboard.

> **Disclaimer:** This is an unofficial, community-built tool. It uses Finanzfluss Copilot's internal API, which is not publicly documented and may change without notice. Use at your own risk and only with your own account.

---

## What this is

Finanzfluss Copilot aggregates all your bank accounts, depots, and investments in one place. This project wraps their API so you — and AI agents — can:

- Query accounts and balances
- Fetch and filter transactions
- Label transactions by category in bulk
- Detect inter-account transfers and exclude them from budget statistics
- Analyze spending by category with offline support
- Detect subscriptions and recurring charges
- Optimize your savings rate

The project is built **AI-first**: the core value is the `.claude/skills/` directory, which lets Claude Code and compatible AI agents call your financial data directly without any separate API key or MCP server.

---

## Setup

**Requirements:** Python 3.11+, a Finanzfluss Copilot account (free at finanzfluss.de)

```bash
git clone https://github.com/wiestju/ffcopilot-cli
cd ffcopilot-cli
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -e ".[dev]"
```

Create `.env` from the template:

```bash
cp .env.example .env
```

Fill in your credentials:

```env
FF_EMAIL=your@email.com
FF_PASSWORD=yourpassword
```

---

## CLI commands

```bash
ffcopilot --version                          # Show version

ffcopilot accounts                           # List accounts and balances
ffcopilot accounts --json                    # JSON output

ffcopilot transactions                       # Recent transactions
ffcopilot transactions --month 2026-06       # Filter by month
ffcopilot transactions --income              # Only positive amounts
ffcopilot transactions --expenses            # Only negative amounts
ffcopilot transactions --search "EDEKA"      # Search counterpart/purpose
ffcopilot transactions --category SALARY     # Filter by category slug
ffcopilot transactions --no-transfers        # Exclude inter-account transfers

ffcopilot transaction 4388454414             # Full details for one transaction

ffcopilot unlabeled                          # Transactions with no category

ffcopilot categories                         # List all categories with slugs
ffcopilot categories --json

ffcopilot label 123456 789012 --category FOOD_AND_GROCERIES   # Assign category

ffcopilot mark-transfer 123456 789012        # Flag as inter-account transfer
ffcopilot mark-transfer 123456 --undo        # Remove the flag

ffcopilot report                             # Current month income vs. expenses
ffcopilot report --month 2026-06             # Specific month
ffcopilot report --offline                   # Use local DB (needs sync first)

ffcopilot budget                             # Category breakdown (current month)
ffcopilot budget --month 2026-06             # Specific month
ffcopilot budget --months 3                  # Rolling 3-month breakdown
ffcopilot budget --offline                   # Use local DB (needs sync first)

ffcopilot sync                               # Sync last 3 months into local DB
ffcopilot sync --month 2026-06              # Sync specific month
ffcopilot sync --months 6                   # Sync last 6 months

ffcopilot status                             # Token state, DB sync info, balances
```

### Offline mode

`sync` downloads all transactions into a local SQLite database at `~/.ffcopilot/data.db`. After syncing, add `--offline` to `report` or `budget` for instant results (~500ms vs ~30s for API calls):

```bash
ffcopilot sync --months 3
ffcopilot report --offline
ffcopilot budget --offline
```

### Inter-account transfer flag

Finanzfluss has a separate `isInterAccountTransfer` toggle (distinct from the `ACCOUNT_TRANSFER` category) that excludes transactions from all budget statistics entirely. Use `mark-transfer` for:

- Investment platform wire transfers (e.g. deposit to a brokerage app)
- PayPal double-bookings (PayPal charge + same-amount bank debit)
- Bill-split refunds from friends

```bash
ffcopilot mark-transfer 4388454414 4388454415
```

---

## Token caching

Login tokens are cached in `~/.ffcopilot/tokens.json` for 55 minutes. On expiry, the refresh token is used automatically (valid 30 days). A full re-login only happens if both expire. Check token state with `ffcopilot status`.

---

## AI Skills (Claude Code / agentskills.io)

The `.claude/skills/` directory contains skill definitions that any compatible AI agent can use. When you open this project in Claude Code, the agent gains direct access to your financial data.

### Available skills

| Skill | What it does |
| --- | --- |
| `get-accounts` | List all accounts and balances grouped by type |
| `get-transactions` | Fetch transactions with flexible filters (date, category, amount, text) |
| `label-transactions` | AI suggests categories, you confirm, bulk apply by transaction ID |
| `audit-categories` | Find miscategorized transactions and suggest corrections |
| `analyze-budget` | Spending breakdown by category with optimization flags |
| `detect-subscriptions` | Find recurring charges and flag forgotten subscriptions |
| `detect-account-transfers` | Identify inter-account transfers and PayPal double-bookings |
| `monthly-report` | Full monthly overview: income, expenses, savings rate, top expenses |
| `income-analysis` | Income sources, stability, and month-over-month trends |
| `fix-income-categories` | Correct income subcategory assignments (SALARY, FREELANCE, etc.) |
| `optimize-spending` | Necessity rating per category (1–10), savings potentials, 50/30/20 analysis |

### How it works

Skills follow the [agentskills.io](https://agentskills.io) format. The agent loads only the skill name and description at startup. When a skill is relevant, it reads the full `SKILL.md` and executes CLI commands against the live API using your `.env` credentials.

No Anthropic API key needed for the agent skills — the AI agent calling them IS the intelligence layer.

---

## Project structure

```text
ffcopilot-cli/
├── src/ffcopilot/
│   ├── api/
│   │   ├── auth.py          # Login, token refresh, token cache integration
│   │   ├── client.py        # httpx client for v1/v3/v4/v5 API + retry logic
│   │   ├── accounts.py      # Account listing
│   │   ├── transactions.py  # Fetch, filter, bulk label, mark-transfer
│   │   └── categories.py    # Category listing
│   ├── cli/
│   │   └── main.py          # Typer CLI — all 9 commands
│   ├── cache.py             # Token caching (~/.ffcopilot/tokens.json)
│   ├── db.py                # SQLite local cache (~/.ffcopilot/data.db)
│   └── config.py            # Pydantic settings from .env
├── .claude/skills/          # 11 AI agent skills (agentskills.io format)
├── tests/
│   ├── test_auth.py         # [integration] Auth + token refresh
│   ├── test_accounts.py     # [integration] Account API
│   ├── test_bookings.py     # [integration] Transactions API
│   ├── test_categories.py   # [integration] Categories API
│   ├── test_cache.py        # [unit] Token cache logic
│   ├── test_db.py           # [unit] SQLite DB functions
│   └── test_cli.py          # [unit] CLI commands (mocked)
├── .env.example
└── pyproject.toml
```

---

## API notes

The Finanzfluss Copilot backend runs at `https://hippoverse.finanzfluss.de`. All requests require two auth headers simultaneously:

```http
Authorization: Bearer {ffAccessToken}
WAPI-Authorization: Bearer {wapiAccessToken}
```

Key endpoints used:

| Endpoint | Purpose |
| --- | --- |
| `POST /api/v3/auth/login` | Email/password authentication |
| `POST /api/v2/auth/refreshAuth` | Token refresh |
| `GET /api/v1/accounts` | Account list with balances |
| `GET /api/v5/transactions` | Transaction list with filters |
| `GET /api/v3/categories` | Category definitions |
| `PUT /api/v4/transactions/bulkUpdate` | Bulk category assignment + transfer flag |

---

## Running tests

```bash
# Unit tests only (no API calls, no .env needed)
pytest tests/ -m "not integration" -v

# All tests including live API (requires .env with valid credentials)
pytest tests/ -v

# Integration tests only
pytest tests/ -m integration -v
```

---

## License

MIT. Not affiliated with Finanzfluss GmbH.
