# 60-second demo video script

**Goal:** show a real problem, a real screen, and one clear next step. No acting needed — record your screen and read the narration.

**Length:** 60–75 seconds. **Resolution:** 1080p. **Browser zoom:** 125% (makes text readable in a small video).

**Recording tool (pick one, all free):**
- Windows: OBS Studio
- macOS: QuickTime (File → New Screen Recording)
- Browser-only: ScreenPal / Loom free tier

**Before recording:**
1. Start the dashboard: `./start.sh` → open `http://127.0.0.1:7860`
2. Import demo data once: `../.venv/bin/python -m tokentrack scan --path examples/sessions`
3. Hide bookmarks bar and any open tabs. Clear the license key on the Pro page so you show the free → unlock moment.
4. Turn off notifications / do not disturb.
5. Chrome incognito window looks cleanest.

---

## Shot list (read the narration column out loud)

| Time | Say this | Show / do this |
|---|---|---|
| 0:00–0:05 | “Ever wonder what your AI coding agent actually cost you last month?” | **Dashboard** already loaded. Slowly move mouse across the “Estimated spend” card. |
| 0:05–0:11 | “I built TokenLedger to answer that — and it runs entirely on your machine. No account, no uploads.” | Point at the footer text: “local-first, your logs stay on this machine.” |
| 0:11–0:20 | “Setup takes a minute: pick your log folder, set a budget, hit import.” | Click **Setup** tab. Click the **“Use sample data”** chip, type `50` in budget, click **Finish setup & import**. |
| 0:20–0:30 | “Now I can see spend by day, by model, and by project. Cache hits are counted too, so the numbers match how providers bill.” | Back on **Dashboard**. Move mouse over the daily bars (tooltips appear), then scroll to **By model** and **By project** tables. |
| 0:30–0:38 | “Prices are editable right in the browser — no config files. Unknown models get flagged instead of silently miscounted.” | Click **Pricing** tab. Change one input price value and click **Save pricing**. Show the green success message. |
| 0:38–0:48 | “The free version is genuinely useful. Pro adds full PDF reports, a month-end forecast, and budget alerts to Slack or email.” | Click **Pro** tab. Show the locked banner, paste a test key, click **Save settings**. Then click **Preview PDF report**. |
| 0:48–0:56 | “One-time forty-nine dollars. The key is checked locally — there’s no license server, and your logs never leave your computer.” | Show the PDF report scrolling in the browser. Point at “PRO REPORT” header. |
| 0:56–1:03 | “Free version’s in the description. Let me know what would make you pay for it.” | Return to the dashboard. Hold for 2 seconds. End. |

---

## Narration-only version (teleprompter)

> Ever wonder what your AI coding agent actually cost you last month?
>
> I built TokenLedger to answer that — and it runs entirely on your machine. No account, no uploads.
>
> Setup takes a minute: pick your log folder, set a budget, hit import.
>
> Now I can see spend by day, by model, and by project. Cache hits are counted too, so the numbers match how providers bill.
>
> Prices are editable right in the browser — no config files. Unknown models get flagged instead of silently miscounted.
>
> The free version is genuinely useful. Pro adds full PDF reports, a month-end forecast, and budget alerts to Slack or email.
>
> One-time forty-nine dollars. The key is checked locally — there's no license server, and your logs never leave your computer.
>
> Free version's in the description. Let me know what would make you pay for it.

---

## Editing tips

- **Cut the dead air.** Pause between shots while recording, then trim in the editor.
- **Add one text overlay** at 0:00: “Local-first AI cost tracker”. Nothing else.
- **Zoom in on the mouse clicks** — use your editor's “crop/zoom” at 0:13 (setup) and 0:42 (license key).
- **Keep the PDF shot short.** 6–8 seconds is enough; people just need to see it exists.
- **Caption it.** Many people watch muted. YouTube auto-captions work, or add text manually.
- **Thumbnail:** use `docs/screenshots/01-dashboard.jpeg` with 4 large words: “WHAT CLAUDE COSTS”.

## Where each screenshot goes

| File | Use it for |
|---|---|
| `docs/screenshots/01-dashboard.jpeg` | Thumbnail, hero image, Reddit post |
| `docs/screenshots/02-setup.jpeg` | Landing page step 1, carousel |
| `docs/screenshots/03-settings.jpeg` | Landing page step 2 |
| `docs/screenshots/04-pro.jpeg` | Landing page step 3, Pro tweet |

## Generate a test key for the video

```bash
../.venv/bin/python -m tokentrack keygen --email demo@example.com
```

Copy the printed `TL-PRO-...` value and paste it during the 0:38 shot. Use a fake email — it's only for the recording.
