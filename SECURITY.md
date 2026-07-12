# Security Policy

ffcopilot-cli handles your Finanzfluss Copilot login credentials and financial data. Please report security issues responsibly.

## Reporting a vulnerability

Open a [GitHub issue](https://github.com/wiestju/ffcopilot-cli/issues) for non-sensitive reports (e.g. a dependency with a known CVE). For anything that could expose credentials, tokens, or account data, please use GitHub's [private vulnerability reporting](https://github.com/wiestju/ffcopilot-cli/security/advisories/new) instead of a public issue.

## Scope

- `FF_EMAIL`/`FF_PASSWORD` are read from a local `.env` file and sent only to `hippoverse.finanzfluss.de` (Finanzfluss's own API).
- Access/refresh tokens are cached locally in `~/.ffcopilot/tokens.json`, written with owner-only file permissions.
- This project has no telemetry and does not transmit data to any third party besides Finanzfluss.

## Not in scope

This is an unofficial, community-built client using Finanzfluss Copilot's internal, undocumented API. Vulnerabilities in Finanzfluss's own backend are out of scope here — please report those directly to Finanzfluss.
