# Ready-to-paste launch posts

**Before you post any of these:**
1. Replace every `[YOUR LINK]` with the real URL from `landing/config.js`.
2. Post them on **different days** — all at once looks like spam.
3. Reply to **every** comment, especially the skeptical ones. That's where trust is built.
4. Ask the question at the end and actually listen to the answers.

Order I'd use: r/SideProject → Indie Hackers → r/ClaudeAI → X → r/LocalLLaMA → Show HN → Product Hunt.

---

## 1. r/SideProject

**Title:** I built a local-first tracker that shows what Claude Code actually costs me

**Body:**

> I got tired of guessing what my AI coding habit was costing, so I built TokenLedger.
>
> It reads my Claude Code transcript files, calculates spend per model / project / day, and shows it in a local dashboard. Everything stays on my machine — no account, no uploads, no telemetry.
>
> What it does:
> - Parses Claude Code JSONL (plus generic JSONL and CSV)
> - Handles cached tokens separately so the math matches provider billing
> - Editable pricing table — unknown models get flagged rather than silently guessed
> - SQLite with dedupe, so re-scanning is safe
> - CSV export, monthly budget bar, and a PDF report
>
> Free core is on GitHub: [YOUR LINK]
>
> There's also a $49 one-time Pro tier (full PDF reports, Slack/email budget alerts, forecast). The license key is verified locally — no license server.
>
> Honest caveat: these are **estimates** based on rates you can edit, not invoices. I use my provider bill for the final number.
>
> Built with Python + Flask + SQLite. Started as an MVP and spent a few rounds making it usable by people who don't read code (setup wizard, settings page, friendly errors).
>
> **What feature would make you actually pay for something like this?** I'm deciding what to build next and would rather ask than guess.

---

## 2. Indie Hackers

**Title:** I turned a weekend script into a $49 product — here's the boring stuff that mattered

**Body:**

> **The idea:** developers using Claude Code daily have no idea what they spend until the invoice arrives. I wanted a local-first tracker, so I built one.
>
> **The product:** TokenLedger reads local transcripts, computes cost per model/project/day, and shows a dashboard. Free core, one-time $49 Pro for PDF reports, alerts, and forecasts.
>
> Link: [YOUR LINK]
>
> **What actually moved the needle (not the code):**
>
> 1. **A setup wizard.** My mother couldn't use v1. Adding “pick folder → set budget → import” mattered more than any feature.
> 2. **A settings page instead of a JSON file.** People will not hand-edit config files. They will edit numbers in a table.
> 3. **Friendly errors.** `Couldn't find that folder` instead of a stack trace. Same code, different perceived quality.
> 4. **Screenshots from the real app.** Not mockups. The landing page uses four actual screenshots.
> 5. **Local license keys.** HMAC-signed keys checked offline meant I never had to build accounts, a license server, or a database. That saved weeks.
>
> **Distribution plan:** a static landing page on Netlify (free), Gumroad for payment + license keys, then r/ClaudeAI and r/SideProject. No ads.
>
> **Where I'm at:** product is done, payment page is live, first real customer not yet. If you've launched a dev tool before — what was the thing you wish you'd done earlier?

---

## 3. r/ClaudeAI

> **Read this first:** this community is strict about self-promotion. Lead with the tool and the caveat, keep the link secondary, and don't post the same day as elsewhere.

**Title:** Free local tool I made to see Claude Code spend by model, project, and day

**Body:**

> Sharing something I built for myself in case it's useful to others.
>
> TokenLedger reads your local Claude Code transcript files and shows estimated spend — total, by model, by project, and per day. It handles cache read/write tokens separately, and lets you edit the per-model rates if they differ from what you're being billed.
>
> It's fully local (Python + Flask + SQLite). Nothing is uploaded, there's no account, and no API key is needed.
>
> Repo: [YOUR LINK]
>
> Two things I want to be clear about:
> - The numbers are **estimates** from rates you can edit — not your actual invoice. I only trust the provider bill for billing.
> - Unknown models are flagged with `price_estimated` so you know when a number is a guess.
>
> There's an optional one-time Pro tier for PDF reports and budget alerts, but the local tracker, dashboard, pricing editor, and CSV export are free and stay free.
>
> I'm curious: for those of you watching your Claude spend — what would you want to see that this doesn't show yet? Cost per git branch? Per task? Alerts before you cross a threshold?

---

## 4. r/LocalLLaMA

