"""Send the daily Market Pulse email to everyone who turned it on.

Runs from GitHub Actions on weekday mornings (see .github/workflows/daily-email.yml). Needs these environment
variables, kept as repository secrets:
  MARKETPULSE_SUPABASE_URL      the project URL
  SUPABASE_SECRET_KEY           secret (service role) key: reads all subscribers, bypassing row-level security
  SMTP_USER, SMTP_PASSWORD      the Gmail address and its app password (not the account password)
  ANTHROPIC_API_KEY             optional: Claude writes the summary; without it the summary is built from the numbers

`python -m marketpulse.daily_email --dry-run` builds the emails and prints who would get them, without sending.
"""
from __future__ import annotations

import argparse
import json
import os
import smtplib
import ssl
import sys
import urllib.parse
import urllib.request
from datetime import date
from email.message import EmailMessage
from email.utils import formataddr

from .cloud import tls
from .engine import get_pulse
from .report import email_html, markdown
from .summary import ai_summary

SMTP_HOST, SMTP_PORT = os.environ.get("SMTP_HOST", "smtp.gmail.com"), int(os.environ.get("SMTP_PORT", "465"))


def _rest(method: str, path: str, body=None):
    url = os.environ["MARKETPULSE_SUPABASE_URL"].rstrip("/") + path
    key = os.environ["SUPABASE_SECRET_KEY"]
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"apikey": key, "Authorization": f"Bearer {key}",
                                          "Content-Type": "application/json", "Prefer": "return=minimal"})
    with urllib.request.urlopen(req, timeout=30, context=tls()) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def subscribers(today: date) -> list[dict]:
    rows = _rest("GET", "/rest/v1/subscriptions?daily_email=eq.true&select=user_id,email,lang,last_sent") or []
    return [r for r in rows if r.get("email") and r.get("last_sent") != today.isoformat()]   # safe to re-run


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    # Until the repository secrets are added, skip with a visible warning instead of failing every weekday.
    needed = ["MARKETPULSE_SUPABASE_URL", "SUPABASE_SECRET_KEY"] + ([] if args.dry_run else ["SMTP_USER", "SMTP_PASSWORD"])
    missing = [k for k in needed if not os.environ.get(k)]
    if missing:
        print(f"::warning::Daily email skipped: missing repository secret(s) {', '.join(missing)}")
        return 0
    today = date.today()
    subs = subscribers(today)
    print(f"{len(subs)} subscriber(s) to email")
    if not subs:
        return 0
    pulse = get_pulse()
    built = {}
    for lang in sorted({s["lang"] for s in subs}):
        text, src = ai_summary(pulse, lang)
        note = ("Para dejar de recibirlo, apágalo en Market Pulse → Cuenta." if lang == "es"
                else "To stop these emails, turn them off in Market Pulse → Account.")
        subject = (f"Pulso del mercado · {pulse.asof:%d/%m/%Y} · {pulse.sentiment}/100" if lang == "es"
                   else f"Market Pulse · {pulse.asof:%b %d, %Y} · {pulse.sentiment}/100 {pulse.sentiment_label}")
        built[lang] = (subject, markdown(pulse, text), email_html(pulse, text, lang, note))
        print(f"[{lang}] summary from {src}")
    if args.dry_run:
        for s in subs:
            print("would send to", s["email"], s["lang"])
        return 0
    user, pw = os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"]
    sent = 0
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=ssl.create_default_context()) as smtp:
        smtp.login(user, pw)
        for s in subs:
            subject, text, html = built[s["lang"]]
            m = EmailMessage()
            m["Subject"], m["From"], m["To"] = subject, formataddr(("Market Pulse", user)), s["email"]
            m.set_content(text)
            m.add_alternative(html, subtype="html")
            try:
                smtp.send_message(m)
            except smtplib.SMTPException as e:
                print("failed:", s["email"], e, file=sys.stderr)
                continue
            _rest("PATCH", f"/rest/v1/subscriptions?user_id=eq.{urllib.parse.quote(s['user_id'])}",
                  {"last_sent": today.isoformat()})
            sent += 1
    print(f"sent {sent} of {len(subs)}")
    return 0 if sent == len(subs) else 1


if __name__ == "__main__":
    sys.exit(main())
