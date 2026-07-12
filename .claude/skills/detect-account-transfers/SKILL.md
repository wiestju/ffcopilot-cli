---
name: Detect Account Transfers
description: Identify transactions that are internal money movements (investment platform deposits, double-bookings from PayPal, bank wire pairs) and mark them as ACCOUNT_TRANSFER so they don't inflate expenses. Use when the user suspects double-counted transactions or wants to clean up investment platform movements.
---

# Detect Account Transfers

Find transactions that represent money moving between accounts rather than real spending, and label them `ACCOUNT_TRANSFER` so they're excluded from budget statistics.

## What counts as ACCOUNT_TRANSFER

| Pattern | Example | Notes |
|---------|---------|-------|
| Wire to investment platform | Broker/Investment Platform -€1000 | The deposit is a transfer; ETF buys inside the platform are real spending |
| Wire from investment platform | Broker/Investment Platform +€1000 | Withdrawal back to main bank |
| Crypto platform EUR deposit | Crypto Exchange Payment Gateway | The exchange's EUR deposit gateway |
| PayPal double-booking | PayPal -€X same week as direct charge -€X | The PayPal leg is the transfer |
| Bill-split reimbursement | Flatmate sends €20.00 for internet | Not income — it cancels your cost |
| Expense reimbursement | Family member sends "Auslagen" for a shared trip | Paying you back for a shared cost |
| Test transactions | "Test transfer" / "Test transfer 2" | Not real transactions |
| Klarna / Afterpay refund | "Klarna Refund" | Returns money already counted as expense |

## Step 1 — Fetch all transactions for the period

```bash
ffcopilot transactions --month 2026-06 --limit 200 --json
```

## Step 2 — Check for investment platform patterns

Look for these counterpart patterns (adjust for your own platforms):
- Your broker/investment platform's bank entity — bank wires; actual ETF transactions have no counterpart name
- Your crypto exchange's EUR deposit gateway (often a foreign payment-processor name)
- `PAYPAL` as counterpart + purpose "INSTANT TRANSFER" — usually a withdrawal to bank, not real spending

To inspect all transactions from a specific platform:
```bash
ffcopilot transactions --search "<platform-name>" --limit 100 --json
```

## Step 3 — Detect PayPal double-bookings

Look for pairs where:
1. A PayPal withdrawal exists (counterpartName = "PAYPAL", amount = -€X)
2. Within 2–3 days, a direct charge from the same merchant for the same amount -€X exists

The PayPal entry is the transfer leg — label it `ACCOUNT_TRANSFER`.

```bash
ffcopilot transactions --search "PAYPAL" --month 2026-06 --json
```

Then cross-reference with nearby expenses for matching amounts.

## Step 4 — Inspect individual suspicious transactions

```bash
ffcopilot transaction <id> --json
```

The `counterpartAccountNumber` field often reveals:
- A foreign IBAN → likely a fintech, crypto exchange, or foreign platform
- A domestic IBAN from a bank → likely a regular wire
- An email address → often a PayPal or marketplace payment

## Step 5 — Apply ACCOUNT_TRANSFER labels

```bash
ffcopilot label <id1> <id2> --category ACCOUNT_TRANSFER
```

## Important: What stays as SAVING_AND_INVESTING

- Actual ETF/crypto purchases made **within** the investment platform belong in `SAVING_AND_INVESTING`
- Only the **bank wire** to/from the platform is `ACCOUNT_TRANSFER`
- Example: Broker -€1000 wire → `ACCOUNT_TRANSFER`; iShares MSCI World -€450 buy → `SAVING_AND_INVESTING`

## After labeling — verify the budget impact

```bash
ffcopilot report --month 2026-06 --json
```

The report excludes inter-account transfers (`isInterAccountTransfer=false`), so newly labeled `ACCOUNT_TRANSFER` transactions should reduce apparent spending totals.
