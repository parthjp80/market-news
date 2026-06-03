"""
email_template.py  (market-news-only version)
Renders the pre-market report HTML email.
Sections: Header → Market Overview (Claude) → Economic Calendar → Overnight Headlines

report_data dict keys:
    date_str          - e.g. "Wednesday, June 4, 2026"
    market_overview   - markdown string from Claude
    economic_calendar - list of dicts from FMP
    top_news          - list of dicts from Massive.com
"""

import re


def _md_to_html(md: str) -> str:
    md = re.sub(r"^### (.+)$", r"<h3>\1</h3>", md, flags=re.MULTILINE)
    md = re.sub(r"^## (.+)$",  r"<h2>\1</h2>", md, flags=re.MULTILINE)
    md = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", md)
    md = re.sub(r"^[-•] (.+)$", r"<li>\1</li>", md, flags=re.MULTILINE)
    md = re.sub(r"(<li>.*?</li>\n?)+", lambda m: f"<ul>{m.group(0)}</ul>", md, flags=re.DOTALL)
    md = re.sub(r"\n{2,}", "</p><p>", md)
    return f"<p>{md}</p>"


def _render_calendar_row(ev: dict) -> str:
    high       = ev.get("_high_impact", False)
    dot        = "🔴" if high else "🟡"
    bold_open  = "<strong>" if high else ""
    bold_close = "</strong>" if high else ""
    actual     = ev.get("actual", "")
    actual_cell = f'<td style="padding:6px 8px; text-align:right; color:#16a34a;">{actual}</td>' if actual else '<td style="padding:6px 8px; text-align:right; color:#475569;">—</td>'
    time_part  = ev.get("date", "")[-8:-3] or "—"
    return f"""
    <tr style="border-bottom:1px solid #0f172a;">
      <td style="padding:6px 8px;">{dot}</td>
      <td style="padding:6px 8px; white-space:nowrap; color:#94a3b8;">{time_part} ET</td>
      <td style="padding:6px 8px;">{bold_open}{ev.get('event','')}{bold_close}</td>
      <td style="padding:6px 8px; text-align:right; color:#94a3b8;">{ev.get('previous','—')}</td>
      <td style="padding:6px 8px; text-align:right; color:#94a3b8;">{ev.get('estimate','—')}</td>
      {actual_cell}
    </tr>"""


def _render_news_item(item: dict, idx: int) -> str:
    tickers = " ".join(
        f'<span style="background:#1e3a5f; color:#60a5fa; padding:1px 6px; '
        f'border-radius:4px; font-size:11px; margin-right:3px;">{t}</span>'
        for t in item.get("tickers", [])[:4]
    )
    pub = item.get("published_utc", "")[:16].replace("T", " ")
    return f"""
    <tr>
      <td style="padding:10px 4px; vertical-align:top; color:#475569;
                 font-size:12px; width:20px;">{idx}</td>
      <td style="padding:10px 8px; border-bottom:1px solid #0f172a;">
        <a href="{item.get('url','#')}" style="color:#e2e8f0; text-decoration:none;
           font-weight:600; font-size:13px; line-height:1.4;">{item.get('title','')}</a>
        <div style="margin-top:5px; display:flex; gap:4px; flex-wrap:wrap;">
          {tickers}
          <span style="color:#475569; font-size:11px; margin-left:4px;">{pub}</span>
        </div>
      </td>
    </tr>"""


