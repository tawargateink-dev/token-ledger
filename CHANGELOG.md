# Changelog

All notable changes to TokenLedger are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

- Added a manual-payment order page (`landing/order.html`) as a fallback for customers who can't pay by card: PayPal, bank transfer, Cash Plus/Wafacash, and USDT, with one-click payment-proof email/WhatsApp.
- Switched all store copy to Gumroad only: Morocco is supported with MAD bank payouts and no Stripe is needed; Lemon Squeezy is closing.
- Made the site's “Get Pro” buttons fall back to the order page until a Gumroad URL is set.

Ideas: cost per git branch/task, self-hosted model "compute cost" mode, provider invoice import, cloud sync.

## [0.1.0] - 2026-12-17

First public release. MVP → sellable product.

### Core (local-first engine)

- Parse Claude Code JSONL transcripts, generic JSONL, and CSV exports
- Cost math with editable per-million-token rates and longest-prefix model matching
- Separate prompt-cache write/read token accounting
- Flag unknown models with `price_estimated` instead of silently guessing
- SQLite storage with `event_key` deduplication — re-scanning is safe
- CLI: `init`, `scan`, `summary`, `export`, `budget`, `pricing`, `serve`
- Web dashboard with KPI cards, daily spend chart, budget bar, and model/project/source breakdowns

### Phase 1 — usable by non-technical people

- 1-minute setup wizard at `/setup` (folder, budget, agent, import, skip)
- Pricing settings page at `/settings` (edit rates, add custom models, reset to built-ins)
- Friendly error messages instead of tracebacks, in both web and CLI
- Shared navigation, flash messages, responsive styling
- `install.sh`, `start.sh`, and optional `build_app.sh` (PyInstaller)
- Landing-page screenshots in `docs/screenshots/`

### Phase 2 — the sellable features

- Dependency-free PDF writer; free preview and full Pro report at `/report.pdf`
- HMAC-SHA256 signed Pro license keys, verified locally — no license server
- Budget alerts via Slack webhook or email/SMTP, at most once per level per month
- Month-end forecast (Pro only)
- Pro settings page `/pro` and CLI: `report`, `license`, `keygen`, `alerts`

### Phase 3 — launch

- Static marketing site in `landing/` with real screenshots and copy
- Single-file `landing/config.js` for all buy/download/support links
- 60-second demo video script in `docs/DEMO-SCRIPT.md`
- Ready-to-paste community launch posts in `docs/LAUNCH-POSTS.md`
- Store listing copy and key-delivery workflow in `docs/GUMROAD-PRODUCT.md`
- `keygen --batch N --out file.csv` for supplying your own keys to any store
- `LICENSE` (MIT) and this changelog

### Quality pass

- `docs/QA-REPORT.md`: five simulated clients (non-technical user, CLI user, agency lead, privacy skeptic, edge-case tester)
- **Fixed:** editing pricing now recalculates existing costs (`Database.reprice()`, plus `tokentrack reprice`)
- **Fixed:** rejected license keys no longer show a contradictory “Pro settings saved” message
- **Fixed:** “Send test alert” now uses the settings typed in the form
- **Fixed:** license errors now hint at a `TOKENLEDGER_LICENSE_SECRET` mismatch
- **Fixed:** pricing fields no longer show float artifacts like `0.800000011920929`

### Tests

- 22 unit tests covering pricing, ingest, dedupe, analytics, web routes, licensing, batch keys, repricing, PDF output, and alert throttling

[Unreleased]: https://github.com/tawargateink-dev/token-ledger/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/tawargateink-dev/token-ledger/releases/tag/v0.1.0
