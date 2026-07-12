---
name: Get Accounts
description: Show all connected Finanzfluss Copilot accounts with current balances, total net worth, and account types. Use when the user asks about their accounts, balances, or total assets.
---

# Get Accounts & Balances

```bash
ffcopilot accounts --json
```

## Display

Group accounts by type:

**Cash / Checking** (`type: 02_cash`) — daily spending accounts
**Investment Depots** (`type: 01_depot`) — ETF and stock accounts
**Physical Assets** (`type: 05_material_assets`) — real-world assets

For each account show: ID, Name, Bank, Balance, Currency.

Show subtotal per group and overall net worth (sum of all non-hidden accounts).
Flag accounts with balance 0 that haven't synced recently (check `lastSyncDate` if present).
