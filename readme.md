# 📈 Pre-Market Report

A lightweight, self-hosted tool that emails you a daily pre-market briefing at 8:30 AM ET every weekday. Powered by Claude AI, it pulls live market news and economic calendar data and synthesizes it into an actionable summary — no trading platform integrations, just pure market context.

---

## What's in the Email

- **🌍 Market Overview** — Claude-generated analysis covering macro pulse, key overnight catalysts, geopolitical events, and options trader implications (IV expansion/contraction signals)
- **📅 Economic Calendar** — High-impact US events for the day (NFP, CPI, FOMC, ADP, etc.) with previous, forecast, and actual values
- **📰 Overnight Headlines** — Up to 10 recent market news articles with ticker tags and timestamps

---

## Cost

| Service | Plan | Cost |
|---|---|---|
| Massive.com | Stocks Basic (free) | $0.00 |
| Finnhub | Free tier | $0.00 |
| Claude Sonnet 4.6 | Pay-as-you-go API | ~$0.014/run |
| Gmail SMTP | Free | $0.00 |
| **Total** | | **~$3.50/year** |

---

## Prerequisites

- Docker installed (TrueNAS SCALE or any Linux host)
- `docker compose` (not `docker-compose`)
- API keys for Massive.com, Anthropic, and Finnhub (all free or pay-as-you-go)
- A Gmail account with an App Password

---

## Project Structure

```
market-news/
├── Dockerfile
├── docker-compose.yml
├── .env                  # secrets — never commit this
├── requirements.txt
├── report.py             # entrypoint
├── market_data.py        # Massive.com news + Finnhub calendar fetcher
├── prompts.py            # Claude system prompt + message builder
└── email_template.py     # HTML email renderer
```

---

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/parthjp80/market-news.git
cd market-news
```

### 2. Get your API keys

| Key | Where to get it |
|---|---|
| `MASSIVE_API_KEY` | [massive.com/dashboard](https://massive.com/dashboard) |
| `ANTHROPIC_API_KEY` | [console.anthropic.com](https://console.anthropic.com) |
| `FINNHUB_API_KEY` | [finnhub.io](https://finnhub.io) — free, no credit card |
| `GMAIL_APP_PASSWORD` | [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) |

### 3. Configure your .env

```bash
cp .env.example .env
# Edit .env and fill in all values
```

```env
MASSIVE_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
FINNHUB_API_KEY=your_key_here
GMAIL_USER=you@gmail.com
GMAIL_APP_PASSWORD=your_app_password
REPORT_TO=you@gmail.com
```

> **Note:** Add `.env` to your `.gitignore` — never commit API keys.

### 4. Test run

```bash
docker compose --env-file .env up --build
```

Check your inbox. The container exits automatically after sending the email.

---

## Scheduling (TrueNAS SCALE)

Add a cron job in the TrueNAS UI to run automatically at 8:30 AM ET on weekdays:

- **Command:**
  ```bash
  cd /mnt/FastApp_pool/market-news && docker compose --env-file .env up --build
  ```
- **Schedule:** `30 8 * * 1-5`
- **Run as:** root

---

## How It Works

```
TrueNAS cron (8:30 AM ET)
        │
        ▼
  market_data.py
  ├── Massive.com /v2/reference/news   → 10 latest headlines
  └── Finnhub /calendar/economic       → US events (today + 3 days)
        │
        ▼
  prompts.py
  └── Builds Claude prompt with news + calendar context
        │
        ▼
  Claude Sonnet 4.6 (Anthropic API)
  └── Generates Market Overview (macro pulse, catalysts, econ calendar, options implications)
        │
        ▼
  email_template.py
  └── Renders dark-mode HTML email
        │
        ▼
  Gmail SMTP → your inbox
```

---

## Customization

**Change the Claude model** — edit `report.py`:
```python
model = "claude-haiku-4-5-20251001"   # faster, cheaper (~$1.20/year)
model = "claude-sonnet-4-6"           # default, best quality
```

**Change number of headlines** — edit `market_data.py`:
```python
fetch_market_news(max_articles=15)    # default is 10
```

**Change calendar lookahead** — edit `market_data.py`:
```python
fetch_economic_calendar(lookahead_days=5)   # default is 3
```

**Add more high-impact event keywords** — edit the `HIGH_IMPACT_KEYWORDS` list in `market_data.py`.

---

## Troubleshooting

| Error | Fix |
|---|---|
| `403 Forbidden` on news endpoint | Check `MASSIVE_API_KEY` in `.env` |
| `Economic calendar fetch failed` | Check `FINNHUB_API_KEY` — get a free key at finnhub.io |
| `Authentication failed` on Gmail | Use an App Password, not your Gmail login password |
| `no such file or directory: Dockerfile` | Make sure all project files are in the same directory |
| Container exits with no email | Run `docker compose logs` to see the error |

---

## License

MIT
