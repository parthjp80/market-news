"""
market_data.py
Fetches: (1) overnight market news via Massive.com, (2) economic calendar via Finnhub (free)

Finnhub free tier: https://finnhub.io  — no credit card, 60 req/min
Replace FMP_API_KEY with FINNHUB_API_KEY in your .env
"""

import os
import requests
from datetime import date, timedelta


MASSIVE_API_KEY  = os.environ["MASSIVE_API_KEY"]
FINNHUB_API_KEY  = os.environ.get("FINNHUB_API_KEY", "")

MASSIVE_BASE     = "https://api.massive.com"
FINNHUB_BASE     = "https://finnhub.io/api/v1"

HIGH_IMPACT_KEYWORDS = [
    "nonfarm", "non-farm", "nfp", "unemployment", "cpi", "pce", "gdp",
    "fomc", "federal reserve", "interest rate", "adp", "ism", "pmi",
    "retail sales", "housing starts", "jobless claims", "inflation",
    "producer price", "consumer price", "jolts",
]


# ─── 1. Market News ──────────────────────────────────────────────────────────

def fetch_market_news(max_articles: int = 10) -> list[dict]:
    """
    Fetches broad market news from Massive.com /v2/reference/news (free tier).
    Uses SPY as a broad market proxy to get general market headlines.
    tickers field in the response is a plain list of strings e.g. ["AAPL", "SPY"]
    """
    url = f"{MASSIVE_BASE}/v2/reference/news"
    params = {
        "apiKey": MASSIVE_API_KEY,
        "limit":  max_articles,
        "order":  "desc",
        "sort":   "published_utc",
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        articles = resp.json().get("results", [])
        return _normalize_news(articles[:max_articles])
    except Exception as e:
        print(f"[market_data] News fetch failed: {e}")
        return []


def _normalize_news(articles: list) -> list[dict]:
    """tickers is list[str] on the free Massive news endpoint."""
    out = []
    for a in articles:
        if not isinstance(a, dict):
            continue
        tickers = a.get("tickers", [])
        # tickers is already list[str] — no .get() needed
        if tickers and isinstance(tickers[0], dict):
            tickers = [t.get("ticker", "") for t in tickers]
        out.append({
            "title":         a.get("title", ""),
            "summary":       a.get("description", "")[:300],
            "published_utc": a.get("published_utc", ""),
            "url":           a.get("article_url", ""),
            "tickers":       tickers,
        })
    return out


# ─── 2. Economic Calendar (Finnhub — free tier) ──────────────────────────────

def fetch_economic_calendar(lookahead_days: int = 2) -> list[dict]:
    if not FINNHUB_API_KEY:
        print("[market_data] FINNHUB_API_KEY not set — skipping economic calendar.")
        return []

    today = date.today()
    end   = today + timedelta(days=lookahead_days)

    url = f"{FINNHUB_BASE}/calendar/economic"
    params = {
        "token": FINNHUB_API_KEY,
        "from":  today.isoformat(),
        "to":    end.isoformat(),
    }
    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[market_data] Economic calendar fetch failed: {e}")
        return []

    events = data.get("economicCalendar", [])

    # Filter to US, enrich with impact flag, sort by time
    filtered = []
    for ev in events:
        if ev.get("country", "").upper() != "US":
            continue
        ev["_high_impact"] = _is_high_impact(ev.get("event", ""))
        # Normalise field names to match email_template expectations
        ev["date"]     = ev.get("time", ev.get("date", ""))
        ev["previous"] = ev.get("prev", "—")
        ev["estimate"] = ev.get("estimate", "—")
        ev["actual"]   = ev.get("actual", "")
        filtered.append(ev)

    filtered.sort(key=lambda e: e.get("date", ""))
    return filtered


def _is_high_impact(event_name: str) -> bool:
    return any(kw in event_name.lower() for kw in HIGH_IMPACT_KEYWORDS)


# ─── 3. Bundle ───────────────────────────────────────────────────────────────

def fetch_all_market_context() -> dict:
    return {
        "news":              fetch_market_news(max_articles=12),
        "economic_calendar": fetch_economic_calendar(lookahead_days=3),
    }
