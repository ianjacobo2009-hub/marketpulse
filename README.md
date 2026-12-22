<p align="center">
  <img src="assets/icon.png" width="96" alt="Market Pulse icon">
</p>

<h1 align="center">Market Pulse</h1>

<p align="center">
  <b>What happened in the markets today, in one screen.</b><br>
  A desktop dashboard with 20 live markets, a fear–greed score, seven quantitative signals, the top news and a plain-language summary.
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white">
  <img alt="Qt" src="https://img.shields.io/badge/Desktop-PySide6%20%2F%20Qt-41CD52?logo=qt&logoColor=white">
  <img alt="Claude" src="https://img.shields.io/badge/AI%20summary-Claude-D97757?logo=anthropic&logoColor=white">
  <img alt="Languages" src="https://img.shields.io/badge/ES%20%7C%20EN-bilingual-blue">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-blue">
</p>

<p align="center"><img src="docs/home.png" width="760" alt="Market Pulse home screen"></p>
<p align="center"><img src="docs/dashboard.png" width="760" alt="Market Pulse dashboard"></p>

## Features

- **20 markets in one click:** the S&P 500, Nasdaq 100, Dow, Bitcoin, Ether, big tech, banks, energy, consumer and defensive stocks. Each shows its day, 5-day and 1-month move and a 30-day sparkline.
- **Fear–greed score (0–100)** with its parts shown: breadth, the S&P 500's move compared with a normal day, trend vs the 50-day average, and the VIX against its last year.
- **Seven quantitative signals**, each measured against that asset's own history instead of fixed thresholds:
  - risk appetite (financials vs defensives)
  - cross-sectional dispersion
  - volatility (VIX percentile, realised vol)
  - unusual moves (|z| ≥ 2)
  - tech leadership
  - crypto (with its 60-day correlation to stocks)
  - trend (50/200-day averages)
- **Unusual moves are outlined.** A tile gets a colored border when the move is more than two standard deviations from normal.
- **Top news with photos** from Reuters, the WSJ, CNBC and others through Yahoo Finance. Click a headline to open it.
- **Daily report by email (new in 2.1):** sign in with Google, tick one box, and the report arrives every weekday around 7:30 a.m. Bogotá time, in English or Spanish.
- **Summary in English or Spanish:**
  - Without a key, the summary is built from the numbers.
  - With a Claude API key (optional, kept in your system keychain), Claude writes a three-paragraph analysis using only that day's data and headlines.
- **Presentation mode** (full screen, larger text) for a morning meeting. Copy or export the day as a Markdown report.
- **No account and no key needed** for prices or news. The account is only for the email.

## Install

**Download:** the latest Mac and Windows builds are in [Releases](../../releases).

> On macOS the app isn't notarized yet. The first time, right-click it and choose **Open**.

**From source:**

```bash
git clone https://github.com/ianjacobo2009-hub/marketpulse.git
cd marketpulse
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m marketpulse
```

Optional AI summary: open **⚙ Settings** and paste a Claude API key, or set `ANTHROPIC_API_KEY`. The app calls `claude-opus-5-6` at low effort, with automatic fallback if a request is declined. Without a key, everything else works the same.

## How the score and signals work

| | Formula |
|---|---|
| Daily move z-score | `ln(Pₜ/Pₜ₋₁) / σ₆₀` where σ₆₀ is that asset's own 60-day daily volatility |
| Breadth | gainers ÷ (gainers + losers); moves under ±0.05% count as unchanged |
| Sentiment | average of breadth, a logistic of the S&P 500 z-score, trend vs the 50-day average, and 100 × (1 − VIX percentile) |
| Dispersion | cross-sectional standard deviation of stock returns today vs its 60-day average |
| Crypto link | 60-day correlation of Bitcoin and S&P 500 daily returns |

Run the tests with `pip install pytest && python -m pytest -q`. They check that the counts add up with no duplicates, the sentiment stays in range, a crash is flagged as an outlier, and both summary languages work.

## From prototype to software

Market Pulse started as a web prototype. This desktop version is a full rewrite that fixes what the prototype got wrong:

- A raw "Tagline:" label showed on the page.
- Assets that all moved were counted as "unchanged".
- The S&P 500 and the Dow were listed twice.
- A −6% crypto day was described as "low crypto volatility".
- A cross-sectional spread was presented as "annualized volatility".

All counts and signals are now computed from a year of daily data.

## What's new in 2.2

- **New icon:** a drawn candlestick chart with a gold pulse line on deep teal (`tools/make_icon.py` regenerates it).
- **Colors:** teal and gold to match the icon, with a dark teal market-mood card.
- **More room:** the dashboard sits in a centered column, tiles are three per row with larger spacing, and each tile shows less at once.

## What's new in 2.1

- **New look:** IBM Plex Sans and Mono with Instrument Serif headlines, a photo home screen, news photos, cleaner tiles and signal tags.
- **Accounts:** Google sign-in through Supabase (PKCE with a local callback, refresh token in the keychain).
- **Daily email:** a scheduled GitHub Action builds the report and emails everyone who turned it on.
- **Fixes:**
  - On weekends the date showed Sunday, because crypto trades every day. It now shows the stock market's last close.
  - Crypto's "5-day" and "1-month" changes counted calendar rows, so they covered fewer days than stocks'. Both now compare with one calendar week and one month earlier.
  - The Bitcoin–S&P 500 correlation paired weekend Bitcoin returns with the wrong stock days. Bitcoin is now sampled on stock trading days first.
  - The English date crashed on Windows (`%-d` isn't supported there).
  - A Claude summary that finished after you switched language could overwrite the new language.
  - The Claude request had a 2,000-token cap, too low for a model that always thinks; it could return a cut-off summary.
  - HTTPS requests failed on python.org builds of Python for macOS; they now use the `certifi` certificate list.

## Daily email setup (maintainers)

1. Run `supabase/migrations/001_subscriptions.sql` in the Supabase SQL editor (table, row-level security, a trigger that fills the email from the signed-in account).
2. In the repository's **Settings → Secrets and variables → Actions**, add `MARKETPULSE_SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `SMTP_USER`, `SMTP_PASSWORD` (a Gmail app password) and, optionally, `ANTHROPIC_API_KEY`.
3. Test with **Actions → daily email → Run workflow** (dry run on by default).

## Project layout

```
marketpulse/
  engine.py    prices, breadth, sentiment, the seven signals, news
  summary.py   Claude summary (optional key in the system keychain) and the built-in summary
  report.py    the day's report as Markdown and as an HTML email
  cloud.py     Google sign-in through Supabase and the daily-email setting
  daily_email.py  the weekday sender (run by .github/workflows/daily-email.yml)
  app.py       the desktop interface (PySide6), ES/EN
assets/        icon, home photo (NYSE floor, Ryan Lawler, public domain), fonts (SIL Open Font License)
supabase/      database migration
tests/         engine, report, sign-in and sender tests on synthetic data
marketpulse.spec  PyInstaller build (Mac .app / Windows .exe)
```

## Privacy

See [docs/PRIVACY.md](docs/PRIVACY.md).

## Disclaimer

Data from Yahoo Finance; prices can be delayed. Statistical signals for information only. Not financial advice.

---

Built by **Ian** · [Blue Peak AI & Finance Solutions](https://github.com/ianjacobo2009-hub)