def render_report(data: dict) -> str:
    date_str          = data.get("date_str", "Today")
    market_overview   = _md_to_html(data.get("market_overview", ""))
    economic_calendar = [e for e in data.get("economic_calendar", []) if e.get("_high_impact")]
    top_news          = data.get("top_news", [])[:10]

    cal_rows = "".join(_render_calendar_row(e) for e in economic_calendar)
    if not cal_rows:
        cal_rows = '<tr><td colspan="6" style="padding:10px 8px; color:#475569;">No high-impact US events today.</td></tr>'

    news_rows = "".join(_render_news_item(n, i) for i, n in enumerate(top_news, 1))
    if not news_rows:
        news_rows = '<tr><td colspan="2" style="padding:10px 8px; color:#475569;">No news data available.</td></tr>'

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Pre-Market Report — {date_str}</title>
</head>
<body style="margin:0; padding:0; background:#0f172a;
             font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
             color:#e2e8f0;">

  <table width="100%" cellpadding="0" cellspacing="0" style="background:#0f172a;">
  <tr><td align="center" style="padding:24px 16px;">
  <table width="640" cellpadding="0" cellspacing="0" style="max-width:640px; width:100%;">

    <!-- Header -->
    <tr>
      <td style="background:linear-gradient(135deg,#1e40af,#4f46e5);
                 border-radius:12px 12px 0 0; padding:24px 28px;">
        <div style="font-size:22px; font-weight:800; color:#fff;
                    letter-spacing:-.02em;">📈 Pre-Market Report</div>
        <div style="font-size:13px; color:#bfdbfe; margin-top:4px;">{date_str}</div>
      </td>
    </tr>

    <!-- Market Overview -->
    <tr>
      <td style="background:#1e293b; padding:24px 28px;
                 border-left:4px solid #4f46e5; margin-top:8px;">
        <div style="font-size:11px; text-transform:uppercase; letter-spacing:.08em;
                    color:#818cf8; margin-bottom:14px;">🌍 Market Overview &amp; Analysis</div>
        <div style="font-size:14px; line-height:1.75; color:#cbd5e1;">
          {market_overview}
        </div>
      </td>
    </tr>

    <tr><td style="height:10px; background:#0f172a;"></td></tr>

    <!-- Economic Calendar -->
    <tr>
      <td style="background:#1e293b; border-radius:8px; padding:20px 24px;">
        <div style="font-size:11px; text-transform:uppercase; letter-spacing:.08em;
                    color:#818cf8; margin-bottom:14px;">📅 Economic Calendar — High Impact</div>
        <table width="100%" cellpadding="0" cellspacing="0"
               style="font-size:13px; color:#cbd5e1;">
          <thead>
            <tr style="color:#475569; font-size:11px; text-transform:uppercase;
                       border-bottom:1px solid #0f172a;">
              <th style="padding:4px 8px; text-align:left; width:20px;"></th>
              <th style="padding:4px 8px; text-align:left;">Time</th>
              <th style="padding:4px 8px; text-align:left;">Event</th>
              <th style="padding:4px 8px; text-align:right;">Prev</th>
              <th style="padding:4px 8px; text-align:right;">Est</th>
              <th style="padding:4px 8px; text-align:right;">Actual</th>
            </tr>
          </thead>
          <tbody>{cal_rows}</tbody>
        </table>
      </td>
    </tr>

    <tr><td style="height:10px; background:#0f172a;"></td></tr>

    <!-- Overnight Headlines -->
    <tr>
      <td style="background:#1e293b; border-radius:8px; padding:20px 24px;">
        <div style="font-size:11px; text-transform:uppercase; letter-spacing:.08em;
                    color:#818cf8; margin-bottom:14px;">📰 Overnight Headlines</div>
        <table width="100%" cellpadding="0" cellspacing="0">
          <tbody>{news_rows}</tbody>
        </table>
      </td>
    </tr>

    <!-- Footer -->
    <tr>
      <td style="padding:16px 24px; border-top:1px solid #1e293b;">
        <div style="font-size:11px; color:#334155; text-align:center;">
          Generated at 8:30 AM ET &nbsp;·&nbsp; News: Massive.com
          &nbsp;·&nbsp; Calendar: FMP &nbsp;·&nbsp; Analysis: Claude AI
          &nbsp;·&nbsp; Not financial advice.
        </div>
      </td>
    </tr>

  </table>
  </td></tr>
  </table>

</body>
</html>"""
