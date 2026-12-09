#!/usr/bin/env python3
"""
Refreshes data/stats.json from the GitHub GraphQL API, then rebuilds the stats cards
(assets/stats.svg, assets/langs.svg, assets/activity.svg).

    GITHUB_TOKEN=<token> python scripts/fetch_stats.py

In GitHub Actions the built-in GITHUB_TOKEN is enough (see .github/workflows/stats.yml).
Locally, any personal access token works; no scopes are needed for public data.
Standard library only, apart from what build_assets.py needs (fonttools, brotli).
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_assets  # noqa: E402

DATA = HERE.parent / "data" / "stats.json"
USER = os.environ.get("STATS_USER") or os.environ.get("GITHUB_REPOSITORY_OWNER") or "mdalmarzan"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes {
        stargazerCount
        forkCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name } } }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { firstDay contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def fetch(token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if payload.get("errors") or not (payload.get("data") or {}).get("user"):
        raise SystemExit(f"GitHub API error: {payload.get('errors') or 'user not found'}")
    return payload["data"]["user"]


def transform(u: dict, today: dt.date | None = None) -> dict:
    today = today or dt.date.today()
    repos = u["repositories"]["nodes"]
    langs: collections.Counter = collections.Counter()
    for r in repos:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = sorted((dt.date.fromisoformat(d["date"]), d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"])
    days = [x for x in days if x[0] <= today]
    longest = run = 0
    for _, n in days:
        run = run + 1 if n else 0
        longest = max(longest, run)
    current, rev = 0, days[::-1]
    i = 1 if rev and rev[0][1] == 0 else 0  # an empty today does not break a streak
    while i < len(rev) and rev[i][1]:
        current, i = current + 1, i + 1
    weekly = [[w["firstDay"], sum(d["contributionCount"] for d in w["contributionDays"])] for w in cal["weeks"]]
    return {
        "user": USER, "updated": today.isoformat(), "source": "GitHub GraphQL API",
        "repos": u["repositories"]["totalCount"], "stars": sum(r["stargazerCount"] for r in repos),
        "forks": sum(r["forkCount"] for r in repos), "followers": u["followers"]["totalCount"],
        "contributions": cal["totalContributions"], "streak_current": current, "streak_longest": longest,
        "langs_basis": "code size", "langs": [{"name": k, "weight": v} for k, v in langs.most_common()],
        "weekly": weekly,
    }


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        raise SystemExit("Set GITHUB_TOKEN (any token works for public data).")
    data = transform(fetch(token))
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    build_assets.build_stats()
    print(f"{USER}: {data['contributions']} contributions, {data['repos']} repos, "
          f"streak {data['streak_current']}/{data['streak_longest']}, {len(data['langs'])} languages")


if __name__ == "__main__":
    main()
