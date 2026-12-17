# QA report — five simulated clients

Run on 2026-12-17 against the real app. Each client had an isolated `TOKENLEDGER_HOME` and, for browser clients, their own server on a separate port. No mocked data except the bundled sample transcripts.

---

## Client 1 — Maya, non-technical freelancer

**Goal:** use the product with a browser only, no terminal.

| Step | Result |
|---|---|
| Open dashboard on first run | ✅ Friendly “Finish the 1-minute setup” banner |
| Click through to Setup | ✅ Three clear steps |
| Click “Use sample data”, set budget 42, choose Claude Code, import | ✅ “Imported 12 new rows from 12 usage events. You're all set!” |
| Dashboard after setup | ✅ $3.3317 spend, budget shows `$3.33 / $42.00`, banner gone |
| Edit a model price on Pricing page and save | ✅ “Saved pricing…” with no console errors |
| CSV link present | ✅ `/export.csv` |

**Verdict:** ✅ Pass. She can use the whole core flow without a terminal.

**Found:** editing a price did **not** change already-imported costs (see Finding 1).

---

## Client 2 — Dev, CLI power user

**Goal:** stay in the terminal; verify dedupe, custom pricing, exports, and gating.

| Step | Result |
|---|---|
| `init` | ✅ Created DB |
| `scan` twice | ✅ 12 new, then 0 new — dedupe works |
| `summary --days 30` | ✅ $3.3317, breakdown by model and project |
| `budget 25`, `export` | ✅ Budget set, 12 rows + header in CSV |
| Custom `pricing.json` with a private model | ✅ `tokentrack pricing` showed 30/150 override |
| `license` on free install | ✅ “Status: FREE” |
| `report` on free install | ✅ Valid 1-page PDF with FREE PREVIEW watermark |

**Verdict:** ✅ Pass.

---

## Client 3 — Sam, agency lead

**Goal:** Pro features — license, full PDF, forecast, alerts.

| Step | Result |
|---|---|
| Generate key with a custom secret, paste into app running **without** that secret | ❌ “Key is not valid.” + contradictory “Pro settings saved.” |
| Restart app with matching secret, paste same key | ✅ “Pro is unlocked…”, dashboard shows “Pro active” and forecast |
| `/report.pdf` | ✅ PRO REPORT, no free watermark, real model rows |
| Select Slack + target, click “Send test alert” without saving first | ❌ “No alert channel configured.” — it tested old saved settings |

**Verdict:** ✅ Happy path works; two UX bugs found (Findings 2 and 3).

---

## Client 4 — Priya, privacy skeptic

**Goal:** verify “no data leaves your machine”.

| Check | Result |
|---|---|
| Network requests on `/`, `/setup`, `/settings`, `/pro` | ✅ Only the local document and `/static/style.css` |
| External scripts / CDNs / fonts in templates | ✅ None |
| Landing page requests | ✅ Only local document, CSS, JS, and images |
| Outbound network code in Python | ✅ Only the opt-in Slack/email alert in `alerts.py` |

**Verdict:** ✅ Pass. The privacy claim is accurate.

---

## Client 5 — Alex, impatient edge-case tester

**Goal:** break it with bad input.

| Input | Result |
|---|---|
| Budget `-5` | ✅ Clamped to $0.00 |
| Budget `abc` | ✅ “Budget must be a number, like 50.” |
| Scan `/definitely/not/here` | ✅ Friendly “Couldn't find…” |
| Empty scan box | ⚠️ Message mentioned `TOKENLEDGER_SCAN_PATHS` jargon (Finding 5) |
| Pricing: invalid model name + negative price | ✅ Friendly validation error |
| Malformed license key | ⚠️ Rejected correctly, but again showed “Pro settings saved.” (Finding 2) |
| `?days=abc`, `?days=-999` | ✅ HTTP 200, falls back to 30 days |

**Verdict:** ✅ No crashes. Two polish issues found.

---

## Findings and fixes

### 1. Price edits didn't update existing costs — **fixed**

Costs were calculated once at import and stored. Editing pricing changed only future imports.

**Fix:** `Database.reprice()` recalculates all stored rows using the current pricing table. The Pricing page now calls it on save and on reset, and a `tokentrack reprice` command was added for CLI users.

### 2. Failed license key still showed “Pro settings saved.” — **fixed**

The page flashed an error for the bad key and then a success message for the other settings, which read as “it worked”.

**Fix:** success is now shown only when the key is accepted (or no key was submitted); otherwise it says “Other settings saved, but the license key was rejected.”

### 3. “Send test alert” ignored unsaved form values — **fixed**

It read the database instead of the channel/target the user had just typed.

**Fix:** alert settings are saved from the form before the test is sent.

### 4. Vague license error on secret mismatch — **fixed**

**Fix:** the message now hints: “check that TOKENLEDGER_LICENSE_SECRET matches the app's secret.”

### 5. Jargon in empty-scan message and float artifacts — **fixed**

**Fix:** the message now says “Paste a path above, or run Setup to choose one.” Pricing fields are rounded to 4 decimals, so `0.800000011920929` now shows as `0.8`.

---

## Regression check

After fixes: all 22 unit tests pass, including new tests for repricing, the Pro-page message, test-alert saving, and the improved key error.