**Title:** Local-only tool to track AI coding agent costs (no telemetry, SQLite, editable pricing)

**Body:**

> Made a small local-first tool for tracking what coding agents cost. Figured it fits here since it never phones home.
>
> - Reads Claude Code JSONL transcripts, generic JSONL, or CSV
> - Stores everything in a local SQLite DB with event-key dedupe
> - Calculates cost per model/project/day, with separate cache read/write accounting
> - Pricing is built in but fully editable — you can add private/self-hosted models with your own rates
> - Web dashboard on localhost, CLI, CSV export, and a locally-generated PDF report
> - No API keys, no network calls, no accounts
>
> Code: [YOUR LINK]
>
> Free core is MIT. There's an optional Pro license for alerts and full PDF exports, verified locally with an HMAC key (no license server).
>
> Question for the group: does anyone track costs for self-hosted or open-weight models? I'd like to add a “compute cost” mode (GPU-hours / electricity) if there's interest.

---

## 5. X / Twitter (3-post thread)

**Post 1:**
> I got tired of being surprised by my AI coding bill.
>
> So I built TokenLedger: a local-first tracker that shows spend by model, project, and day.
>
> No account. No uploads. No API keys.
>
> [attach `01-dashboard.jpeg`]

**Post 2:**
> How it works:
>
> • reads your local Claude Code transcripts
> • counts cached tokens separately
> • editable pricing (unknown models get flagged)
> • SQLite + dedupe, so re-scans are safe
> • setup wizard takes ~1 minute
>
> Free core: [YOUR LINK]
> [attach `02-setup.jpeg`]

**Post 3:**
> Pro ($49 once, no subscription) adds full PDF reports, Slack/email budget alerts, and a forecast. The license key is checked locally — no server.
>
> Prices are estimates, not invoices. I say that on the landing page too.
>
> What would make you pay for a tool like this?
> [YOUR LINK]

---

## 6. Show HN (Hacker News)

**Title:** Show HN: TokenLedger – local-first cost tracker for AI coding agents

**Comment:**

> Hi HN — I built this because I had no idea what my daily Claude Code usage was costing until the monthly bill arrived.
>
> TokenLedger parses local transcript files (Claude Code JSONL, generic JSONL, CSV), computes estimated spend per model / project / day, and stores it in SQLite with dedupe. It accounts for prompt-cache read/write tokens separately. Pricing rates are editable in the browser and unknown models are flagged.
>
> It runs fully locally: Python + Flask, dashboard on localhost, no telemetry, no accounts, no API keys.
>
> GitHub: [YOUR LINK]
> Live demo page: [YOUR LINK]
>
> Free core (dashboard, CLI, CSV, pricing editor) is MIT. Pro is a $49 one-time key that unlocks full PDF reports, budget alerts, and a forecast; keys are HMAC-signed and verified offline, so there's no license server.
>
> The estimates are only as good as the rates you configure — I treat them as trends, and use the provider invoice for billing. I'd love feedback on the parsing logic and on what breakdowns would actually be useful.

---

## 7. Product Hunt

**Tagline (60 chars max):**
> Know what your AI coding agents cost — locally

**Description:**
> TokenLedger reads your local AI coding transcripts and shows estimated spend by model, project, and day. No account, no uploads, no telemetry. Free core, with an optional one-time Pro upgrade for PDF reports and budget alerts.

**Maker's first comment:**
> Hey Product Hunt 👋
>
> I built TokenLedger after getting surprised by my own Claude Code bill. There was no simple way to see where the tokens were going without uploading my logs somewhere.
>
> So it's local-first by design: Python + Flask + SQLite, dashboard on localhost, nothing leaves your machine. It reads Claude Code transcripts, calculates cost per model/project/day, keeps cache accounting separate, and lets you edit every rate.
>
> The free version does the tracking, dashboard, and CSV export. Pro is $49 once for full PDF reports, budget alerts, and a forecast — the key is checked locally, so there's no license server.
>
> I'd especially love feedback on two things: (1) what breakdowns would you actually use, and (2) how do you track costs for self-hosted models? Thanks for taking a look.

---

## Follow-up template (for any skeptical comment)

> Totally fair question. The numbers are estimates from editable rates, not your invoice — I say that on the site too. The value for me is spotting trends and catching spikes early; for billing I use the provider dashboard. Nothing is uploaded anywhere, so if you don't trust the math you can edit every rate or just use the CSV export.
