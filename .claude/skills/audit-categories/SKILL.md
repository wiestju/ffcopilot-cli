---
name: Audit Categories
description: Thoroughly audit transaction categorization for a time period. Inspect each transaction using all available fields, research unknown counterparts, and correct any miscategorized transactions. Use when the user suspects categorization errors or wants a quality check on a month's data.
---

# Audit Categories

Systematically review transactions for a period, reading every field carefully, researching unknowns, and correcting errors — one transaction at a time.

## Step 1 — Fetch transactions for the period

```bash
ffcopilot transactions --month 2026-06 --limit 200 --json
```

For a full audit including transfers:
```bash
ffcopilot transactions --from 2026-06-01 --to 2026-06-30 --limit 200 --json
```

## Step 2 — For each transaction, inspect ALL fields

Use the single-transaction endpoint for any transaction that needs closer inspection:

```bash
ffcopilot transaction <id> --json
```

Fields to examine:
- `counterpartName` — who sent/received money
- `purpose` — payment reference (most informative field)
- `counterpartAccountNumber` — IBAN or email; reveals true counterpart identity
- `type` — `deposit` or `withdrawal`
- `amount` — positive = income, negative = expense
- `bookingDate` — booking date (use to correlate with related transactions)
- `isInterAccountTransfer` — whether already flagged as internal

## Step 3 — Research unknown counterparts

When a counterpart name or purpose is unfamiliar:
1. Check the `counterpartAccountNumber` — a domain email (`@company.de`) reveals the company
2. Look for patterns: foreign payment-processor names (e.g. `.pay.nl`, "Stichting ...") = payment gateway
3. Check amount and date for matching transactions nearby (double-booking detection)
4. Consider the amount: €5.36 recurring monthly = subscription; odd amounts with IBAN = B2B invoice

## Step 4 — Common miscategorization patterns

| Pattern | Correct category |
|---------|-----------------|
| PayPal charge + same-amount direct charge within 2 days | PayPal entry → `ACCOUNT_TRANSFER` |
| Bank wire to an investment/brokerage platform | `ACCOUNT_TRANSFER` |
| EUR deposit gateway for a crypto exchange | `ACCOUNT_TRANSFER` |
| Inter-bank wire (outgoing + incoming same amount) | Both → `ACCOUNT_TRANSFER` |
| "Auslagen" reimbursement from person | `ACCOUNT_TRANSFER` |
| Individual sends round/split amount | `ACCOUNT_TRANSFER` (bill split) |
| Test transactions ("Das ist der Test") | `ACCOUNT_TRANSFER` |
| "Entgelt" from employer | `SALARY` |
| "Lohn/Gehalt" from employer | `SALARY` |
| Recurring transfer from a family member | `ALIMONY` |
| Scholarship / grant payment from a university | `GOVERNMENT_BENEFITS_AND_SUPPORT` |
| Klarna Refund | `ACCOUNT_TRANSFER` |
| Internet + Rundfunk split from flatmate | `ACCOUNT_TRANSFER` |

## Step 5 — Apply corrections

Always label by specific transaction ID, never by counterpart name search:

```bash
ffcopilot label <id1> --category ACCOUNT_TRANSFER
ffcopilot label <id2> <id3> --category SALARY
ffcopilot label <id4> --category FURNITURE_AND_HOUSEHOLD_APPLIANCES
```

## Step 6 — Report findings

After the audit, summarize:
- How many transactions reviewed
- How many recategorized and what the corrections were
- Any patterns found (subscriptions, recurring mismatches)
- Data quality status (unlabeled count, UNKNOWN count)

To check remaining unlabeled:
```bash
ffcopilot unlabeled --json
```
