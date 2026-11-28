import json
import re
import sys
from datetime import UTC, date, timedelta
from functools import wraps
from importlib.metadata import version

import httpx
import typer
from pydantic import ValidationError
from rich import print as rprint
from rich.console import Console
from rich.table import Table

from ffcopilot.api.accounts import get_accounts
from ffcopilot.api.auth import get_tokens, login
from ffcopilot.api.categories import get_categories, get_root_categories, get_subcategories
from ffcopilot.api.client import FFClient
from ffcopilot.api.investments import get_investments, market_value_by_account
from ffcopilot.api.transactions import (
    bulk_label,
    get_by_category,
    get_transaction,
    get_transactions,
    get_unlabeled,
    mark_as_transfer,
)
from ffcopilot.config import get_settings

# Fix Windows stdout/stderr encoding so Unicode (✓, ✗, →, …) prints correctly
for _stream in (sys.stdout, sys.stderr):
    if _stream.encoding and _stream.encoding.lower() not in ("utf-8", "utf8"):
        _stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]

app = typer.Typer(
    help="Unofficial CLI for Finanzfluss Copilot",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True, style="red")


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(f"ffcopilot {version('ffcopilot-cli')}")
        raise typer.Exit()


@app.callback()
def _main_options(
    version: bool = typer.Option(
        None, "--version", "-V",
        callback=_version_callback,
        is_eager=True,
        help="Show version and exit.",
    ),
) -> None:
    pass


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _client() -> FFClient:
    settings = get_settings()
    tokens = get_tokens(settings.ff_email, settings.ff_password, settings.ff_base_url)
    return FFClient(tokens, settings.ff_base_url)


def _current_month_range() -> tuple[str, str]:
    today = date.today()
    start = today.replace(day=1)
    if today.month == 12:
        end = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
    else:
        end = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
    return start.isoformat(), end.isoformat()


def _month_range(month: str) -> tuple[str, str]:
    year, mon = int(month[:4]), int(month[5:7])
    start = date(year, mon, 1)
    end = (date(year, mon + 1, 1) if mon < 12 else date(year + 1, 1, 1)) - timedelta(days=1)
    return start.isoformat(), end.isoformat()


