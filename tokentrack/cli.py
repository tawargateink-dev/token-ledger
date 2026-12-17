from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from . import __version__, config
from .alerts import maybe_send_alerts, send_alert
from .analytics import breakdown, budget_status, daily_series, summary
from .ingest import scan_path
from .licensing import generate_key, is_pro, set_key, verify_key
from .pricing import BUILTIN_PRICING, load_pricing
from .reports import build_report_pdf
from .store import Database


def _since(days: int) -> str:
    from datetime import date, timedelta

    return (date.today() - timedelta(days=days - 1)).isoformat()


def cmd_init(_: argparse.Namespace) -> None:
    home = config.home()
    home.mkdir(parents=True, exist_ok=True)
    db = Database(config.db_path())
    db.initialize()
    if not config.pricing_path().exists():
        config.pricing_path().write_text(
            json.dumps({"models": BUILTIN_PRICING}, indent=2) + "\n", encoding="utf-8"
        )
    print(f"Initialized TokenLedger at {home}")


def cmd_scan(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    db.initialize()
    paths = [Path(p).expanduser() for p in args.path] if args.path else config.default_scan_paths()
    if not paths:
        print("No paths found. Pass --path or set TOKENLEDGER_SCAN_PATHS.")
        return
    total_new = 0
    total_seen = 0
    for path in paths:
        if not path.exists():
            print(f"Couldn't find '{path}'. Check the path, or run 'tokentrack scan' to use your Claude default folder.")
            continue
        try:
            events = scan_path(path, source=args.source, pricing_path=config.pricing_path())
        except Exception as exc:
            print(f"Couldn't read '{path}': {exc}")
            continue
        total_seen += len(events)
        new = db.insert(events)
        total_new += new
        print(f"{path}: {len(events)} events found, {new} new")
    print(f"Done. {total_new} new / {total_seen} parsed. Database: {config.db_path()}")


def cmd_summary(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    rows = db.rows(since=_since(args.days))
    s = summary(rows)
    print(f"Last {args.days} days | {s['requests']} requests | {s['total_tokens']:,} tokens")
    print(f"Estimated cost: ${s['cost']:.4f}")
    if s["estimated_rows"]:
        print(f"Warning: {s['estimated_rows']} rows used fallback pricing.")
    print("\nBy model:")
    for item in breakdown(rows, "model")[:10]:
        print(f"  {item['name']:<34} ${item['cost']:>8.4f}  {item['requests']:>5} calls")
    print("\nBy project:")
    for item in breakdown(rows, "project")[:10]:
        print(f"  {item['name']:<34} ${item['cost']:>8.4f}")


def cmd_export(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    rows = db.rows(since=_since(args.days) if args.days else None)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "ts", "source", "project", "model", "input_tokens", "output_tokens",
        "cache_write_tokens", "cache_read_tokens", "cost", "price_matched", "price_estimated",
    ]
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Exported {len(rows)} rows to {out}")


def cmd_budget(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    if args.amount is None:
        value = db.get_setting("monthly_budget", "0")
        spent = summary(db.rows(since=_since(30)))["cost"]
        status = budget_status(spent, float(value or 0))
        print(f"Monthly budget: ${status['budget']:.2f} | spent: ${spent:.4f} | remaining: ${status['remaining']:.4f}")
        return
    db.set_setting("monthly_budget", str(args.amount))
    print(f"Monthly budget set to ${args.amount:.2f}")


def cmd_pricing(_: argparse.Namespace) -> None:
    pricing = load_pricing(config.pricing_path())
    print(f"{'model':<32} {'input/M':>9} {'output/M':>9}")
    for name, entry in sorted(pricing.items()):
        print(f"{name:<32} {entry.get('input', 0):>9} {entry.get('output', 0):>9}")


def cmd_serve(args: argparse.Namespace) -> None:
    from .web import create_app

    app = create_app()
    print(f"TokenLedger running at http://127.0.0.1:{args.port}")
    app.run(host=args.host, port=args.port, debug=False)


def cmd_license(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    if args.key:
        ok, message = set_key(db, args.key)
        print(("Pro unlocked. " if ok else "") + message)
        return
    ok, message = verify_key(db.get_setting("license_key", ""))
    print(f"Status: {'PRO' if ok else 'FREE'} ({message})")


def cmd_keygen(args: argparse.Namespace) -> None:
    if args.batch:
        if not 1 <= args.batch <= 10000:
            print("Batch size must be between 1 and 10000.")
            return
        out = Path(args.out or "tokenledger-keys.csv")
        out.parent.mkdir(parents=True, exist_ok=True)
        prefix = args.email or "customer"
        with out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["key", "id", "expires"])
            for index in range(1, args.batch + 1):
                identifier = f"{prefix}-{index:04d}" if args.batch > 1 else prefix
                writer.writerow([generate_key(identifier, args.expires), identifier, args.expires])
        print(f"Wrote {args.batch} keys to {out}")
        print("Import the 'key' column into your store, or email keys to buyers manually.")
        return
    print(generate_key(args.email, args.expires))


def cmd_alerts(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    if args.test:
        ok, detail = send_alert(db, "TokenLedger test alert — your channel works.")
        print(("Sent. " if ok else "") + detail)
        return
    sent = maybe_send_alerts(db)
    if sent:
        for message in sent:
            print(message)
    else:
        print("No alerts needed right now (or alerts are off / not on Pro).")


def cmd_report(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    days = args.days or 30
    rows = db.rows(since=_since(days))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(build_report_pdf(rows, summary(rows), full=is_pro(db), days=days))
    print(f"Wrote {'Pro' if is_pro(db) else 'free preview'} report to {out}")


def cmd_reprice(args: argparse.Namespace) -> None:
    db = Database(config.db_path())
    count = db.reprice(load_pricing(config.pricing_path()))
    print(f"Recalculated {count} rows using current pricing.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tokentrack", description="AI coding cost tracker")
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create database and pricing config").set_defaults(func=cmd_init)

    p_scan = sub.add_parser("scan", help="import usage from agent transcripts")
    p_scan.add_argument("--path", action="append", help="file or directory (repeatable)")
    p_scan.add_argument("--source", help="override source label, e.g. claude-code")
    p_scan.set_defaults(func=cmd_scan)

    p_summary = sub.add_parser("summary", help="print recent cost summary")
    p_summary.add_argument("--days", type=int, default=30)
    p_summary.set_defaults(func=cmd_summary)

    p_export = sub.add_parser("export", help="export rows to CSV")
    p_export.add_argument("--out", default="tokenledger-report.csv")
    p_export.add_argument("--days", type=int, default=0)
    p_export.set_defaults(func=cmd_export)

    p_budget = sub.add_parser("budget", help="set or view monthly budget")
    p_budget.add_argument("amount", nargs="?", type=float)
    p_budget.set_defaults(func=cmd_budget)

    sub.add_parser("pricing", help="show active pricing table").set_defaults(func=cmd_pricing)
    sub.add_parser("reprice", help="recalculate costs with current pricing").set_defaults(func=cmd_reprice)

    p_license = sub.add_parser("license", help="view or activate a Pro license")
    p_license.add_argument("key", nargs="?", help="TL-PRO-... key")
    p_license.set_defaults(func=cmd_license)

    p_keygen = sub.add_parser("keygen", help="generate Pro license keys (seller only)")
    p_keygen.add_argument("--email", default="demo", help="identifier, e.g. buyer email")
    p_keygen.add_argument("--expires", default="", help="ISO date, e.g. 2027-12-31")
    p_keygen.add_argument("--batch", type=int, default=0, help="generate N keys into a CSV for your store")
    p_keygen.add_argument("--out", default="tokenledger-keys.csv", help="CSV path when using --batch")
    p_keygen.set_defaults(func=cmd_keygen)

    p_alerts = sub.add_parser("alerts", help="check budget alerts")
    p_alerts.add_argument("--test", action="store_true", help="send a test alert")
    p_alerts.set_defaults(func=cmd_alerts)

    p_report = sub.add_parser("report", help="export a PDF report")
    p_report.add_argument("--out", default="tokenledger-report.pdf")
    p_report.add_argument("--days", type=int, default=30)
    p_report.set_defaults(func=cmd_report)

    p_serve = sub.add_parser("serve", help="launch the dashboard")
    p_serve.add_argument("--port", type=int, default=7860)
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.set_defaults(func=cmd_serve)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    try:
        args.func(args)
    except Exception as exc:  # keep CLI output clean
        print(f"Error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
