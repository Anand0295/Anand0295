#!/usr/bin/env python3
"""
Scrape real daily contribution counts from GitHub's public, unauthenticated
contributions endpoint (the same fragment the profile page itself uses) and
write data/contributions.json with the raw days plus derived stats
(current streak, longest streak, best day, monthly totals).

No token, no auth, no GraphQL -- just the public HTML GitHub already serves.
Run daily by .github/workflows/update-profile-art.yml.
"""
import datetime
import json
import os
import re
import sys

import requests
from bs4 import BeautifulSoup

USERNAME = os.environ.get("GH_PROFILE_USER", "Anand0295")
URL = f"https://github.com/users/{USERNAME}/contributions"
OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "contributions.json")


def fetch_days():
    resp = requests.get(URL, headers={"User-Agent": "profile-readme-bot/1.0"}, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    cells = soup.select("td.ContributionCalendar-day")
    if not cells:
        print("no calendar cells found -- github markup may have changed", file=sys.stderr)
        sys.exit(1)

    days = []
    for td in cells:
        date = td.get("data-date")
        if not date:
            continue
        td_id = td.get("id")
        tooltip_el = soup.find("tool-tip", attrs={"for": td_id}) if td_id else None
        text = tooltip_el.get_text(strip=True) if tooltip_el else ""
        if re.search(r"no contributions", text, re.I):
            count = 0
        else:
            m = re.match(r"(\d+)", text)
            count = int(m.group(1)) if m else 0
        days.append({"date": date, "count": count, "level": int(td.get("data-level") or 0)})

    h2 = soup.find("h2")
    h2_text = h2.get_text(" ", strip=True) if h2 else ""
    h2_m = re.search(r"([\d,]+)\s+contribution", h2_text, re.I)
    header_total = int(h2_m.group(1).replace(",", "")) if h2_m else None

    days.sort(key=lambda d: d["date"])
    return days, header_total


def compute_current_streak(days):
    idx = len(days) - 1
    if days[idx]["count"] == 0:
        idx -= 1  # today isn't over yet -- don't break the streak on it
    streak = 0
    end_idx = idx
    while idx >= 0 and days[idx]["count"] > 0:
        streak += 1
        idx -= 1
    start_idx = idx + 1
    if streak == 0:
        return 0, None, None
    return streak, days[start_idx]["date"], days[end_idx]["date"]


def compute_longest_streak(days):
    longest = run = 0
    longest_start = longest_end = None
    run_start_idx = None
    for i, d in enumerate(days):
        if d["count"] > 0:
            if run == 0:
                run_start_idx = i
            run += 1
            if run > longest:
                longest = run
                longest_start = days[run_start_idx]["date"]
                longest_end = days[i]["date"]
        else:
            run = 0
    return longest, longest_start, longest_end


def github_headers():
    headers = {"User-Agent": "profile-readme-bot/1.0", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def fetch_commit_count(repo_name):
    """Return total commit count on default branch using Link pagination header."""
    url = f"https://api.github.com/repos/{USERNAME}/{repo_name}/commits?per_page=1"
    resp = requests.get(url, headers=github_headers(), timeout=15)
    if not resp.ok:
        return None
    link = resp.headers.get("Link", "")
    m = re.search(r'page=(\d+)>;\s*rel="last"', link)
    if m:
        return int(m.group(1))
    data = resp.json()
    return len(data) if isinstance(data, list) else None


def fetch_profile_and_repos():
    """Fetch live profile metadata, repo counts, and featured repo stats."""
    hdrs = github_headers()
    profile = {}
    try:
        u = requests.get(f"https://api.github.com/users/{USERNAME}", headers=hdrs, timeout=15)
        if u.ok:
            uj = u.json()
            profile = {
                "name": uj.get("name") or USERNAME,
                "bio": (uj.get("bio") or "").strip(),
                "location": (uj.get("location") or "").strip(),
                "public_repos": uj.get("public_repos", 0),
            }
    except Exception:
        pass

    repos_list = []
    try:
        r = requests.get(
            f"https://api.github.com/users/{USERNAME}/repos?per_page=100&type=owner",
            headers=hdrs,
            timeout=15,
        )
        if r.ok:
            repos_list = [x for x in r.json() if not x.get("fork")]
    except Exception:
        pass

    apps_count = sum(1 for x in repos_list if x.get("homepage"))
    quant_kw = ("nse", "stock", "loan", "customer", "spending", "quant", "fin", "trader")
    quant_count = sum(
        1 for x in repos_list if any(k in (x.get("name", "") + " " + (x.get("description") or "")).lower() for k in quant_kw)
    )
    nlp_commits = fetch_commit_count("NLP") or 45

    featured_names = ["Brain_Bleed_Detection_CT", "NASA_TESS_Exoplanet_Vetting", "NLP"]
    by_name = {x["name"]: x for x in repos_list}
    featured = {}
    for name in featured_names:
        info = by_name.get(name, {})
        featured[name] = {
            "description": info.get("description") or "",
            "language": info.get("language") or "Python",
            "stars": info.get("stargazers_count", 0),
            "commits": fetch_commit_count(name),
            "has_homepage": bool(info.get("homepage")),
        }

    return {
        "profile": profile,
        "counts": {
            "apps": apps_count or len(repos_list),
            "quant": quant_count,
            "nlp_commits": nlp_commits,
            "public_repos": len(repos_list),
        },
        "featured_repos": featured,
    }


def build_data(days, header_total=None):
    total = header_total if header_total is not None else sum(d["count"] for d in days)
    active_days = sum(1 for d in days if d["count"] > 0)
    best = max(days, key=lambda d: d["count"])
    cur_len, cur_start, cur_end = compute_current_streak(days)
    long_len, long_start, long_end = compute_longest_streak(days)

    monthly = {}
    for d in days:
        key = d["date"][:7]
        monthly[key] = monthly.get(key, 0) + d["count"]
    monthly_list = [{"month": k, "total": v} for k, v in sorted(monthly.items())]

    live = fetch_profile_and_repos()

    return {
        "username": USERNAME,
        "generated_at": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "range": {"start": days[0]["date"], "end": days[-1]["date"]},
        "total_contributions": total,
        "active_days": active_days,
        "avg_per_active_day": round(total / active_days, 1) if active_days else 0,
        "current_streak": {"length": cur_len, "start": cur_start, "end": cur_end},
        "longest_streak": {"length": long_len, "start": long_start, "end": long_end},
        "best_day": {"date": best["date"], "count": best["count"]},
        "monthly": monthly_list,
        "days": days,
        **live,
    }


if __name__ == "__main__":
    days, header_total = fetch_days()
    data = build_data(days, header_total)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w") as f:
        json.dump(data, f, indent=2)
    print(f"wrote {OUT_PATH}: {data['total_contributions']} contributions, "
          f"current streak {data['current_streak']['length']}, "
          f"longest streak {data['longest_streak']['length']}")
