# TokenLedger

**Local-first cost tracking for AI coding agents.** Scan Claude Code (and generic) transcripts, compute spend per model/project, set budgets, and export reports. Your logs never leave your machine.

Built as the MVP of digital product idea #3: *AI coding cost & token tracker*.

### Live links

- **Source code:** <https://github.com/tawargateink-dev/token-ledger>
- **Website:** <https://token-ledger-tau.vercel.app>

## What it does

- Parses Claude Code JSONL transcripts (`~/.claude/projects/...`), generic JSONL, and CSV exports
- Calculates cost per request using editable per-million-token pricing
- Handles prompt caching (cache write / cache read tokens) correctly
- SQLite storage with deduplication (re-scanning is safe)
- Web dashboard + CLI + CSV export
- Monthly budget with progress tracking
- Flags unknown models that used fallback pricing

## Quick start (easiest)

```bash
cd token-ledger
./install.sh     # creates .venv, installs Flask, initializes your database
./start.sh       # opens the dashboard
```

Open <http://127.0.0.1:7860>. On first run you’ll see a **1-minute setup wizard**: pick a log folder, set a budget, choose your agent, and import.

Manual route (if you prefer):

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m tokentrack init
python -m tokentrack scan --path examples/sessions
python -m tokentrack summary --days 30
python -m tokentrack serve
```

To scan your real Claude Code data instead:

```bash
python -m tokentrack scan                 # scans ~/.claude/projects
python -m tokentrack scan --path /path/to/logs --source claude-code
```

## CLI reference

| Command | Purpose |
|---|---|
| `tokentrack init` | Create `~/.tokenledger/` with DB and editable `pricing.json` |
| `tokentrack scan [--path P] [--source S]` | Import usage events (repeat `--path` for multiple) |
| `tokentrack summary [--days N]` | Terminal summary by model/project |
| `tokentrack export [--out file.csv] [--days N]` | CSV export |
| `tokentrack budget [amount]` | Set or view the monthly budget |
| `tokentrack pricing` | Show active pricing table |
| `tokentrack reprice` | Recalculate stored costs after editing pricing |
| `tokentrack report [--out file.pdf] [--days N]` | Export a PDF report (free preview / Pro full) |
| `tokentrack license [key]` | View Pro status or activate a license key |
| `tokentrack keygen [--email X] [--expires YYYY-MM-DD] [--batch N] [--out F.csv]` | Seller-only: generate one Pro key or a batch for your store |
| `tokentrack alerts [--test]` | Check/send budget alerts |
| `tokentrack serve [--port N]` | Launch the dashboard |

## Phase 1 — made for non-technical users

- **Setup wizard** at `/setup`: folder, budget, agent type, and import in one place
- **Pricing settings page** at `/settings`: edit model rates in the browser, add custom models, reset to built-ins
- **Friendly errors**: bad paths say what to check instead of showing a traceback
- **Install scripts**: `./install.sh` and `./start.sh`
- **Desktop build script**: `./build_app.sh` (needs `pyinstaller`) for a double-clickable `.exe`/`.app`
- **Screenshots** for your landing page / Gumroad listing:

| Page | Screenshot |
|---|---|
| Dashboard | `docs/screenshots/01-dashboard.jpeg` |
| Setup wizard | `docs/screenshots/02-setup.jpeg` |
| Pricing settings | `docs/screenshots/03-settings.jpeg` |
| Pro / license / alerts | `docs/screenshots/04-pro.jpeg` |

## Pricing

Built-in rates live in `tokentrack/pricing.py`. You can now edit them at **http://127.0.0.1:7860/settings** — no JSON editing needed. Advanced users can still write `~/.tokenledger/pricing.json`:

```json
{
  "models": {
    "claude-sonnet-4-5": {"input": 3.0, "output": 15.0, "cache_write": 3.75, "cache_read": 0.3},
    "my-private-model": {"input": 0.5, "output": 2.0},
    "default": {"input": 1.0, "output": 4.0}
  }
}
```

Model names are matched exactly first, then by longest prefix (so `claude-sonnet-4-5-20250929` resolves to `claude-sonnet-4-5`). Rates are **USD per 1M tokens**. Verify prices against your provider before using for billing.

## Phase 2 — the sellable features

**Free:** local CLI + dashboard, editable pricing, CSV export, **PDF preview**, teaser forecast.

**Pro (unlocked by a license key):**
- **Full PDF report** — all models, projects, and recent activity (`/report.pdf`)
- **Budget alerts** — Slack webhook or email/SMTP, once per threshold per month
- **Month-end forecast** — average daily spend projected to the end of the month
- Everything in Free

### License keys

Keys are signed with HMAC-SHA256 and checked locally — no license server needed.

```bash
# You (the seller) generate a key:
tokentrack keygen --email buyer@example.com --expires 2027-12-31

