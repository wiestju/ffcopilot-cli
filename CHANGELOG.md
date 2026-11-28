# Changelog

All notable changes to this project are documented here. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- `ffcopilot portfolio`: every position with live market value, cost and return, plus net worth. Uses `/api/v1/investments`, the endpoint the web dashboard reads depot values from.

### Fixed
- `accounts` showed 0 for depots and material assets; it now fills in the market value of their positions.
- `accounts` and `status` failed with 404: Finanzfluss moved the accounts endpoint from `/api/v1` to `/api/v4`.
- `label` rejected user-created category slugs such as `285216_extra_119268`.
- `report` counted every incoming payment as income and every security purchase as an expense. It now classifies by category: income is everything under `INCOME`, money put aside (`SAVING_AND_INVESTING`) is shown separately, and refunds or reimbursements lower the expense they belong to. The online report syncs the month first, because the transaction list carries no category.
- Unit tests no longer read the real `~/.ffcopilot/data.db`.
- Docs and examples used the nonexistent slug `FOOD_AND_GROCERIES`; it is `FOOD_AND_BEVERAGES`.

## [0.1.0] - 2026-07-12

### Added
- Initial release: CLI commands for accounts, transactions, categories, labeling, inter-account transfer flagging, monthly reports, and category budgets.
- SQLite-backed offline cache (`ffcopilot sync`) for instant `report`/`budget` results.
- Token caching with automatic refresh and re-login fallback.
- 11 AI agent skills under `.claude/skills/` (agentskills.io format) for use with Claude Code and compatible agents.
