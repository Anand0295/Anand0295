#!/usr/bin/env python3
"""Fetch GitHub contribution calendar for Anand0295 into data/contributions.json."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Anand0295")
ROOT = Path(__file__).resolve().parent.parent
OUT_PATH = ROOT / "data" / "contributions.json"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def fetch_via_graphql(token: str) -> dict:
    """Fetch exact contribution calendar using GitHub GraphQL API."""
    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": USERNAME}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-readme-cards",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode())
    if "errors" in data:
        raise RuntimeError(f"GraphQL errors: {data['errors']}")
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def fetch_via_html() -> dict:
    """Scrape GitHub's public contributions calendar HTML as a tokenless fallback."""
    url = f"https://github.com/users/{USERNAME}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    # Map td id -> (date, level)
    td_pattern = re.compile(
        r'<td[^>]*?id="([^"]+)"[^>]*?data-date="(\d{4}-\d{2}-\d{2})"[^>]*?data-level="(\d)"',
        re.DOTALL,
    )
    # Also support attribute order variations
    cells_by_date: dict[str, dict] = {}
    id_to_date: dict[str, str] = {}

    for tag in re.findall(r"<td\b[^>]*ContributionCalendar-day[^>]*>", html):
        date_m = re.search(r'data-date="(\d{4}-\d{2}-\d{2})"', tag)
        level_m = re.search(r'data-level="(\d)"', tag)
        id_m = re.search(r'id="([^"]+)"', tag)
        if not date_m:
            continue
        date_str = date_m.group(1)
        level = int(level_m.group(1)) if level_m else 0
        if id_m:
            id_to_date[id_m.group(1)] = date_str
        cells_by_date[date_str] = {"date": date_str, "contributionCount": 0, "level": level}

    # Parse <tool-tip for="contribution-day-component-..." ...>12 contributions on ...</tool-tip>
    for for_id, text in re.findall(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        date_str = id_to_date.get(for_id)
        if not date_str or date_str not in cells_by_date:
            continue
        m = re.match(r"(\d+)\s+contribution", text.strip())
        if m:
            cells_by_date[date_str]["contributionCount"] = int(m.group(1))

    sorted_dates = sorted(cells_by_date.keys())
    weeks: list[dict] = []
    current_week: list[dict] = []
    for date_str in sorted_dates:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        # GitHub weekday: Sunday=0 .. Saturday=6
        weekday = (dt.weekday() + 1) % 7
        if weekday == 0 and current_week:
            weeks.append({"contributionDays": current_week})
            current_week = []
        item = cells_by_date[date_str]
        current_week.append(
            {
                "date": date_str,
                "contributionCount": item["contributionCount"],
                "weekday": weekday,
            }
        )
    if current_week:
        weeks.append({"contributionDays": current_week})

    total = sum(d["contributionCount"] for w in weeks for d in w["contributionDays"])
    return {"totalContributions": total, "weeks": weeks}


def enrich_calendar(cal: dict) -> dict:
    """Compute streaks, active days, busiest day, and monthly totals."""
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    days.sort(key=lambda d: d["date"])

    active_days = sum(1 for d in days if d["contributionCount"] > 0)
    busiest = max(days, key=lambda d: d["contributionCount"], default={"date": "", "contributionCount": 0})

    # Longest and current streak
    longest_streak = 0
    running = 0
    for d in days:
        if d["contributionCount"] > 0:
            running += 1
            longest_streak = max(longest_streak, running)
        else:
            running = 0

    current_streak = 0
    # Allow today to be 0 if yesterday was active, otherwise count backwards
    idx = len(days) - 1
    if idx >= 0 and days[idx]["contributionCount"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["contributionCount"] > 0:
        current_streak += 1
        idx -= 1

    # Monthly totals across the last 12 months in the calendar
    monthly_map: dict[str, int] = {}
    for d in days:
        ym = d["date"][:7]
        monthly_map[ym] = monthly_map.get(ym, 0) + d["contributionCount"]

    month_keys = sorted(monthly_map.keys())[-12:]
    months = []
    for ym in month_keys:
        dt = datetime.strptime(ym + "-01", "%Y-%m-%d")
        months.append({"ym": ym, "label": dt.strftime("%b"), "count": monthly_map[ym]})

    return {
        "username": USERNAME,
        "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "totalContributions": cal["totalContributions"],
        "activeDays": active_days,
        "currentStreak": current_streak,
        "longestStreak": longest_streak,
        "busiestDay": {"date": busiest["date"], "count": busiest["contributionCount"]},
        "months": months,
        "weeks": cal["weeks"],
    }


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        try:
            cal = fetch_via_graphql(token)
        except Exception as exc:
            print(f"GraphQL failed ({exc}), falling back to HTML scrape...")
            cal = fetch_via_html()
    else:
        cal = fetch_via_html()

    enriched = enrich_calendar(cal)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(enriched, indent=2) + "\n", encoding="utf-8")
    print(
        f"Saved {OUT_PATH}: total={enriched['totalContributions']}, "
        f"activeDays={enriched['activeDays']}, currentStreak={enriched['currentStreak']}, "
        f"longestStreak={enriched['longestStreak']}, busiest={enriched['busiestDay']}"
    )


if __name__ == "__main__":
    main()