# Customer pastes it into the Pro page (or CLI):
tokentrack license TL-PRO-eyJwbGFuIjoicHJvIiwi...
```

**Before selling:** set a private secret so customers can’t generate their own keys:

```bash
export TOKENLEDGER_LICENSE_SECRET="a-long-random-secret-only-you-know"
```

Use the same secret when running `keygen` and when running the app. Keys generated with the default demo secret are for testing only.

### Still on the roadmap (Phase 3+)

- Cloud sync & cross-device dashboards
- Team budgets, seats, and per-member cost attribution
- Provider billing import (OpenAI/Anthropic invoices)
- “Which agent/project caused the spike?” exception reports
- Hosted MCP server so Claude can answer “how much did I spend this week?”

## Phase 3 — landing page & getting paid

A ready-to-host static site lives in `landing/`. It uses the real dashboard screenshots and has all the copy written for you.

### 1. Preview it on your computer

```bash
cd landing
python3 -m http.server 8899
```

Open <http://127.0.0.1:8899>. Click around. Until you set `buyPro`, every “Get Pro” button leads to the manual order page, so nothing is a dead link.

### 2. Set your links (edit ONE file)

Open `landing/config.js` in any text editor and replace the `PLACEHOLDER_...` values:

```js
window.TOKENLEDGER_CONFIG = {
  buyPro: "https://your-store.com/tokenledger-pro",  // your Gumroad page
  buyFree: "https://github.com/you/token-ledger",   // free download
  github: "https://github.com/you/token-ledger",
  demoVideo: "https://youtu.be/your-video-id",      // optional
  email: "you@example.com",
  manualOrder: "order.html",                        // fallback page
  manual: {                                         // optional, fill only what you accept
    paypal: "you@paypal.example",
    bankName: "Your bank", bankAccount: "…", bankRib: "…",
    cashPlus: "06…", usdt: "TQ…", whatsapp: "+2126…"
  }
};
```

Save, refresh the page, and the buttons now go to your links. **You don’t need to touch `index.html` or `styles.css`.**

### 3. Create the payment product

1. Make a free account on **Gumroad** (works from Morocco — no Stripe needed; payouts arrive in MAD to your bank).
2. Add a product: name “TokenLedger Pro”, price **$49 one-time**.
3. Copy the product URL into `buyPro` in `config.js`.
4. Generate **your own** keys and give them to buyers (see below).

> **Important:** your store's built-in license keys use a different format and **will not work**. TokenLedger keys must be created by our own `keygen` command:
>
> ```bash
> export TOKENLEDGER_LICENSE_SECRET="a-long-random-secret-only-you-know"
> ../.venv/bin/python -m tokentrack keygen --batch 25 --out tokenledger-keys.csv
> ```
>
> Import that CSV into your store's license-key option, or email a key to each buyer manually. Buyers paste the `TL-PRO-...` key into the app's **Pro** tab. No server needed on your side.
>
> Always use the **same secret** when generating keys. A key made with a different secret won't unlock.

The full store listing copy and key-delivery details are in `docs/GUMROAD-PRODUCT.md`.

#### Manual payment fallback (Morocco / no card)

`landing/order.html` is a ready-made order page for people who can't pay by card. It lists only the methods you actually fill in — PayPal, bank transfer, Cash Plus/Wafacash, USDT — and hides the rest automatically. It also creates pre-filled email and WhatsApp messages so buyers can send payment proof in one click.

- Until `buyPro` is set, the site's “Get Pro” buttons go to this page.
- Once `buyPro` is set, Gumroad becomes the main button and this page stays linked from the pricing section and FAQ.
- You still email the same `TL-PRO-...` key by hand. This is slower than Gumroad but costs nothing to set up.

### 4. Put the page online (free)

Pick one:

- **GitHub Pages:** push `landing/` contents to a repo, then Settings → Pages → Source: `main` / root. Your site is at `https://yourname.github.io/reponame`.
- **Netlify:** go to <https://app.netlify.com/drop> and drag the `landing` folder onto the page. Done — instant URL.
- **Cloudflare Pages:** similar drag-and-drop, also free.

No backend, no database, no monthly fee for hosting a static site.

### 5. Launch assets (already written for you)

| File | What's inside |
|---|---|
| `docs/DEMO-SCRIPT.md` | Shot-by-shot 60-second video script, narration-only teleprompter version, and recording tips |
| `docs/LAUNCH-POSTS.md` | Ready-to-paste posts for r/SideProject, Indie Hackers, r/ClaudeAI, r/LocalLLaMA, X, Show HN, and Product Hunt |
| `docs/GUMROAD-PRODUCT.md` | Store listing copy, FAQ, and the correct license-key delivery workflow |
| `docs/QA-REPORT.md` | Five simulated clients, what each found, and the fixes |

