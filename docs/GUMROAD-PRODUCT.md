# Gumroad product listing

> **Selling from Morocco?** You do **not** need Stripe. Gumroad is the merchant of record: it accepts cards, handles taxes, and pays you out to a Moroccan bank account in MAD (listed in Gumroad's own payout help). Lemon Squeezy is the opposite — it closed new store signups and stops processing payments on **31 March 2027**. Don't build on Lemon Squeezy.

Everything below is ready to copy into your store. Replace `[YOUR LINK]` and `[YOUR EMAIL]`.

---

## Product setup

| Field | Value |
|---|---|
| **Name** | TokenLedger Pro — AI coding cost tracker |
| **Price** | $49 USD, one-time (no subscription) |
| **Type** | Digital product / software license |
| **Short description** | Local-first tracker for Claude Code spend. Full PDF reports, budget alerts, and forecasts. |
| **Cover image** | Use `docs/screenshots/01-dashboard.jpeg` and add 4 large words: “KNOW WHAT CLAUDE COSTS” |

---

## Long description (paste this)

> **Stop being surprised by your AI coding bill.**
>
> TokenLedger is a local-first cost tracker for people who use AI coding agents every day. It reads your local transcripts and shows exactly where your tokens and dollars go — by model, by project, and by day.
>
> **Your logs never leave your computer.** No account, no upload, no API keys, no telemetry.
>
> ### This is the Pro upgrade
>
> The free core (dashboard, CLI, pricing editor, CSV export) stays free forever. Pro adds the things that make the data actually useful:
>
> - **Full PDF reports** — every model, project, and recent activity, cleanly formatted for your team, clients, or monthly review
> - **Budget alerts** — one Slack or email warning when you cross your threshold, and one when you go over. No spam.
> - **Month-end forecast** — “at $X/day you'll spend $Y this month”, so you can act before the invoice
> - **12 months of updates**
>
> ### How it works
>
> 1. Download the app (Windows, macOS, or Python)
> 2. Run the 1-minute setup: pick your log folder, set a budget, import
> 3. Paste your `TL-PRO-...` license key into the **Pro** tab
>
> That's it. The key is checked locally — there is no license server and no online activation.
>
> ### What it tracks
>
> - Claude Code transcript files, generic JSONL, and CSV exports
> - Cost per model, project, source, and day
> - Prompt-cache write and read tokens, counted separately
> - Editable pricing for every model — unknown models are flagged instead of silently guessed
> - Monthly budget with a progress bar
> - SQLite storage with dedupe, so re-scanning is safe
>
> ### An honest note about accuracy
>
> The numbers are **estimates** based on pricing rates you can edit. They're excellent for spotting trends and catching spikes early. For billing, always use your provider's invoice. If a model's rate looks wrong, you can fix it in the browser in ten seconds.
>
> ### Who this is for
>
> Solo developers and small teams using Claude Code, Codex CLI, OpenCode, or similar tools who want to know what they're spending before the bill arrives.
>
> ### Questions?
>
> Email [YOUR EMAIL]. I reply to everything.
>
> Free version and source code: [YOUR LINK]

---

## FAQ (add these to your store's FAQ section)

**Does it send my code or logs anywhere?**
No. TokenLedger runs entirely on your computer. There is no account, no upload, and no telemetry. That's the whole point.

**Do I need a subscription?**
No. This is a one-time $49 license. The free version keeps working forever, and you keep the Pro features even after the 12-month updates window ends.

**Do I need an API key?**
No. It reads local transcript files. It never calls an AI provider.

**What if the numbers don't match my invoice?**
Rates are editable. Check the Pricing tab and adjust any model to match what your provider charges. The estimate is a trend tool, not a billing system.

**Can I use it on two computers?**
Yes — there's no activation limit. The key is yours. Please don't share it publicly.

**What's the refund policy?**
14 days, no questions asked. Email [YOUR EMAIL].

---

## IMPORTANT: delivering the license key

Your store's **built-in** license keys will NOT work. TokenLedger keys have a special signed format (`TL-PRO-...`) that only your own `keygen` command can create.

Generate your own batch **before** publishing:

```bash
cd "Documents/Default Project/token-ledger"
export TOKENLEDGER_LICENSE_SECRET="a-long-random-secret-only-you-know"

../.venv/bin/python -m tokentrack keygen --batch 25 --out tokenledger-keys.csv
```

This writes `tokenledger-keys.csv` with columns `key,id,expires`. Then pick the option your store supports:

- **Import your own keys** — most stores have a “license keys → import / upload CSV” option. Upload that CSV and the store will hand one key to each buyer.
- **No import option** — add the keys as a hidden text file or paste a key into the delivery message and email it to each buyer manually. Fine for your first customers.

Either way, the buyer gets a `TL-PRO-...` key that our app accepts.

**Keep two things safe:**
1. `TOKENLEDGER_LICENSE_SECRET` — anyone with it can generate Pro keys.
2. `tokenledger-keys.csv` — these are the keys you sold.

**Use the same secret every time you generate keys.** A key made with a different secret won't unlock the app.

> Test the full loop before launch: generate one key, paste it into the Pro tab, and confirm Pro unlocks. Then buy your own product and make sure the delivered key unlocks too.
