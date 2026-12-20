"""Tests for the 1.1 fixes: weekend dating, calendar-based changes, reports, PKCE and the email sender."""
import base64
import hashlib
from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from marketpulse import cloud, daily_email
from marketpulse.engine import ASSETS, VIX, _thumbnail, analyse, build_quotes
from marketpulse.report import email_html, markdown


@pytest.fixture(scope="module")
def weekend_frame():
    """Stocks trade Monday to Friday, crypto every day, and the last row is a Sunday (like yfinance returns)."""
    rng = np.random.default_rng(7)
    days = pd.date_range(end="2026-12-20", periods=400, freq="D")          # 2026-12-20 is a Sunday
    df = pd.DataFrame(index=days)
    for t, _, g in ASSETS + [(VIX, "VIX", "x")]:
        s = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, len(days)))), index=days)
        if g != "crypto":
            s[s.index.day_of_week >= 5] = np.nan
        df[t] = s
    return df


def test_date_is_last_stock_close_not_crypto_sunday(weekend_frame):
    p = analyse(weekend_frame, build_quotes(weekend_frame))
    assert p.asof.strftime("%Y-%m-%d") == "2026-12-18"        # Friday


def test_week_change_uses_calendar_days(weekend_frame):
    q = {x.ticker: x for x in build_quotes(weekend_frame)}
    btc = weekend_frame["BTC-USD"].dropna()
    assert q["BTC-USD"].change_5d == pytest.approx(btc.iloc[-1] / btc.loc[:"2026-12-13"].iloc[-1] - 1)
    spy = weekend_frame["SPY"].dropna()
    assert q["SPY"].change_5d == pytest.approx(spy.iloc[-1] / spy.loc[:"2026-12-11"].iloc[-1] - 1)


def test_reports_contain_every_asset(weekend_frame):
    p = analyse(weekend_frame, build_quotes(weekend_frame))
    md, html = markdown(p, "Summary text."), email_html(p, "Line one.\nLine two.", "es", "nota")
    for x in p.quotes:
        assert x.ticker in md and x.ticker in html
    assert "Line two." in html and "Pulso del mercado" in html and "<script" not in html


def test_email_escapes_headlines(weekend_frame):
    p = analyse(weekend_frame, build_quotes(weekend_frame))
    p.news = [{"title": "<img src=x onerror=alert(1)>", "source": "X", "url": "https://e.com", "summary": "", "time": ""}]
    assert "<img src=x" not in email_html(p, "s")


def test_thumbnail_picks_reasonable_size():
    t = {"resolutions": [{"url": "big", "width": 2560}, {"url": "small", "width": 170}, {"url": "mid", "width": 800}]}
    assert _thumbnail(t) == "mid"
    assert _thumbnail({"resolutions": [{"url": "small", "width": 170}]}) == "small"
    assert _thumbnail(None) == ""


def test_pkce_challenge_matches_verifier():
    v, c = cloud._pkce()
    assert 43 <= len(v) <= 128
    assert c == base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode()


def test_sender_skips_people_already_emailed_today(monkeypatch):
    rows = [{"user_id": "a", "email": "a@x.com", "lang": "en", "last_sent": "2026-12-21"},
            {"user_id": "b", "email": "b@x.com", "lang": "es", "last_sent": None},
            {"user_id": "c", "email": "", "lang": "en", "last_sent": None}]
    monkeypatch.setattr(daily_email, "_rest", lambda *a, **k: rows)
    got = daily_email.subscribers(datetime(2026, 12, 21).date())
    assert [r["user_id"] for r in got] == ["b"]