def _handle_errors(fn):
    """Decorator that converts exceptions to clean CLI error messages."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except (typer.Exit, typer.Abort, SystemExit):
            raise
        except ValidationError as e:
            err_console.print(
                "Not set up yet. Run [bold]ffcopilot init[/bold] and enter your "
                "Finanzfluss email and password.\n"
                f"{e}"
            )
            raise typer.Exit(1) from e
        except httpx.HTTPStatusError as e:
            err_console.print(
                f"API error {e.response.status_code}: {e.request.url}\n{e.response.text[:200]}"
            )
            raise typer.Exit(1) from e
        except httpx.ConnectError as e:
            err_console.print("Network error: cannot reach the Finanzfluss API.")
            raise typer.Exit(1) from e
        except httpx.TimeoutException as e:
            err_console.print("Request timed out. Check your connection and try again.")
            raise typer.Exit(1) from e
        except Exception as e:
            err_console.print(f"Unexpected error: {e}")
            raise typer.Exit(1) from e
    return wrapper


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------

@app.command()
def init(
    email: str | None = typer.Option(
        None, "--email", help="Finanzfluss email (skips the prompt; for scripted/AI-assisted setup)"
    ),
    password: str | None = typer.Option(
        None, "--password", help="Finanzfluss password (skips the prompt; for scripted/AI-assisted setup)"
    ),
):
    """Interactive first-time setup: save your Finanzfluss login and test the connection.

    No file editing required — this asks for your email and password and
    saves them to ~/.ffcopilot/.env for you. An AI assistant helping with
    setup can instead pass --email/--password directly, non-interactively.
    """
    import os
    import stat

    from ffcopilot.config import GLOBAL_ENV_FILE

    rprint("[bold]ffcopilot setup[/bold]")
    rprint("Enter the same email/password you use to log in at finanzfluss.de/copilot.\n")

    if email is None:
        email = typer.prompt("Email")
    if password is None:
        password = typer.prompt("Password", hide_input=True)

    GLOBAL_ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    GLOBAL_ENV_FILE.write_text(f"FF_EMAIL={email}\nFF_PASSWORD={password}\n", encoding="utf-8")
    os.chmod(GLOBAL_ENV_FILE, stat.S_IRUSR | stat.S_IWUSR)
    get_settings.cache_clear()

    rprint("\n[green]Saved.[/green] Testing connection…")
    try:
        # A fresh login with exactly the credentials just entered — not via
        # _client()/get_settings(), which could pick up a repo-local .env
        # (from a dev checkout) or a stale cached token and mask a typo here.
        tokens = login(email, password)
        with FFClient(tokens) as client:
            get_accounts(client)
    except Exception as e:
        err_console.print(f"✗ Could not connect: {e}")
        err_console.print("Double-check your email/password and run [bold]ffcopilot init[/bold] again.")
        raise typer.Exit(1) from e

    rprint("[green]✓ Connected successfully![/green]\n")
    rprint("Try it now: [bold]ffcopilot accounts[/bold]")


# ---------------------------------------------------------------------------
# accounts
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def accounts(
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all connected accounts and balances.

    Depot and material-asset accounts report balance 0 in /accounts; their
    value is filled in from the live market values of their positions.
    """
    with _client() as client:
        items = get_accounts(client)
        values = market_value_by_account(get_investments(client))
        for a in items:
            if a.get("id") in values:
                a["balance"] = round(values[a["id"]], 2)
        if json_out:
            print(json.dumps(items, ensure_ascii=False, separators=(",", ":")))
            return
        table = Table(title="Accounts")
        table.add_column("ID")
        table.add_column("Name")
        table.add_column("Bank")
        table.add_column("Balance", justify="right")
        table.add_column("Type")
        for a in items:
            balance = f"{a.get('balance', 0):.2f} {a.get('currency', 'EUR')}"
            table.add_row(
                str(a.get("id", "")),
                str(a.get("name", "")),
                str(a.get("bankName") or "—"),
                balance,
                str(a.get("type", "")),
            )
        rprint(table)


