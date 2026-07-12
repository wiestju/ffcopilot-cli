---
name: Detect Subscriptions
description: Find all recurring charges, subscriptions, and regular payments. Identify streaming services, memberships, insurance, and other recurring costs. Use when the user asks about subscriptions, recurring charges, or wants to find hidden costs.
---

# Detect Subscriptions & Recurring Payments

## Step 1 — Fetch recent transactions (last 3+ months)

```bash
ffcopilot transactions --from 2026-01-01 --limit 500 --no-transfers --json
```

## Step 2 — Identify recurring charges

Group transactions by `counterpartName`. For each group:
- Count occurrences and check if amounts are similar (±5%)
- Check if `isRegular` is true in the data
- Calculate average monthly cost

Flag as subscription if: same counterpart appears 2+ times with similar amounts.

Also check `purpose` and `counterpartAccountNumber` — some providers send from different named accounts but the same reference number or email.

## Step 3 — Look up individual transactions for context

```bash
ffcopilot transaction <id> --json
```

The `counterpartAccountNumber` field often confirms whether two entries are from the same provider (same IBAN) even if the name varies slightly.

## Step 4 — Present results

Show a table ordered by monthly cost (highest first):

| Provider | Amount | Frequency | Monthly Cost | Category |
|----------|--------|-----------|--------------|----------|
| Health Insurance GmbH | -€141.16 | monthly | -€141.16 | Health Insurance |
| Landlord | -€430.00 | monthly | -€430.00 | Rent |
| Mobile Provider GmbH | -€15.00 | monthly | -€15.00 | Mobile |

**Categories:** Streaming, Mobile, Insurance, Membership, Software/SaaS, Rent, Other

Show total monthly recurring cost and annual projection.

Flag any subscriptions that look forgotten (same amount, no description change, no clear purpose).

Ask: "Would you like to analyze any of these in detail?"

## Watch for split contracts

Some providers appear with two separate accounts:
- e.g. "Provider Internet GmbH" → landline/internet (`LANDLINE_AND_INTERNET`)
- e.g. "Provider Mobile GmbH" → mobile (`MOBILE_PHONE`)

Always read the full `purpose` and `counterpartName` before grouping — similar names can be different contracts.
