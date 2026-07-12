---
name: Get Transactions
description: Fetch and display Finanzfluss Copilot transactions. Use when the user asks about their spending, recent transactions, wants to filter by date, category, counterpart, or inspect a specific transaction.
---

# Get Transactions

Fetch transactions using the CLI. All commands support `--json` for machine-readable output.

## Fetch recent transactions

```bash
ffcopilot transactions --limit 50
ffcopilot transactions --limit 200 --json
```

## Filter by date range

```bash
ffcopilot transactions --from 2026-06-01 --to 2026-06-30
ffcopilot transactions --month 2026-06 --limit 200 --json
```

## Filter by type

```bash
ffcopilot transactions --income --month 2026-06 --limit 200 --json    # positive only
ffcopilot transactions --expenses --month 2026-06 --limit 200 --json  # negative only
ffcopilot transactions --no-transfers --month 2026-06                  # exclude inter-account
ffcopilot transactions --unlabeled                                      # uncategorized only
```

## Filter by category

```bash
ffcopilot transactions --category SALARY --month 2026-06 --json
ffcopilot transactions --category INCOME --from 2026-01-01 --to 2026-06-30 --json
```

## Search by counterpart / purpose

```bash
ffcopilot transactions --search "Bosch" --json
ffcopilot transactions --search "Klarna" --month 2026-06 --json
```

## Inspect a single transaction (full detail)

```bash
ffcopilot transaction 4342067761 --json
```

Returns all fields: `id`, `bookingDate`, `amount`, `type`, `counterpartName`, `purpose`, `counterpartAccountNumber`, `isInterAccountTransfer`, `dataSource`, etc.

## Available filter options

| Option | Example | Description |
|--------|---------|-------------|
| `--from` | `2026-01-01` | Start date |
| `--to` | `2026-06-30` | End date |
| `--month` | `2026-06` | Shortcut for full month |
| `--category` | `SALARY` | Category slug filter |
| `--search` | `EDEKA` | Text search in counterpart/purpose |
| `--limit` | `200` | Max transactions to fetch (default: 50) |
| `--income` | — | Only positive amounts |
| `--expenses` | — | Only negative amounts |
| `--unlabeled` | — | Only uncategorized transactions |
| `--no-transfers` | — | Exclude inter-account transfers |
| `--json` | — | Machine-readable JSON output |

## Reading transaction data

When analyzing transactions, always inspect these fields for every transaction:
- `counterpartName` — sender/recipient name
- `purpose` — payment reference (most informative)
- `counterpartAccountNumber` — IBAN or email, reveals the true counterpart
- `type` — `deposit` or `withdrawal`
- `amount` — positive = income, negative = expense

The API does **not** return the current category slug in the transaction list response. Use `ffcopilot categories --json` to see all category slugs.
