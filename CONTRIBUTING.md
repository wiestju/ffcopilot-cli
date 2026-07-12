# Contributing

Pull requests are welcome. This is an unofficial, reverse-engineered client for Finanzfluss Copilot, so please keep changes focused and avoid depending on undocumented API behavior beyond what's already established in `src/ffcopilot/api/`.

## Setup

```bash
git clone https://github.com/wiestju/ffcopilot-cli
cd ffcopilot-cli
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -e ".[dev]"
pre-commit install            # runs ruff + gitleaks automatically on commit
cp .env.example .env          # fill in your own Finanzfluss credentials
```

## Before opening a PR

```bash
ruff check .
mypy src/
pytest tests/ -m "not integration" -v
```

Integration tests (`pytest tests/ -m integration`) hit the live Finanzfluss API and require valid credentials in `.env` — they aren't required to pass for a PR, but are useful if you're changing `src/ffcopilot/api/`.

## Adding an AI agent skill

Skills live in `.claude/skills/<name>/SKILL.md` and follow the [agentskills.io](https://agentskills.io) format: YAML frontmatter with `name` + `description`, then a body of CLI invocations and interpretation guidance. Keep examples generic — no real account data, transaction IDs, or third-party platform names tied to a specific person.
