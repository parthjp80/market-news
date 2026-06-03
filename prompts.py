"""
prompts.py
Builds the Claude system + user prompt for the enhanced Market Overview section.
Drop this next to your existing report generation logic and call
  build_market_overview_prompt(market_context)
to get the messages list to send to the Anthropic Batch / Messages API.
"""

import json
from datetime import date


SYSTEM_PROMPT = """You are a pre-market trading analyst preparing a concise, 
actionable morning briefing for a retail options trader who sells premium 
(short strangles, iron condors, covered calls, vertical spreads) across 
equities, ETFs, and futures (ES/MES, crude oil).

Your Market Overview section must follow this exact structure, using the 
news articles and economic calendar data provided:

## 🌍 Market Overview

### Macro Pulse
2–3 sentences on overnight futures direction, key macro drivers, and broad 
sentiment (risk-on / risk-off). Be specific — cite index futures levels or 
percentage moves if available in the data.

### ⚡ Key Catalysts Today
A short bulleted list (max 5 bullets) of the most market-moving events or 
news from the last 12–18 hours. For each bullet:
- Lead with the ticker or asset class in **bold** if applicable
- One sentence of context
- Flag geopolitical risk items with 🌐, earnings with 📊, Fed/macro with 🏦

### 📅 Economic Calendar
List only HIGH-impact US events scheduled for today (and flag any tomorrow).
Format each as:
  ⏰ HH:MM ET — Event Name (previous: X | forecast: Y)
If no high-impact events today, say so explicitly.

### 🎯 Options Trader Implications
2–3 sentences specifically for a premium seller: note whether IV is likely 
to expand or contract, which sectors/ETFs may see outsized moves, and 
whether to be cautious sizing into any positions today given the catalyst 
backdrop.

Rules:
- Be concise. Total section should be readable in under 90 seconds.
- Never make specific trade recommendations.
- Use ET (Eastern Time) for all times.
- If data is missing or ambiguous, say so briefly rather than guessing.
"""


def build_market_overview_prompt(market_context: dict) -> list[dict]:
    """
    Returns a `messages` list suitable for the Anthropic Messages API.

    market_context = {
        "news":              [...],   # from market_data.fetch_market_news()
        "economic_calendar": [...],   # from market_data.fetch_economic_calendar()
    }
    """
    today_str = date.today().strftime("%A, %B %-d, %Y")

    # Summarise news for the prompt (keep tokens reasonable)
    news_block = _format_news(market_context.get("news", []))
    cal_block  = _format_calendar(market_context.get("economic_calendar", []))

    user_content = f"""Today is {today_str}. Generate the Market Overview section.

--- LATEST MARKET NEWS ---
{news_block}

--- ECONOMIC CALENDAR (next 3 days, US only) ---
{cal_block}
"""

    return [{"role": "user", "content": user_content}]


def get_system_prompt() -> str:
    return SYSTEM_PROMPT


# ─── Formatters ─────────────────────────────────────────────────────────────────

def _format_news(articles: list) -> str:
    if not articles:
        return "No news data available."
    lines = []
    for i, a in enumerate(articles[:12], 1):
        tickers = ", ".join(a.get("tickers", [])) or "N/A"
        lines.append(
            f"{i}. [{a.get('published_utc', '')[:16]}] {a.get('title', '')}\n"
            f"   Tickers: {tickers}\n"
            f"   Summary: {a.get('summary', '')[:200]}"
        )
    return "\n\n".join(lines)


def _format_calendar(events: list) -> str:
    if not events:
        return "No economic calendar data available (check FMP_API_KEY)."
    lines = []
    for ev in events:
        flag    = "🔴 HIGH" if ev.get("_high_impact") else "🟡 MED/LOW"
        prev    = ev.get("previous", "—")
        est     = ev.get("estimate", "—")
        actual  = ev.get("actual", "")
        act_str = f" | actual: {actual}" if actual else ""
        lines.append(
            f"{flag}  {ev.get('date', '')}  {ev.get('event', '')}\n"
            f"         previous: {prev} | forecast: {est}{act_str}"
        )
    return "\n".join(lines)
