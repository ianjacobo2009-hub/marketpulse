"""The day's report as Markdown (export, clipboard) and as an HTML email (daily email)."""
from __future__ import annotations

import html

from .engine import Pulse

UP, DOWN, INK, MUTED, LINE, PAPER = "#0f7b4f", "#b42318", "#111418", "#6b6f76", "#e4e1d8", "#f7f5f0"


def price(v: float) -> str:
    return f"${v:,.0f}" if v >= 1000 else f"${v:,.2f}"


def markdown(p: Pulse, summary: str) -> str:
    lines = [f"# Market Pulse · {p.asof:%Y-%m-%d}", "",
             f"**Sentiment:** {p.sentiment}/100 ({p.sentiment_label}) · {p.gainers} up, {p.losers} down, "
             f"{p.unchanged} unchanged · average {p.avg_change:+.2%}", "", "## Summary", summary, "", "## Prices",
             "| Asset | Price | Day | 1 week | 1 month |", "|---|---|---|---|---|",
             *[f"| {q.name} ({q.ticker}) | {price(q.price)} | {q.change:+.2%} | {q.change_5d:+.1%} | {q.change_1m:+.1%} |"
               for q in p.quotes],
             "", f"## Signals: {p.net}", *[f"- **{s.title}** ({s.stance}): {s.detail}" for s in p.signals],
             "", "## News", *[f"- {n['source']}: [{n['title']}]({n['url']})" for n in p.news],
             "", "_Data from Yahoo Finance. Statistical signals, not financial advice._"]
    return "\n".join(lines)


def _chg(v: float, digits: int = 2) -> str:
    return f"<span style='color:{UP if v >= 0 else DOWN}'>{v:+.{digits}%}</span>"


def email_html(p: Pulse, summary: str, lang: str = "en", unsubscribe_note: str = "") -> str:
    """A plain, table-based email that renders in Gmail, Outlook and Apple Mail (no external CSS or scripts)."""
    es = lang == "es"
    e = html.escape
    paras = "".join(f"<p style='margin:0 0 12px'>{e(x)}</p>" for x in summary.split("\n") if x.strip())
    rows = "".join(
        f"<tr><td style='padding:6px 0;border-bottom:1px solid {LINE}'>{e(q.name)} "
        f"<span style='color:{MUTED};font-family:Menlo,monospace;font-size:12px'>{e(q.ticker)}</span></td>"
        f"<td align='right' style='padding:6px 0;border-bottom:1px solid {LINE};font-family:Menlo,monospace'>{price(q.price)}</td>"
        f"<td align='right' style='padding:6px 0 6px 12px;border-bottom:1px solid {LINE};font-family:Menlo,monospace'>{_chg(q.change)}</td></tr>"
        for q in p.quotes)
    news = "".join(f"<li style='margin-bottom:6px'><a href='{e(n['url'])}' style='color:{INK}'>{e(n['title'])}</a> "
                   f"<span style='color:{MUTED}'>· {e(n['source'])}</span></li>" for n in p.news[:6])
    t = {"title": "Pulso del mercado" if es else "Market Pulse",
         "mood": "Ánimo del mercado" if es else "Market mood",
         "prices": "Precios" if es else "Prices", "news": "Noticias" if es else "News",
         "foot": ("Datos de Yahoo Finance. Señales estadísticas, no asesoría financiera." if es
                  else "Data from Yahoo Finance. Statistical signals, not financial advice.")}
    return f"""<!doctype html><html><body style="margin:0;background:{PAPER};font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif;color:{INK}">
<table width="100%" cellpadding="0" cellspacing="0" style="background:{PAPER}"><tr><td align="center" style="padding:24px 12px">
<table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#ffffff;border:1px solid {LINE};border-radius:12px">
<tr><td style="padding:28px 32px 8px">
<div style="font-family:Georgia,'Times New Roman',serif;font-size:30px">{t['title']}</div>
<div style="color:{MUTED};font-size:13px;margin-top:4px">{p.asof:%Y-%m-%d}</div></td></tr>
<tr><td style="padding:12px 32px"><div style="font-size:13px;color:{MUTED}">{t['mood']}</div>
<div style="font-size:28px;font-weight:600">{p.sentiment}/100 <span style="font-size:15px;color:{MUTED}">{e(p.sentiment_label)}</span></div>
<div style="font-size:13px;color:{MUTED}">▲ {p.gainers} · ▼ {p.losers} · {_chg(p.avg_change)}</div></td></tr>
<tr><td style="padding:8px 32px;font-size:15px;line-height:1.55">{paras}</td></tr>
<tr><td style="padding:8px 32px"><div style="font-weight:600;margin-bottom:6px">{t['prices']}</div>
<table width="100%" cellpadding="0" cellspacing="0" style="font-size:14px">{rows}</table></td></tr>
<tr><td style="padding:16px 32px"><div style="font-weight:600;margin-bottom:6px">{t['news']}</div><ul style="padding-left:18px;margin:0;font-size:14px">{news}</ul></td></tr>
<tr><td style="padding:16px 32px 28px;color:{MUTED};font-size:12px">{t['foot']}<br>{unsubscribe_note}</td></tr>
</table></td></tr></table></body></html>"""
