from __future__ import annotations

import csv
import io
import json
import os
import re
from datetime import date, timedelta
from pathlib import Path

from flask import Flask, Response, flash, redirect, render_template, request, url_for

from . import __version__, config
from .alerts import maybe_send_alerts, send_alert
from .analytics import breakdown, budget_status, daily_series, forecast, summary
from .ingest import scan_path
from .licensing import is_pro, set_key
from .pricing import load_pricing
from .reports import build_report_pdf
from .store import Database

PAGE = Path(__file__).parent
MODEL_NAME_RE = re.compile(r"^[a-z0-9._:\-/]+$")


def create_app(db_path: str | Path | None = None) -> Flask:
    app = Flask(
        __name__,
        template_folder=str(PAGE / "templates"),
        static_folder=str(PAGE / "static"),
    )
    app.secret_key = os.environ.get("TOKENLEDGER_SECRET", "local-tokenledger-key")
    db = Database(db_path or config.db_path())
    db.initialize()

    def since_for(days: int) -> str:
        return (date.today() - timedelta(days=days - 1)).isoformat()

    def setup_done() -> bool:
        return db.get_setting("setup_done", "0") == "1"

    @app.route("/")
    def index():
        try:
            days = int(request.args.get("days", 30))
        except ValueError:
            days = 30
        if days not in {7, 30, 90, 365}:
            days = 30

        rows = db.rows(since=since_for(days))
        stats = summary(rows)
        series = daily_series(rows, days)
        max_cost = max((d["cost"] for d in series), default=0) or 1.0
        tick_every = max(1, len(series) // 8)
        for day in series:
            day["height"] = max(2.0, day["cost"] / max_cost * 100)

        budget = float(db.get_setting("monthly_budget", "0") or 0)
        budget_info = budget_status(summary(db.rows(since=since_for(30)))["cost"], budget)

        pro = is_pro(db)
        if pro:
            try:
                for message in maybe_send_alerts(db):
                    flash(message, "success")
            except Exception:
                pass  # alerts never break the dashboard

        return render_template(
            "dashboard.html",
            version=__version__,
            setup_done=setup_done(),
            pro=pro,
            forecast_data=forecast(rows, budget, days) if pro else None,
            days=days,
            stats=stats,
            series=series,
            tick_every=tick_every,
            by_model=breakdown(rows, "model"),
            by_project=breakdown(rows, "project"),
            by_source=breakdown(rows, "source"),
            recent=rows[:15],
            budget=budget_info,
            sources=db.sources(),
        )

    @app.route("/setup", methods=["GET", "POST"])
    def setup():
        if request.method == "POST":
            paths = [Path(p).expanduser() for p in (request.form.get("path") or "").splitlines() if p.strip()]
            budget_raw = (request.form.get("budget") or "0").replace("$", "").strip()
            try:
                budget = max(0.0, float(budget_raw))
            except ValueError:
                flash("Budget must be a number, like 50.", "error")
                return redirect(url_for("setup"))

            source = (request.form.get("source") or "").strip() or None
            db.set_setting("setup_done", "1")
            db.set_setting("monthly_budget", str(round(budget, 2)))

            found = inserted = 0
            had_error = False
            for path in paths:
                if not path.exists():
                    flash(
                        f"Couldn't find “{path}”. Check the path, or click ‘Use sample data’ to try it out.",
                        "error",
                    )
                    had_error = True
                    continue
                try:
                    events = scan_path(path, source=source, pricing_path=config.pricing_path())
                except Exception as exc:
                    flash(f"Couldn't read “{path}”: {exc}", "error")
                    had_error = True
                    continue
                found += len(events)
                inserted += db.insert(events)

            if found:
                flash(f"Imported {inserted} new rows from {found} usage events. You're all set!", "success")
            elif not had_error:
                flash("Setup saved. No usage events found yet — paste a log path when you're ready.", "success")
            return redirect(url_for("index"))

        defaults = config.default_scan_paths()
        return render_template(
            "setup.html",
            version=__version__,
            setup_done=setup_done(),
            default_path=str(defaults[0]) if defaults else "~/.claude/projects",
            current_budget=db.get_setting("monthly_budget", "50"),
        )

    @app.post("/setup/skip")
    def setup_skip():
        db.set_setting("setup_done", "1")
        flash("Setup skipped. You can come back any time from the Setup tab.", "success")
        return redirect(url_for("index"))

    @app.route("/settings", methods=["GET", "POST"])
    def settings():
        if request.method == "POST":
            errors: list[str] = []
            models: dict[str, dict[str, float]] = {}

            indexes = sorted(
                {
                    int(key.split("__", 1)[1])
                    for key in request.form
                    if key.startswith("model__") and key.split("__", 1)[1].isdigit()
                }
            )

            def fields_for(prefix: str) -> dict[str, float]:
                entry: dict[str, float] = {}
                for name, label in (
                    ("input", "Input price"),
                    ("output", "Output price"),
                    ("cache_write", "Cache write price"),
                    ("cache_read", "Cache read price"),
                ):
                    raw = (request.form.get(f"{prefix}{name}") or "").strip()
                    if not raw:
                        continue
                    try:
                        value = float(raw)
                    except ValueError:
                        errors.append(f"{label} must be a number.")
                        continue
                    if value < 0:
                        errors.append(f"{label} can't be negative.")
                        continue
                    entry[name] = value
                return entry

            for index in indexes:
                name = (request.form.get(f"model__{index}") or "").strip().lower()
                if not name:
                    continue
                if not MODEL_NAME_RE.match(name):
                    errors.append(f"“{name}” has invalid characters. Use letters, numbers, dots, dashes, / or _.")
                    continue
                models[name] = {}
                for field in ("input", "output", "cache_write", "cache_read"):
                    raw = (request.form.get(f"{field}__{index}") or "").strip()
                    if not raw:
                        continue
                    try:
                        value = float(raw)
                    except ValueError:
                        errors.append(f"{field} for {name} must be a number.")
                        continue
                    if value < 0:
                        errors.append(f"{field} for {name} can't be negative.")
                        continue
                    models[name][field] = value

            new_name = (request.form.get("new_model") or "").strip().lower()
            if new_name:
                if not MODEL_NAME_RE.match(new_name):
                    errors.append("New model name has invalid characters. Use letters, numbers, dots, dashes, / or _.")
                else:
                    new_entry = fields_for("new_")
                    if "input" not in new_entry or "output" not in new_entry:
                        errors.append("New models need both input and output prices.")
                    else:
                        models[new_name] = new_entry

            if errors:
                for message in errors[:5]:
                    flash(message, "error")
                return redirect(url_for("settings"))
            if not models:
                flash("Nothing to save. Add at least one model.", "error")
                return redirect(url_for("settings"))

            path = config.pricing_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"models": models}, indent=2) + "\n", encoding="utf-8")
            recalculated = db.reprice(load_pricing(path))
            flash(
                f"Saved pricing for {len(models)} models and recalculated {recalculated} "
                "existing rows.",
                "success",
            )
            return redirect(url_for("settings"))

        return render_template(
            "settings.html",
            version=__version__,
            pricing=load_pricing(config.pricing_path()),
        )

    @app.post("/settings/reset")
    def settings_reset():
        path = config.pricing_path()
        if path.exists():
            path.unlink()
        recalculated = db.reprice(load_pricing(None))
        flash(
            f"Pricing reset to the built-in rates. Recalculated {recalculated} rows.",
            "success",
        )
        return redirect(url_for("settings"))

    @app.post("/scan")
    def scan():
        raw = request.form.get("path", "").strip()
        paths = [Path(p).expanduser() for p in raw.splitlines() if p.strip()]
        if not paths:
            paths = config.default_scan_paths()
        if not paths:
            flash("No log folder found. Paste a path above, or run Setup to choose one.", "error")
            return redirect(url_for("index"))

        found = inserted = 0
        had_error = False
        for path in paths:
            if not path.exists():
                flash(f"Couldn't find “{path}”. Check the spelling, then try again.", "error")
                had_error = True
                continue
            try:
                events = scan_path(path, pricing_path=config.pricing_path())
            except Exception as exc:
                flash(f"Couldn't read “{path}”: {exc}", "error")
                had_error = True
                continue
            found += len(events)
            inserted += db.insert(events)

        if found:
            flash(f"Scanned {found} events, imported {inserted} new rows.", "success")
        elif not had_error:
            flash("No usage events found in those files. Try a Claude Code transcript folder.", "error")
        return redirect(url_for("index"))

    @app.post("/budget")
    def set_budget():
        raw = request.form.get("amount", "0").replace("$", "").strip()
        try:
            amount = max(0.0, float(raw))
        except ValueError:
            flash("Budget must be a number, like 50.", "error")
            return redirect(url_for("index"))
        db.set_setting("monthly_budget", str(round(amount, 2)))
        flash(f"Monthly budget set to ${amount:,.2f}.", "success")
        return redirect(url_for("index"))

    @app.get("/export.csv")
    def export_csv():
        rows = db.rows()
        fields = [
            "ts", "source", "project", "model", "input_tokens", "output_tokens",
            "cache_write_tokens", "cache_read_tokens", "cost", "price_matched", "price_estimated",
        ]
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
        return (
            buffer.getvalue(),
            200,
            {
                "Content-Type": "text/csv; charset=utf-8",
                "Content-Disposition": "attachment; filename=tokenledger-report.csv",
            },
        )

    @app.get("/report.pdf")
    def report_pdf():
        try:
            days = int(request.args.get("days", 30))
        except ValueError:
            days = 30
        if days not in {7, 30, 90, 365}:
            days = 30
        rows = db.rows(since=since_for(days))
        pdf = build_report_pdf(rows, summary(rows), full=is_pro(db), days=days)
        return Response(
            pdf,
            mimetype="application/pdf",
            headers={"Content-Disposition": f"inline; filename=tokenledger-report-{days}d.pdf"},
        )

    @app.route("/pro", methods=["GET", "POST"])
    def pro():
        keys = (
            "license_key", "alert_channel", "alert_target", "alert_threshold",
            "smtp_host", "smtp_port", "smtp_user", "smtp_password", "smtp_from",
        )
        if request.method == "POST":

            def save_other_settings() -> None:
                for key_name in keys:
                    if key_name != "license_key":
                        db.set_setting(key_name, (request.form.get(key_name) or "").strip())

            if request.form.get("test_alert"):
                save_other_settings()
                ok, detail = send_alert(db, "TokenLedger test alert — your channel works.")
                flash(detail, "success" if ok else "error")
                return redirect(url_for("pro"))

            key = (request.form.get("license_key") or "").strip()
            key_ok = True
            if key:
                key_ok, message = set_key(db, key)
                flash(("Pro unlocked. " if key_ok else "") + message, "success" if key_ok else "error")
            save_other_settings()
            if key_ok:
                flash("Pro settings saved.", "success")
            else:
                flash("Other settings saved, but the license key was rejected.", "error")
            return redirect(url_for("pro"))

        return render_template(
            "pro.html",
            version=__version__,
            pro=is_pro(db),
            config={key: db.get_setting(key, "80" if key == "alert_threshold" else "587" if key == "smtp_port" else "") for key in keys},
            key_status=db.get_setting("license_key", "")[:18] + "..." if db.get_setting("license_key", "") else "",
        )

    return app


if __name__ == "__main__":
    create_app().run(port=7860)
