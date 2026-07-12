---
name: Income Analysis
description: Trend analysis of income sources over time: which sources are recurring, how stable is income month-to-month, and what each source contributes. Use when the user asks about their income trends, salary history, or earnings over multiple months. For fixing wrong income subcategories, use Fix Income Categories instead.
---

# Income Analysis

## Fetch all income transactions

```bash
ffcopilot transactions --income --from 2026-01-01 --limit 500 --json
```

For a specific month:
```bash
ffcopilot transactions --income --month 2026-06 --limit 200 --json
```

Check income by subcategory:
```bash
ffcopilot transactions --category SALARY --from 2026-01-01 --json
ffcopilot transactions --category ALIMONY --from 2026-01-01 --json
ffcopilot transactions --category GOVERNMENT_BENEFITS_AND_SUPPORT --from 2026-01-01 --json
ffcopilot transactions --category CAPITAL_INCOME --from 2026-01-01 --json
```

## Inspect individual income transactions

When the source of an income transaction is unclear:
```bash
ffcopilot transaction <id> --json
```

Read all fields — especially `purpose` and `counterpartAccountNumber` — before classifying.

## Common income sources to identify

| Source | Slug | How to identify |
|--------|------|----------------|
| Employer salary | `SALARY` | "Entgelt", "Lohn/Gehalt", large regular deposit from company |
| Parental support | `ALIMONY` | "Unterstützung", from a family member's name |
| Scholarship | `GOVERNMENT_BENEFITS_AND_SUPPORT` | "Stipendium", university/institution name, typically once a month |
| Student job | `SALARY` | Part-time employer name, smaller irregular amounts |
| Capital gains | `CAPITAL_INCOME` | Broker payouts, dividend text, interest |
| Birthday gifts | `INCOME` | "Geburtstag", "Geburtstagsgeschenk", from family/friends |

## Positive amounts that are NOT income

Verify these are correctly labeled before including in income analysis:
- Refunds (Klarna, card) → `ACCOUNT_TRANSFER`
- Bill-split reimbursements (flatmates) → `ACCOUNT_TRANSFER`
- Expense reimbursements ("Auslagen") → `ACCOUNT_TRANSFER`
- Investment platform withdrawals → `ACCOUNT_TRANSFER`
- Test transactions → `ACCOUNT_TRANSFER`

## Analysis to present

1. **Income sources** — ranked by total received, with frequency and average amount per source
2. **Monthly income** — bar chart for last 6–12 months:
   ```
   Jan 2026  ████████████████  €1,850
   Feb 2026  ██████████        €1,200
   Mar 2026  ████████████████  €1,850
   ```
3. **Income stability** — how consistent is each source? Flag high variance
4. **One-time vs. recurring** — bonus, gifts, grants vs. regular salary

Identify primary income source (salary/support) vs. secondary (grants, gifts).
