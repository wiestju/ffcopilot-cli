---
name: Label Transactions
description: Categorize unlabeled Finanzfluss Copilot transactions with human-in-the-loop AI assistance. Use when the user wants to label, categorize, or sort their uncategorized transactions.
---

# Label Transactions (Human-in-the-Loop)

Inspect unlabeled transactions in full detail, suggest categories, get user confirmation, then apply labels by specific transaction ID.

## Step 1 — Fetch unlabeled transactions and categories

```bash
ffcopilot unlabeled --limit 50 --json
ffcopilot categories --json
```

## Step 2 — Inspect each transaction thoroughly

For every transaction, read ALL fields carefully before suggesting a category:

- `counterpartName` — who sent/received the money
- `purpose` — the payment reference text (most informative)
- `counterpartAccountNumber` — IBAN or email; often reveals the true sender (e.g. a PayPal email, a platform gateway)
- `type` — deposit or withdrawal
- `amount` — positive = income, negative = expense
- `bookingDate` — when it was booked

**If the counterpart is unfamiliar:** research the name + account email before assigning a category. Common patterns:
- `buchhaltung@...` or `.de` business email → commercial transaction, check the domain
- Foreign payment-processor names (e.g. `.pay.example`, "... Foundation") → likely a crypto/fintech EUR deposit gateway → `ACCOUNT_TRANSFER`
- `PAYPAL` purpose with same amount as nearby direct charge → double-booking → `ACCOUNT_TRANSFER`
- Bill-split amounts (round or split numbers from individuals) → `ACCOUNT_TRANSFER`
- Test transactions ("Test transfer") → `ACCOUNT_TRANSFER`

**NEVER** label all transactions from a counterpart name at once. Always label by specific `id`.

## Step 3 — Present suggestions and ask for confirmation

Show a table:

| ID | Date | Amount | Counterpart | Purpose | Suggested Category |
|----|------|--------|-------------|---------|-------------------|

Then ask: **"Should I apply these labels? Correct any before I apply them."**

## Step 4 — Apply confirmed labels

```bash
# One command per category slug
ffcopilot label <id1> <id2> --category SALARY
ffcopilot label <id3> --category FOOD_AND_BEVERAGES
ffcopilot label <id4> <id5> --category ACCOUNT_TRANSFER
```

Use the actual transaction IDs from Step 1 and the confirmed slugs.

## Key category slugs

| Slug | When to use |
|------|-------------|
| `ACCOUNT_TRANSFER` | Transfers, bill splits, refunds, reimbursements, test txns |
| `SALARY` | "Entgelt", "Lohn/Gehalt" from employers |
| `ALIMONY` | Recurring family support ("Unterstützung") |
| `GOVERNMENT_BENEFITS_AND_SUPPORT` | Scholarships ("Stipendium"), grants |
| `INCOME` | Birthday gifts, one-off personal income |
| `SAVING_AND_INVESTING` | Actual ETF/crypto purchases (not platform deposits) |
| `RESTAURANT_CAFE_BAR` | Restaurants, food delivery, food splits |
| `FOOD_AND_BEVERAGES` | Supermarkets, grocery stores |
| `PUBLIC_TRANSPORT` | Bus, train, Deutschlandticket |
| `HEALTH_INSURANCE` | TK, AOK, private health insurance |
| `MOBILE_PHONE` | Mobile phone contracts |
| `LANDLINE_AND_INTERNET` | Landline + internet contracts |
| `RENT_HOUSING_ALLOWANCE` | Monthly rent to landlord |