Both use the real app screens and are honest about estimates vs. invoices.

### 6. Launch checklist

- [ ] Buy buttons go to a real payment page
- [ ] GitHub link works
- [ ] Support email works
- [ ] 60-second demo video recorded using `docs/DEMO-SCRIPT.md`
- [ ] Private license secret set on your machine
- [ ] One test purchase made — confirm the key unlocks Pro
- [ ] Posts published on **different days** using `docs/LAUNCH-POSTS.md`
- [ ] Every comment replied to — especially the skeptical ones

### Landing page files

| File | What it is |
|---|---|
| `landing/index.html` | The page content (headline, features, pricing, FAQ) |
| `landing/styles.css` | How it looks |
| `landing/config.js` | **The only file you edit** — your links |
| `landing/assets/` | The 4 screenshots from `docs/screenshots/` |

## Publish to GitHub + Vercel

Yes — the project is ready for both. The free core is MIT-licensed, and the landing page is a static site, which Vercel hosts for free.

### 1. Put the code on GitHub

This folder is already a git repo (initialized locally). From inside `token-ledger`:

```bash
# Tell git who you are (once per computer):
git config user.name "tawargateink-dev"
git config user.email "you@example.com"

git add .
git commit -m "TokenLedger v0.1.0 - local-first AI cost tracker"
```

Then:

1. Go to <https://github.com/new>.
2. Repository name: `token-ledger`. Description: “Local-first cost tracking for AI coding agents”.
3. Leave **“Add a README file”**, **“.gitignore”**, and **“license”** unchecked — this repo already has all three.
4. Create the repository, then copy the two commands GitHub shows:

```bash
git remote add origin https://github.com/tawargateink-dev/token-ledger.git
git branch -M main
git push -u origin main
```

Refresh the GitHub page — your code is online. The badge/screenshot in the README will render automatically.

> **Safety:** `.gitignore` already excludes your virtualenv, databases, CSV exports, `.env` files, and `tokenledger-keys.csv`. Never commit license keys or your `TOKENLEDGER_LICENSE_SECRET`.

### 2. Put the website on Vercel

1. Make a free account at <https://vercel.com/signup> using your GitHub account.
2. Click **Add New… → Project**.
3. Import the `token-ledger` repository.
4. Vercel will detect `vercel.json` at the root. It deploys the `landing/` folder with no build step.
5. Click **Deploy**. In about 30 seconds you get a URL like `https://token-ledger.vercel.app`.

`vercel.json` contains:

```json
{
  "framework": null,
  "buildCommand": "",
  "outputDirectory": "landing"
}
```

So there is nothing to configure in the Vercel dashboard.

### 3. Connect the two

Edit `landing/config.js` with your real URLs:

```js
github: "https://github.com/tawargateink-dev/token-ledger",
buyPro: "https://your-store.com/tokenledger-pro",
```

Then commit and push again, and redeploy the site:

```bash
vercel --prod --yes
```

> The Vercel project is already linked locally (`.vercel/project.json`). To make pushes deploy *automatically*, add a GitHub Login Connection at <https://vercel.com/account/settings> and run `vercel git connect`. Until then, the one command above is all it takes.

```bash
git add landing/config.js
git commit -m "Add real links"
git push
```

Optional: add a custom domain in Vercel → Settings → Domains (e.g. `tokenledger.yourdomain.com`). It's free with HTTPS.

### Alternatives

- **GitHub Pages:** repo → Settings → Pages → Source `main` / `docs` won't work here because the site is in `landing/`. Use Vercel, or copy `landing/*` into a `docs/` folder.
- **Netlify:** drag the `landing` folder onto <https://app.netlify.com/drop> — no git needed.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Layout

```
tokentrack/
  cli.py          argparse CLI
  config.py       ~/.tokenledger paths
  pricing.py      rates + cost math
  ingest.py       JSONL/CSV parsers
  store.py        SQLite storage
  analytics.py    summaries, charts, budgets
  web.py          Flask dashboard
  templates/      base.html, dashboard.html, setup.html, settings.html, pro.html
  static/         style.css
  licensing.py    signed Pro license keys
  reports.py      dependency-free PDF writer
  alerts.py       Slack/email budget alerts
examples/         sample transcripts + pricing example
docs/screenshots/ landing-page images
landing/          static marketing site (index.html, styles.css, config.js, assets/)
tests/            unittest suite (22 tests)
install.sh        one-command setup
start.sh          one-command launch
build_app.sh      optional PyInstaller build
LICENSE           MIT license
CHANGELOG.md      release history
```
