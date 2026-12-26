#!/usr/bin/env python3
"""Collect the numbers behind the stats panel and the buttons from GitHub's public data.

Adds up every public repository of one account, except forks and the profile
repository itself.

Usage: GH_TOKEN=... facts.py login output.json
"""
import json
import os
import sys
from datetime import datetime, timezone
from urllib.request import Request, urlopen

REPOSITORIES = """
query($login: String!, $after: String) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 50, after: $after, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        name
        stargazerCount
        forkCount
        languages(first: 20) { edges { size node { name } } }
        releases(first: 50) { totalCount nodes { releaseAssets(first: 100) { nodes { downloadCount } } } }
        stargazers(first: 100) { pageInfo { hasNextPage endCursor } edges { starredAt } }
      }
    }
  }
}"""

STARS = """
query($login: String!, $name: String!, $after: String) {
  repository(owner: $login, name: $name) {
    stargazers(first: 100, after: $after) { pageInfo { hasNextPage endCursor } edges { starredAt } }
  }
}"""


def ask(query, **variables):
    request = Request("https://api.github.com/graphql", json.dumps({"query": query, "variables": variables}).encode(),
                      {"Authorization": f"bearer {os.environ['GH_TOKEN']}", "User-Agent": "profile-art"})
    with urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        sys.exit("GitHub refused the query: " + "; ".join(e["message"] for e in answer["errors"]))
    return answer["data"]


def pages(first, more):
    """Yield a connection and every page after it."""
    page = first
    while True:
        yield page
        if not page["pageInfo"]["hasNextPage"]:
            return
        page = more(page["pageInfo"]["endCursor"])


def collect(login):
    facts = {"updated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "stars": [], "forks": 0, "releases": 0, "downloads": 0, "languages": {}, "projects": {}}

    def repositories(after=None):
        user = ask(REPOSITORIES, login=login, after=after)["user"]
        facts["followers"] = user["followers"]["totalCount"]
        return user["repositories"]

    for page in pages(repositories(), repositories):
        for repo in page["nodes"]:
            if repo["name"].lower() == login.lower():
                continue
            facts["projects"][repo["name"]] = repo["stargazerCount"]
            facts["forks"] += repo["forkCount"]
            facts["releases"] += repo["releases"]["totalCount"]
            facts["downloads"] += sum(a["downloadCount"] for r in repo["releases"]["nodes"] for a in r["releaseAssets"]["nodes"])
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                facts["languages"][name] = facts["languages"].get(name, 0) + edge["size"]
            stars = pages(repo["stargazers"], lambda after: ask(STARS, login=login, name=repo["name"], after=after)["repository"]["stargazers"])
            facts["stars"] += [edge["starredAt"] for part in stars for edge in part["edges"]]
    facts["stars"].sort()
    return facts


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    facts = collect(sys.argv[1])
    with open(sys.argv[2], "w") as f:
        json.dump(facts, f)
    print(f"{facts['followers']} followers, {len(facts['stars'])} stars, {facts['forks']} forks, {facts['releases']} releases, {facts['downloads']} downloads, {len(facts['languages'])} languages")


if __name__ == "__main__":
    main()
