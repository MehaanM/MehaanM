#!/usr/bin/env python3
"""Collect the numbers behind the stats panel and the buttons from GitHub's public data.

Adds up every public repository of one account, except forks and the profile
repository itself.

Everything read here is public, so the token is optional. It only raises the
number of requests GitHub allows per hour. What GitHub does not tell a workflow
is when each star arrived, so stars.json keeps the history as rows of time and
total, and every run adds one.

Usage: [GH_TOKEN=...] facts.py login stars.json output.json
"""
import json
import os
import re
import sys
from datetime import datetime, timezone
from urllib.error import HTTPError
from urllib.request import Request, urlopen

API = "https://api.github.com"


def ask(url):
    """Fetch one page. Returns the answer and the address of the page after it, if there is one."""
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "profile-art", "X-GitHub-Api-Version": "2022-11-28"}
    if os.environ.get("GH_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GH_TOKEN']}"
    try:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            after = re.search(r'<([^>]+)>; rel="next"', response.headers.get("Link") or "")
            return json.load(response), after and after[1]
    except HTTPError as error:
        sys.exit(f"GitHub refused {url}: {error.code} {error.read().decode(errors='replace')[:200]}")


def every(path):
    """Yield the items of a list, page after page."""
    url = f"{API}/{path}?per_page=100"
    while url:
        items, url = ask(url)
        yield from items


def collect(login):
    facts = {"followers": ask(f"{API}/users/{login}")[0]["followers"], "forks": 0, "releases": 0, "downloads": 0, "languages": {}, "projects": {}}
    for repo in every(f"users/{login}/repos"):
        if repo["fork"] or repo["private"] or repo["name"].lower() == login.lower():
            continue
        path = f"repos/{login}/{repo['name']}"
        facts["projects"][repo["name"]] = repo["stargazers_count"]
        facts["forks"] += repo["forks_count"]
        for release in every(f"{path}/releases"):
            facts["releases"] += 1
            facts["downloads"] += sum(asset["download_count"] for asset in release["assets"])
        for name, size in ask(f"{API}/{path}/languages")[0].items():
            facts["languages"][name] = facts["languages"].get(name, 0) + size
    return facts


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    login, stars, output = sys.argv[1:]
    facts = collect(login)
    now, total = f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%MZ}", sum(facts["projects"].values())
    with open(stars) as f:
        history = [row for row in json.load(f) if row[0] < now]
    if [count for _, count in history[-2:]] == [total, total]:
        history.pop()  # still the same total, so the last row only moves on
    facts["history"] = history + [[now, total]]
    with open(stars, "w") as f:
        f.write("[\n" + ",\n".join(map(json.dumps, facts["history"])) + "\n]\n")
    with open(output, "w") as f:
        json.dump(facts, f)
    print(f"{facts['followers']} followers, {total} stars, {facts['forks']} forks, {facts['releases']} releases, {facts['downloads']} downloads, {len(facts['languages'])} languages")


if __name__ == "__main__":
    main()
