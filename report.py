"""
report.py  (market-news-only version)
Fetches market news + economic calendar → Claude analysis → Gmail SMTP.
No tastytrade / ThinkorSwim / positions data.

Required env vars:
  MASSIVE_API_KEY     - Massive.com market data & news
  ANTHROPIC_API_KEY   - Claude analysis
  FMP_API_KEY         - Economic calendar (free at financialmodelingprep.com)
  GMAIL_USER          - Sender address
  GMAIL_APP_PASSWORD  - Gmail app password
  REPORT_TO           - Recipient address (defaults to GMAIL_USER)
"""

import os
import smtplib
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import anthropic

from market_data import fetch_all_market_context
from prompts import build_market_overview_prompt, get_system_prompt
from email_template import render_report


def generate_market_overview(market_context: dict) -> str:
    client   = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    messages = build_market_overview_prompt(market_context)

    response = client.messages.create(
        model      = "claude-sonnet-4-6",
        max_tokens = 1200,
        system     = get_system_prompt(),
        messages   = messages,
    )
    return response.content[0].text


def send_report(html: str, date_str: str) -> None:
    gmail_user = os.environ["GMAIL_USER"]
    gmail_pass = os.environ["GMAIL_APP_PASSWORD"]
    to_addr    = os.environ.get("REPORT_TO", gmail_user)

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"📈 Pre-Market Report — {date_str}"
    msg["From"]    = gmail_user
    msg["To"]      = to_addr
    msg.attach(MIMEText(html, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(gmail_user, gmail_pass)
        server.sendmail(gmail_user, to_addr, msg.as_string())
    print(f"[report] Email sent to {to_addr}")


def main():
    today    = date.today()
    date_str = today.strftime("%A, %B %-d, %Y")

    print("[report] Fetching market context (news + econ calendar)…")
    market_context = fetch_all_market_context()

    print("[report] Generating Market Overview via Claude…")
    overview_md = generate_market_overview(market_context)

    print("[report] Rendering HTML email…")
    html = render_report({
        "date_str":          date_str,
        "market_overview":   overview_md,
        "economic_calendar": market_context["economic_calendar"],
        "top_news":          market_context["news"],
    })

    print("[report] Sending email…")
    send_report(html, date_str)
    print("[report] Done.")


if __name__ == "__main__":
    main()
