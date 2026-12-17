from __future__ import annotations

import json
import smtplib
import urllib.request
from datetime import date, timedelta
from email.message import EmailMessage
from typing import Callable

from .analytics import summary
from .licensing import is_pro
from .store import Database


def _since(days: int = 30) -> str:
    return (date.today() - timedelta(days=days - 1)).isoformat()


def budget_state(db: Database) -> dict:
    budget = float(db.get_setting("monthly_budget", "0") or 0)
    spent = summary(db.rows(since=_since()))["cost"]
    threshold = float(db.get_setting("alert_threshold", "80") or 80)
    percent = (spent / budget * 100) if budget > 0 else 0.0
    level = ""
    if budget > 0:
        if percent >= 100:
            level = "over"
        elif percent >= threshold:
            level = "warn"
    return {"budget": budget, "spent": spent, "threshold": threshold, "percent": percent, "level": level}


def alert_message(state: dict) -> str:
    if state["level"] == "over":
        return (
            f"TokenLedger: you are over budget. Spent ${state['spent']:.2f} "
            f"of ${state['budget']:.2f} in the last 30 days."
        )
    return (
        f"TokenLedger: you used {state['percent']:.0f}% of your monthly budget "
        f"(${state['spent']:.2f} of ${state['budget']:.2f})."
    )


def send_alert(db: Database, message: str) -> tuple[bool, str]:
    channel = db.get_setting("alert_channel", "none")
    target = db.get_setting("alert_target", "").strip()
    if channel == "none" or not target:
        return False, "No alert channel configured."
    try:
        if channel == "slack":
            req = urllib.request.Request(
                target,
                data=json.dumps({"text": message}).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                return response.status < 300, f"Slack responded {response.status}."
        if channel == "email":
            host = db.get_setting("smtp_host", "").strip()
            port = int(db.get_setting("smtp_port", "587") or 587)
            user = db.get_setting("smtp_user", "").strip()
            password = db.get_setting("smtp_password", "").strip()
            sender = db.get_setting("smtp_from", "").strip() or user or "tokenledger@localhost"
            mail = EmailMessage()
            mail["Subject"] = "TokenLedger budget alert"
            mail["From"] = sender
            mail["To"] = target
            mail.set_content(message)
            with smtplib.SMTP(host, port, timeout=10) as server:
                server.starttls()
                if user:
                    server.login(user, password)
                server.send_message(mail)
            return True, "Email sent."
    except Exception as exc:
        return False, f"Could not send alert: {exc}"
    return False, "Unknown alert channel."


def maybe_send_alerts(
    db: Database,
    sender: Callable[[Database, str], tuple[bool, str]] = send_alert,
) -> list[str]:
    """Send at most one warning and one over-budget alert per calendar month."""
    if not is_pro(db):
        return []
    if db.get_setting("alert_channel", "none") == "none":
        return []
    state = budget_state(db)
    if not state["level"]:
        return []
    signature = f"{state['level']}:{date.today().strftime('%Y-%m')}"
    if db.get_setting("alert_last_signature") == signature:
        return []
    message = alert_message(state)
    ok, detail = sender(db, message)
    if ok:
        db.set_setting("alert_last_signature", signature)
        return [f"{message} ({detail})"]
    return []
