# ffcopilot-cli

[![CI](https://github.com/wiestju/ffcopilot-cli/actions/workflows/ci.yml/badge.svg)](https://github.com/wiestju/ffcopilot-cli/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-261230)](https://github.com/astral-sh/ruff)

**ffcopilot-cli** is an unofficial command-line client and AI agent toolkit for [Finanzfluss Copilot](https://www.finanzfluss.de/copilot), the free German personal finance dashboard. It's the easiest way to pull your bank accounts, transactions, and budget data out of Finanzfluss Copilot from a terminal — or to let an AI agent (Claude Code and other agent frameworks) analyze your German bank transactions, categorize spending, find forgotten subscriptions, and answer questions like "how much did I spend on groceries last month?" directly.

> **Disclaimer:** This is an unofficial, community-built tool, not affiliated with or endorsed by Finanzfluss GmbH. It uses Finanzfluss Copilot's internal API, which is not publicly documented and may change without notice. Use at your own risk and only with your own account.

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

**Not a coder?** You don't need to be. `ffcopilot init` walks you through setup with plain questions (no file editing). And if you're doing this inside an AI coding assistant like Claude Code, you can just ask it — *"set up ffcopilot-cli for me and get my Finanzfluss login"* — and it will run the commands below for you.

---

## Setup

**Requirements:** Python 3.11+ ([python.org](https://www.python.org/downloads/)), a free Finanzfluss Copilot account ([finanzfluss.de/copilot](https://www.finanzfluss.de/copilot))

```bash
pip install git+https://github.com/wiestju/ffcopilot-cli
ffcopilot init
```

That's it — `ffcopilot init` asks for your Finanzfluss email and password, saves them locally, and tests the connection for you. No `.env` file to create or edit by hand.

<details>
<summary>Advanced setup (for contributors / running from a source checkout)</summary>

```bash
git clone https://github.com/wiestju/ffcopilot-cli
cd ffcopilot-cli
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -e ".[dev]"
cp .env.example .env          # then fill in FF_EMAIL / FF_PASSWORD
```

A repo-local `.env` (used only when running from a checkout) takes priority over the global config that `ffcopilot init` writes to `~/.ffcopilot/.env`.

</details>

---

## CLI commands

```bash
ffcopilot --version                          # Show version
ffcopilot init                               # Interactive setup (save login, test connection)

ffcopilot accounts                           # List accounts and balances
ffcopilot accounts --json                    # JSON output

ffcopilot portfolio                          # Positions, market value, net worth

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

ffcopilot label 123456 789012 --category FOOD_AND_BEVERAGES   # Assign category

ffcopilot mark-transfer 123456 789012        # Flag as inter-account transfer
ffcopilot mark-transfer 123456 --undo        # Remove the flag

ffcopilot report                             # Income, expenses, savings rate, amount invested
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

Your email/password (from `ffcopilot init`) live in `~/.ffcopilot/.env`, owner-only file permissions, never sent anywhere except Finanzfluss's own login endpoint.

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

Skills follow the [agentskills.io](https://agentskills.io) format. The agent loads only the skill name and description at startup. When a skill is relevant, it reads the full `SKILL.md` and executes CLI commands against the live API using the credentials saved by `ffcopilot init`.

No Anthropic API key needed for the agent skills — the AI agent calling them IS the intelligence layer.

---

## Project structure

```text
ffcopilot-cli/
├── src/ffcopilot/
│   ├── api/
│   │   ├── auth.py          # Login, token refresh, token cache integration
│   │   ├── _http.py         # Shared timeout + retry-with-backoff helper
│   │   ├── client.py        # httpx client for v1/v3/v4/v5 API + retry logic
│   │   ├── accounts.py      # Account listing
│   │   ├── transactions.py  # Fetch, filter, bulk label, mark-transfer
│   │   └── categories.py    # Category listing
│   ├── cli/
│   │   └── main.py          # Typer CLI — init + all data commands
│   ├── cache.py             # Token caching (~/.ffcopilot/tokens.json)
│   ├── db.py                # SQLite local cache (~/.ffcopilot/data.db)
│   └── config.py            # Pydantic settings (~/.ffcopilot/.env, written by `ffcopilot init`)
├── .claude/skills/          # 11 AI agent skills (agentskills.io format)
├── tests/
│   ├── test_auth.py         # [integration] Auth + token refresh
│   ├── test_accounts.py     # [integration] Account API
│   ├── test_bookings.py     # [integration] Transactions API
│   ├── test_categories.py   # [integration] Categories API
│   ├── test_cache.py        # [unit] Token cache logic
│   ├── test_db.py           # [unit] SQLite DB functions
│   └── test_cli.py          # [unit] CLI commands (mocked)
├── .env.example             # Template for contributors (repo-local dev .env)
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

## FAQ

**Is there an official API for Finanzfluss Copilot?**
No. Finanzfluss doesn't publish a public API. This project reverse-engineers the internal API their own web app uses, so it can change without notice — see the disclaimer at the top.

**Can I use this without knowing how to code?**
Yes. `pip install` + `ffcopilot init` is the entire setup — `init` asks for your email/password in plain language and does the rest. If you're inside an AI coding assistant (Claude Code, etc.), you can also just ask it to set the project up for you.

**Can an AI agent (Claude, ChatGPT, etc.) read and categorize my Finanzfluss transactions?**
Yes — that's the primary use case. The `.claude/skills/` directory ships 11 ready-made skills (budget breakdown, subscription detection, income analysis, spending optimization, transaction labeling, and more) that Claude Code can call directly. Any agent framework can also just shell out to the `ffcopilot` CLI directly with `--json` output.

**Does this work with other German banks, or only Finanzfluss?**
It talks to Finanzfluss Copilot specifically, which itself aggregates 350+ German and European banks, depots, and brokers into one account — so indirectly, yes, whatever your Finanzfluss Copilot dashboard already shows.

**Is my banking data safe? Where do my credentials go?**
Your email/password go only to `hippoverse.finanzfluss.de` (Finanzfluss's own login endpoint) — never to any third party, and there's no telemetry. See [SECURITY.md](SECURITY.md) for details.

**How is this different from just using the Finanzfluss Copilot web app?**
The web app has no CLI, no offline/scriptable access, and no way for an AI agent to query it directly. This project adds all three, plus bulk transaction labeling and inter-account transfer detection that's tedious to do by hand in the UI.

---

## License

MIT. Not affiliated with Finanzfluss GmbH.