# ---------------------------------------------------------------------------
# portfolio
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def portfolio(
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """All positions with live market value, cost and return, plus net worth."""
    with _client() as client:
        invs = [i for i in get_investments(client) if (i.get("numberOfLots") or 0) > 0]
        accs = get_accounts(client)
    cash = sum(a.get("balance") or 0.0 for a in accs if a.get("type") == "02_cash")
    value = sum(i.get("currentMarketValueAC") or 0.0 for i in invs)
    cost = sum(i.get("purchaseValueAC") or 0.0 for i in invs)
    if json_out:
        print(json.dumps({
            "market_value": round(value, 2), "cost": round(cost, 2),
            "cash": round(cash, 2), "net_worth": round(value + cash, 2),
            "positions": [{
                "account": i["account"]["name"], "name": i["name"], "isin": i.get("isin"),
                "lots": i.get("numberOfLots"), "value": i.get("currentMarketValueAC"),
                "cost": i.get("purchaseValueAC"),
                "return_pct": round(100 * (i.get("returnOnInvestmentInPercentAC") or 0), 2),
            } for i in invs],
        }, ensure_ascii=False, separators=(",", ":")))
        return
    table = Table(title="Portfolio")
    table.add_column("Account")
    table.add_column("Position")
    table.add_column("Value", justify="right")
    table.add_column("Cost", justify="right")
    table.add_column("Return", justify="right")
    for i in sorted(invs, key=lambda x: -(x.get("currentMarketValueAC") or 0)):
        pct = 100 * (i.get("returnOnInvestmentInPercentAC") or 0)
        color = "green" if pct >= 0 else "red"
        table.add_row(
            i["account"]["name"][:28], i["name"][:40],
            f"{i.get('currentMarketValueAC') or 0:.2f}", f"{i.get('purchaseValueAC') or 0:.2f}",
            f"[{color}]{pct:+.1f}%[/{color}]",
        )
    rprint(table)
    rprint(f"Invested value: [bold]{value:.2f} EUR[/bold] (cost {cost:.2f}, "
           f"{value - cost:+.2f})")
    rprint(f"Cash accounts:  {cash:+.2f} EUR")
    rprint(f"Net worth:      [bold]{value + cash:.2f} EUR[/bold]")


# ---------------------------------------------------------------------------
# transactions
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def transactions(
    limit: int = typer.Option(50, help="Max transactions per page"),
    from_date: str | None = typer.Option(None, "--from", help="Start date YYYY-MM-DD"),
    to_date: str | None = typer.Option(None, "--to", help="End date YYYY-MM-DD"),
    month: str | None = typer.Option(None, "--month", help="Shortcut: YYYY-MM"),
    category: str | None = typer.Option(None, "--category", help="Filter by category slug"),
    unlabeled: bool = typer.Option(False, "--unlabeled", help="Only unlabeled transactions"),
    search: str | None = typer.Option(None, "--search", help="Search counterpart/purpose"),
    no_transfers: bool = typer.Option(False, "--no-transfers", help="Exclude inter-account transfers"),
    income_only: bool = typer.Option(False, "--income", help="Only positive amounts"),
    expenses_only: bool = typer.Option(False, "--expenses", help="Only negative amounts"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List transactions with optional filters."""
    if month:
        from_date, to_date = _month_range(month)

    params: dict = {"perPage": limit}
    if from_date:
        params["minDate"] = from_date
    if to_date:
        params["maxDate"] = to_date
    if search:
        params["search"] = search
    if unlabeled:
        params["isUnlabeled"] = "true"
    if no_transfers:
        params["isInterAccountTransfer"] = "false"

    with _client() as client:
        result = (
            get_by_category(client, category, **params)
            if category
            else get_transactions(client, **params)
        )
        txns = result["transactions"]
        if income_only:
            txns = [t for t in txns if t.get("amount", 0) > 0]
        if expenses_only:
            txns = [t for t in txns if t.get("amount", 0) < 0]

        if json_out:
            print(json.dumps(txns, ensure_ascii=False, separators=(",", ":")))
            return

        paging = result.get("paging", {})
        title = "Transactions"
        if from_date or to_date:
            title += f" ({from_date or '?'} → {to_date or '?'})"
        if paging.get("totalItemCount"):
            title += f" — total: {paging['totalItemCount']}"

        table = Table(title=title)
        table.add_column("ID")
        table.add_column("Date")
        table.add_column("Amount", justify="right")
        table.add_column("Counterpart")
        table.add_column("Purpose")
        for t in txns:
            amount = t.get("amount", 0)
            color = "green" if amount > 0 else "red"
            table.add_row(
                str(t.get("id", "")),
                str(t.get("bookingDate", ""))[:10],
                f"[{color}]{amount:+.2f}[/{color}]",
                str(t.get("counterpartName") or "—")[:35],
                str(t.get("purpose") or "—")[:55],
            )
        rprint(table)


# ---------------------------------------------------------------------------
# transaction (single)
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def transaction(
    tx_id: int = typer.Argument(help="Transaction ID"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Show full details of a single transaction."""
    with _client() as client:
        tx = get_transaction(client, tx_id)
        if json_out:
            print(json.dumps(tx, ensure_ascii=False, separators=(",", ":")))
            return
        table = Table(title=f"Transaction {tx_id}", show_header=False)
        table.add_column("Field", style="bold")
        table.add_column("Value")
        for k, v in tx.items():
            if v is not None and v != "" and v is not False:
                table.add_row(k, str(v))
        rprint(table)


# ---------------------------------------------------------------------------
# label
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def label(
    ids: list[int] = typer.Argument(help="Transaction IDs to label"),
    category: str = typer.Option(..., "--category", "-c", help="Category slug"),
):
    """Assign a category to one or more transactions by ID.

    Example: ffcopilot label 123456 789012 --category SALARY
    """
    # Built-in slugs are SCREAMING_SNAKE_CASE; user-created categories look
    # like "285216_extra_119268" (user id, lowercase name, category id).
    if not re.match(r"^([A-Z][A-Z_0-9]+|\d+_[a-z0-9_]+_\d+)$", category):
        err_console.print(
            f"Invalid category slug: [bold]{category}[/bold]\n"
            "Slugs look like FOOD_AND_BEVERAGES (built-in) or 285216_extra_119268 (custom).\n"
            "Run [bold]ffcopilot categories[/bold] to see all valid slugs."
        )
        raise typer.Exit(1)

    try:
        from ffcopilot.db import get_category_names
        known = get_category_names()
    except Exception:
        known = {}

    if known and category not in known:
        err_console.print(
            f"Unknown category slug: [bold]{category}[/bold]\n"
            "Run [bold]ffcopilot categories[/bold] to see valid slugs."
        )
        raise typer.Exit(1)

    with _client() as client:
        result = bulk_label(client, ids, category)
        updated = result.get("updatedCount") if isinstance(result, dict) else None
        updated = updated or len(ids)
        rprint(f"[green]Labeled {updated} transaction(s) as {category}[/green]")


# ---------------------------------------------------------------------------
# mark-transfer
# ---------------------------------------------------------------------------

@app.command(name="mark-transfer")
@_handle_errors
def mark_transfer(
    ids: list[int] = typer.Argument(help="Transaction IDs to flag"),
    undo: bool = typer.Option(False, "--undo", help="Remove the transfer flag"),
):
    """Flag transactions as inter-account transfers (excluded from budget statistics).

    Use for: investment platform deposits, bill-split refunds, bank wire pairs.

    Example: ffcopilot mark-transfer 123456 789012
    """
    with _client() as client:
        mark_as_transfer(client, ids, is_transfer=not undo)
        action = "Unmarked" if undo else "Marked"
        rprint(f"[green]{action} {len(ids)} transaction(s) as inter-account transfer[/green]")


# ---------------------------------------------------------------------------
# unlabeled
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def unlabeled(
    limit: int = typer.Option(50, help="Max transactions to show"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List transactions that have no category assigned."""
    with _client() as client:
        result = get_unlabeled(client, perPage=limit)
        txns = result["transactions"]
        paging = result.get("paging", {})

        if json_out:
            print(json.dumps(txns, ensure_ascii=False, separators=(",", ":")))
            return

        table = Table(title=f"Unlabeled (total: {paging.get('totalItemCount', len(txns))})")
        table.add_column("ID")
        table.add_column("Date")
        table.add_column("Amount", justify="right")
        table.add_column("Counterpart")
        table.add_column("Purpose")
        table.add_column("Account")
        for t in txns:
            amount = t.get("amount", 0)
            color = "green" if amount > 0 else "red"
            table.add_row(
                str(t.get("id", "")),
                str(t.get("bookingDate", ""))[:10],
                f"[{color}]{amount:+.2f}[/{color}]",
                str(t.get("counterpartName") or "—")[:35],
                str(t.get("purpose") or "—")[:55],
                str(t.get("counterpartAccountNumber") or "—")[:30],
            )
        rprint(table)


# ---------------------------------------------------------------------------
# categories
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def categories(
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """List all categories with their slugs."""
    with _client() as client:
        if json_out:
            cats = get_categories(client)
            print(json.dumps(cats, ensure_ascii=False, separators=(",", ":")))
            return
        roots = get_root_categories(client)
        all_subs = get_subcategories(client)
        sub_map: dict[str, list[str]] = {}
        for s in all_subs:
            sub_map.setdefault(s["parentSlug"], []).append(f"{s['name']} ({s['slug']})")
        table = Table(title="Categories")
        table.add_column("Slug")
        table.add_column("Name")
        table.add_column("Subcategories")
        for c in sorted(roots, key=lambda x: x["name"]):
            subs = ", ".join(sub_map.get(c["slug"], []))
            table.add_row(c["slug"], c["name"], subs or "—")
        rprint(table)


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def report(
    month: str | None = typer.Option(None, "--month", "-m", help="YYYY-MM (default: current)"),
    offline: bool = typer.Option(False, "--offline", help="Use local DB instead of API"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Monthly income vs. expense summary."""
    if month:
        from_date, to_date = _month_range(month)
    else:
        from_date, to_date = _current_month_range()
        month = from_date[:7]

    from ffcopilot.db import query_report, query_top_expenses

    if not offline:
        # The transaction list carries no category, so pull this month per
        # category into the local DB first and compute from there.
        with _client() as client:
            _sync_range(client, from_date, to_date)

    data = query_report(from_date, to_date)
    top = query_top_expenses(from_date, to_date)
    data["month"] = month
    if json_out:
        data["top_expenses"] = top
        print(json.dumps(data, ensure_ascii=False, separators=(",", ":")))
        return
    _print_report_table(month, data, top)


def _print_report_table(month, data, top_expenses):
    def money(v, sign=True):
        color = "green" if v >= 0 else "red"
        return f"[{color}]{v:+.2f} EUR[/{color}]" if sign else f"{v:.2f} EUR"

    table = Table(title=f"Monthly Report: {month}")
    table.add_column("Metric")
    table.add_column("Value", justify="right")
    table.add_row("Income", money(data["income"]))
    table.add_row("Expenses", money(data["expenses"]))
    table.add_row("Left over (income − expenses)", money(data["net"]))
    rate = data.get("savings_rate")
    table.add_row("Savings rate", f"{rate:.1f}%" if rate is not None else "—")
    table.add_row("Put aside (savings & investments)", money(data["saved"], sign=False))
    table.add_row("Cash flow after saving", money(data["cash_flow"]))
    table.add_row("Transactions", str(data["transaction_count"]))
    rprint(table)

    if top_expenses:
        top = Table(title="Top Expenses")
        top.add_column("Date")
        top.add_column("Amount", justify="right")
        top.add_column("Counterpart")
        top.add_column("Purpose")
        for t in top_expenses:
            top.add_row(
                str(t.get("bookingDate", ""))[:10],
                f"[red]{t['amount']:+.2f}[/red]",
                str(t.get("counterpartName") or "—")[:35],
                str(t.get("purpose") or "—")[:55],
            )
        rprint(top)


# ---------------------------------------------------------------------------
# budget
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def budget(
    month: str | None = typer.Option(None, "--month", "-m", help="YYYY-MM (default: current)"),
    months: int = typer.Option(1, "--months", help="Number of months ending at --month"),
    offline: bool = typer.Option(False, "--offline", help="Use local DB instead of API"),
    json_out: bool = typer.Option(False, "--json", help="Output as JSON"),
):
    """Category-level spending breakdown."""
    if month:
        _, to_date = _month_range(month)
        year, mon = int(month[:4]), int(month[5:7])
    else:
        today = date.today()
        year, mon = today.year, today.month
        to_date = _current_month_range()[1]

    start_mon = mon - months + 1
    start_year = year
    while start_mon <= 0:
        start_mon += 12
        start_year -= 1
    from_date = date(start_year, start_mon, 1).isoformat()

    if offline:
        from ffcopilot.db import get_category_names, query_budget
        breakdown = query_budget(from_date, to_date)
        names = get_category_names()
        if json_out:
            print(json.dumps({"from": from_date, "to": to_date, "categories": breakdown},
                             ensure_ascii=False, separators=(",", ":")))
            return
        _print_budget_table(from_date, to_date, breakdown, names=names)
        return

    with _client() as client:
        roots = get_root_categories(client)
        breakdown = []
        with console.status("[bold]Fetching category data…"):
            for cat in roots:
                slug = cat["slug"]
                if slug == "ACCOUNT_TRANSFER":
                    continue
                result = get_by_category(client, slug, perPage=200, minDate=from_date, maxDate=to_date)
                total = sum(t["amount"] for t in result["transactions"])
                if total != 0:
                    breakdown.append({"slug": slug, "name": cat["name"],
                                      "total": round(total, 2), "count": len(result["transactions"])})
        breakdown.sort(key=lambda x: x["total"])

        if json_out:
            print(json.dumps({"from": from_date, "to": to_date, "categories": breakdown},
                             ensure_ascii=False, separators=(",", ":")))
            return

        _print_budget_table(from_date, to_date, breakdown,
                            names={c["slug"]: c["name"] for c in roots})


def _print_budget_table(from_date, to_date, breakdown, names):
    table = Table(title=f"Budget Breakdown ({from_date} → {to_date})")
    table.add_column("Category")
    table.add_column("Slug")
    table.add_column("Total", justify="right")
    table.add_column("Txns", justify="right")
    for b in breakdown:
        total = b["total"]
        color = "green" if total > 0 else "red"
        name = b.get("name") or names.get(b["slug"], b["slug"])
        table.add_row(name, b["slug"], f"[{color}]{total:+.2f}[/{color}]", str(b["count"]))
    rprint(table)


# ---------------------------------------------------------------------------
# sync
# ---------------------------------------------------------------------------

def _sync_range(client: FFClient, from_date: str, to_date: str) -> None:
    """Download every transaction in [from_date, to_date] into the local DB,
    tagged with its category (the transaction list itself carries none)."""
    from ffcopilot.db import save_categories, upsert_transactions

    cats = get_root_categories(client)

    # Save all categories (including subcategories) for offline name lookup
    all_cats = get_categories(client)
    save_categories(all_cats)
    subcats = get_subcategories(client)

    # Root pass first, subcategory pass second: upsert_transactions does
    # INSERT OR REPLACE, so a transaction that has a subcategory ends up
    # stored under that more specific slug, while one only ever labeled
    # at the root level (no subcategory assigned) keeps its root slug.
    with console.status("") as status:
        for i, cat in enumerate(cats, 1):
            slug = cat["slug"]
            status.update(f"[bold]({i}/{len(cats)}) {cat['name']}…")
            page = 1
            while True:
                result = get_by_category(
                    client, slug, perPage=200, page=page,
                    minDate=from_date, maxDate=to_date,
                )
                txns = result["transactions"]
                if txns:
                    upsert_transactions(txns, slug)
                paging = result.get("paging", {})
                if page >= paging.get("pageCount", 1):
                    break
                page += 1

        for i, cat in enumerate(subcats, 1):
            slug = cat["slug"]
            status.update(f"[bold]Subcategories ({i}/{len(subcats)}) {cat['name']}…")
            page = 1
            while True:
                result = get_by_category(
                    client, slug, perPage=200, page=page,
                    minDate=from_date, maxDate=to_date,
                )
                txns = result["transactions"]
                if txns:
                    upsert_transactions(txns, slug)
                paging = result.get("paging", {})
                if page >= paging.get("pageCount", 1):
                    break
                page += 1

        # Also sync unlabeled
        status.update("[bold]Fetching unlabeled transactions…")
        page = 1
        while True:
            result = get_unlabeled(client, perPage=200, page=page,
                                   minDate=from_date, maxDate=to_date)
            txns = result["transactions"]
            if txns:
                upsert_transactions(txns, None)
            paging = result.get("paging", {})
            if page >= paging.get("pageCount", 1):
                break
            page += 1


@app.command()
@_handle_errors
def sync(
    from_date: str | None = typer.Option(None, "--from", help="Start date YYYY-MM-DD"),
    to_date: str | None = typer.Option(None, "--to", help="End date YYYY-MM-DD"),
    month: str | None = typer.Option(None, "--month", help="Shortcut: YYYY-MM"),
    months: int = typer.Option(3, "--months", help="Months to sync (ending at --to or today)"),
):
    """Download all transactions per category into the local SQLite database.

    After syncing, use --offline flag on report and budget for instant results.

    Example: ffcopilot sync --months 6
    """
    from datetime import datetime

    from ffcopilot.db import set_meta, transaction_count

    if month:
        from_date, to_date = _month_range(month)
    elif not from_date:
        today = date.today()
        to_date = to_date or today.isoformat()
        start_mon = today.month - months + 1
        start_year = today.year
        while start_mon <= 0:
            start_mon += 12
            start_year -= 1
        from_date = date(start_year, start_mon, 1).isoformat()
    to_date = to_date or date.today().isoformat()

    rprint(f"Syncing transactions from [bold]{from_date}[/bold] to [bold]{to_date}[/bold]…")

    with _client() as client:
        _sync_range(client, from_date, to_date)

    now = datetime.now(UTC).isoformat()
    set_meta("last_sync", now)
    set_meta("sync_from", from_date)
    set_meta("sync_to", to_date)

    unique = transaction_count()
    rprint(f"[green]Sync complete. {unique} unique transactions in local DB.[/green]")
    rprint("Use [bold]--offline[/bold] on report/budget for instant results.")


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------

@app.command()
@_handle_errors
def status():
    """Show authentication status, sync state, and account balances."""
    # Token status
    from ffcopilot.cache import TOKEN_TTL, token_age_seconds
    from ffcopilot.db import get_meta, last_sync, transaction_count
    age = token_age_seconds()
    if age is not None and age < TOKEN_TTL:
        remaining = int(TOKEN_TTL - age)
        rprint(f"[green]Token:[/green] valid (~{remaining // 60}m remaining)")
    elif age is not None:
        rprint(f"[yellow]Token:[/yellow] stale ({int(age // 60)}m old, will auto-refresh)")
    else:
        rprint("[red]Token:[/red] not cached — will login on next command")

    # Sync status
    ls = last_sync()
    tc = transaction_count()
    if ls:
        sync_from = get_meta("sync_from") or "?"
        sync_to = get_meta("sync_to") or "?"
        rprint(
            f"[green]DB sync:[/green] {tc} transactions cached "
            f"({sync_from} → {sync_to}), last sync: {ls[:19]}"
        )
    else:
        rprint(
            "[yellow]DB sync:[/yellow] no local data — "
            "run [bold]ffcopilot sync[/bold] to cache transactions"
        )

    # Account balances
    rprint()
    try:
        with _client() as client:
            items = get_accounts(client)
        table = Table(title="Accounts")
        table.add_column("Name")
        table.add_column("Balance", justify="right")
        table.add_column("Type")
        net = 0.0
        for a in items:
            bal = a.get("balance", 0)
            net += bal
            color = "green" if bal >= 0 else "red"
            table.add_row(
                str(a.get("name", "")),
                f"[{color}]{bal:+.2f} {a.get('currency', 'EUR')}[/{color}]",
                str(a.get("type", "")),
            )
        table.add_section()
        color = "green" if net >= 0 else "red"
        table.add_row("[bold]Net Worth[/bold]", f"[bold {color}]{net:+.2f} EUR[/bold {color}]", "")
        rprint(table)
    except Exception:
        rprint("[dim]Could not fetch account balances[/dim]")


if __name__ == "__main__":
    app()
