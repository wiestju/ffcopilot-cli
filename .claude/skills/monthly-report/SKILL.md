---
name: Monthly Report
description: Income vs. expenses snapshot for a specific month: total income, total expenses, net balance, savings rate, and top expenses. Use when the user wants a quick financial summary of a month, not a category breakdown (use Category Breakdown for that).
---

# Monthly Report

Fast income vs. expenses summary for one month.

## Fetch

```bash
ffcopilot report --month 2026-06 --json
```

Returns: total income, total expenses, net, savings rate, count, top 10 expenses by amount.

For comparison with prior month:
```bash
ffcopilot report --month 2026-06 --json
ffcopilot report --month 2026-05 --json
```

## Display

### Overview — June 2026
| Metric | Value |
|--------|-------|
| Income | +€X,XXX |
| Expenses | -€X,XXX |
| Net | +/- €X,XXX |
| Savings rate | XX% |

### Top Expenses (from `top_expenses` field)
List the 10 largest individual transactions with date, amount, counterpart, purpose.

### Assessment
- **Savings rate:** Good (>20%) / OK (10–20%) / Critical (<10% or negative)
- Highlight any unusually large one-time expenses
- Note: if many transactions are unlabeled or uncategorized, results may be inaccurate — suggest running the `Label Transactions` or `Audit Categories` skill first

## Note on transfers

The report automatically excludes `isInterAccountTransfer=true` transactions. Investment platform deposits (broker wire), bill-split refunds, and test transactions won't inflate expenses as long as they're properly flagged (use `ffcopilot mark-transfer`).

For category-level breakdown, use **Category Breakdown**.
For spending optimization advice, use **Optimize Spending**.
