---
name: Category Breakdown
description: Show spending totals grouped by category for a specific period. Use when the user asks "where does my money go", wants to see which categories cost the most, or needs a category-level spending breakdown. Does NOT provide optimization advice (use Optimize Spending for that).
---

# Category Breakdown

Show how much was spent in each category for a given time period.

## Fetch category totals

```bash
ffcopilot budget --month 2026-06 --json
```

For multiple months:
```bash
ffcopilot budget --month 2026-06 --months 3 --json    # Apr–Jun 2026
```

The command returns each category's total and transaction count. Takes ~30 seconds (one API call per category). Excludes `ACCOUNT_TRANSFER` by default.

## Drill into a specific category

```bash
ffcopilot transactions --category RESTAURANT_CAFE_BAR --month 2026-06 --json
ffcopilot transactions --category FOOD_AND_BEVERAGES --month 2026-06 --limit 100 --json
```

## Display

Show a ranked table of expense categories:

| Category | Slug | Total | Txns |
|----------|------|-------|------|
| Rent | RENT_HOUSING_ALLOWANCE | -€430 | 1 |
| Health Insurance | HEALTH_INSURANCE | -€141 | 1 |
| Investments | SAVING_AND_INVESTING | -€1,000 | 3 |

Notes:
- Exclude `ACCOUNT_TRANSFER` from totals — these are internal movements
- `SAVING_AND_INVESTING` is real spending (savings deposits) — show separately
- If many transactions are unlabeled, flag that the breakdown may be incomplete

## Interpretation notes

- Fixed costs: Housing, Health, Transport
- Variable: Food, Dining, Shopping
- Savings: SAVING_AND_INVESTING (good to track)
- For optimization advice based on these numbers, use the **Optimize Spending** skill
