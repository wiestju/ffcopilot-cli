---
name: Fix Income Categories
description: Review income transactions (positive amounts) and assign proper subcategories instead of leaving them as generic INCOME. Use when income transactions are all labeled "Sonstige" or when the user wants proper income tracking by source.
---

# Fix Income Categories

Inspect every positive transaction and assign the most specific income subcategory rather than the generic `INCOME` bucket.

## Step 1 — Fetch all income transactions for the period

```bash
ffcopilot transactions --month 2026-06 --income --limit 200 --json
```

## Step 2 — Inspect each positive transaction in full

For any transaction where the source is not immediately obvious:
```bash
ffcopilot transaction <id> --json
```

Critical fields:
- `purpose` — payment reference, often says "Lohn/Gehalt", "Unterstützung", "Stipendium", "Geburtstag"
- `counterpartName` — who sent the money
- `counterpartAccountNumber` — email or IBAN that identifies the sender precisely

## Step 3 — Map to the correct subcategory

| Income type | Slug | Signals |
|-------------|------|---------|
| Salary / wages | `SALARY` | "Entgelt", "Lohn/Gehalt", employer name, regular large deposit |
| Parental support | `ALIMONY` | "Unterstützung", from a family member's name |
| Scholarship | `GOVERNMENT_BENEFITS_AND_SUPPORT` | "Stipendium", from a university/institution |
| Capital income | `CAPITAL_INCOME` | Dividends, interest, broker payouts |
| Rental income | `RENTAL_INCOME` | Rent received from tenants |
| Birthday / gift | `INCOME` | "Geburtstag", "Geburtstagsgeschenk", from family |
| One-off personal | `INCOME` | Unclear source, irregular amount from private person |

## Step 4 — Things that look like income but aren't

These should be `ACCOUNT_TRANSFER`, not income:

| Transaction | Reason |
|-------------|--------|
| Flatmate sends €21.12 "Internet + Rundfunk" | Bill-split reimbursement — cancels shared cost |
| Friend sends €3.20 "Koeri" | Food split — belongs in RESTAURANT_CAFE_BAR (it's a cost offset) |
| Parent sends "Auslagen" (expense reimbursement) | Reimbursement, not income |
| Test transactions | Not real money |
| Klarna / card refund | Reversal of an existing expense |
| PayPal "INSTANT TRANSFER" from own PayPal balance | Internal transfer |

## Step 5 — Apply corrections by specific transaction ID

```bash
# Salary from employer
ffcopilot label 1000001 --category SALARY

# Parental support
ffcopilot label 1000002 --category ALIMONY

# Scholarship
ffcopilot label 1000003 --category GOVERNMENT_BENEFITS_AND_SUPPORT

# Reimbursements → not income
ffcopilot label 1000004 1000005 --category ACCOUNT_TRANSFER

# Food/bill splits → cost offset
ffcopilot label 1000006 --category RESTAURANT_CAFE_BAR

# Birthday gifts
ffcopilot label 1000007 1000008 1000009 --category INCOME
```

**NEVER** label all transactions from a sender name — always use specific IDs after individually verifying each transaction.

## Step 6 — Verify income sources after fixing

```bash
ffcopilot transactions --category SALARY --month 2026-06 --json
ffcopilot transactions --category ALIMONY --month 2026-06 --json
ffcopilot transactions --category GOVERNMENT_BENEFITS_AND_SUPPORT --month 2026-06 --json
```
