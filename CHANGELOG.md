# Changelog

All notable changes to this project are documented here. Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.1.0] - 2026-07-12

### Added
- Initial release: CLI commands for accounts, transactions, categories, labeling, inter-account transfer flagging, monthly reports, and category budgets.
- SQLite-backed offline cache (`ffcopilot sync`) for instant `report`/`budget` results.
- Token caching with automatic refresh and re-login fallback.
- 11 AI agent skills under `.claude/skills/` (agentskills.io format) for use with Claude Code and compatible agents.
