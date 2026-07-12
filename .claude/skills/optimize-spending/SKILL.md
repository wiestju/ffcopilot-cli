---
name: Optimize Spending
description: Rate each expense category by necessity (1-10) and give concrete savings recommendations to improve the savings rate. Use when the user wants to optimize spending, cut costs, reduce waste, or improve savings rate. Requires category data — run Category Breakdown first if not yet fetched.
---

# Spending Optimizer — Improve Savings Rate

Checks every expense category, rates necessity, flags waste, and gives actionable savings targets.

## Step 1 — Fetch summary and category breakdown (last 3 months)

```bash
ffcopilot report --month 2026-06 --json
ffcopilot budget --month 2026-06 --months 3 --json
```

The `budget` command takes ~30s but returns per-category totals. Adjust `--month` to the latest complete month.

## Step 2 — Drill into high-spend categories

```bash
ffcopilot transactions --category RESTAURANT_CAFE_BAR --month 2026-06 --limit 100 --json
ffcopilot transactions --category CLOTHING_SHOES_ACCESSORIES --month 2026-06 --limit 100 --json
```

## Step 3 — Rate and analyze

For each expense category, assign:
- **Necessity score** (1–10): 10 = essential (rent, food), 1 = completely optional
- **Optimization potential**: high / medium / low
- **Concrete recommendation**

| Category type | Score | Target (% of income) |
|---------------|-------|----------------------|
| Housing / Rent | 10 | max 30% |
| Groceries | 9 | max 15% |
| Health insurance | 8 | — |
| Transport | 7 | max 10% |
| Subscriptions / Streaming | 3 | max 3% |
| Restaurants / Dining | 4 | max 5% |
| Shopping / Clothing | 3 | max 5% |
| Entertainment / Leisure | 3 | max 5% |
| Unknown / Unlabeled | 2 | → label first! |

**Exclude `ACCOUNT_TRANSFER` from analysis** — internal money movements are not real expenses.

## Step 4 — Present optimization report

### Savings Rate Analysis

Show current vs. 50/30/20 rule target:
- **50%** Needs (rent, food, transport, insurance)
- **30%** Lifestyle (leisure, shopping, dining)
- **20%** Savings & Investing ← minimum target

Note: `SAVING_AND_INVESTING` transactions are savings, not spending waste — don't count them as "expenses to reduce".

### Per-category assessment

```
CRITICAL  Dining Out (Score 4/10)  →  -€150/month  →  High optimization potential
          → 50€ above target. Aim for max 2x/week.
          → Savings: +€40/month = +€480/year

WATCH     Shopping (Score 3/10)  →  -€120/month  →  Medium potential
          → Review recent purchases for impulse buys

OK        Groceries (Score 9/10)  →  -€300/month  →  Within range
          → ~15% of income, good.
```

### Summary

- Current savings rate: X%
- Target savings rate: 20%+
- Monthly savings potential: €X
- Annual savings potential: €X
- Top 3 concrete actions for immediate impact

End with: "Want me to analyze any category in detail or help label uncategorized transactions?"
