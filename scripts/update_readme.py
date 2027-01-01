"""Rebuild README.md from public GitHub data: merged and open pull requests
PohTeyToe has sent to other people's projects. Runs daily in GitHub Actions."""

import json
import os
import re
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone

USER = "PohTeyToe"
TOKEN = os.environ["GITHUB_TOKEN"]

# Short plain descriptions; anything missing falls back to the repo's own.
ABOUT = {
    "mdx-editor/editor": "a Markdown editor for React",
    "stablyai/orca": "runs a team of coding agents on your own subscriptions",
    "Threadlines/threadlines": "a desktop app for Claude Code, Codex and other coding agents",
    "dizys/t3code-docker": "runs T3 Code in Docker, with a built-in control panel",
    "l0ng-ai/openidea": "an open source IDE for running coding agents in parallel",
    "microsoft/FreeHand": "a minimal harness for coding agents",
    "assistant-ui/assistant-ui": "React components for AI chat",
    "TanStack/virtual": "virtual scrolling for long lists",
    "radix-ui/primitives": "accessible React UI building blocks",
    "mui/base-ui": "unstyled React components from MUI",
    "react-hook-form/react-hook-form": "forms for React",
    "chartjs/Chart.js": "charts for the web",
    "chakra-ui/zag": "UI state machines behind Chakra and Ark",
    "usememos/memos": "a self-hosted notes app",
    "genspark-ai/genoffice": "an open source office suite with a built-in AI agent",
    "bytedance/deer-flow": "an open source agent that researches, codes and creates",
    "ironcalc/IronCalc": "an open source spreadsheet engine",
    "infiniflow/ragflow": "lets AI agents search and use your documents",
    "chhoumann/t3-pstack": "a set of agent skills for T3 Code",
    "unovue/reka-ui": "accessible UI components for Vue",
}


def search(query):
    nodes, cursor = [], None
    while True:
        after = f', after: "{cursor}"' if cursor else ""
        q = (
            "{ search(query: %s, type: ISSUE, first: 100%s) {"
            " pageInfo { hasNextPage endCursor }"
            " nodes { ... on PullRequest { title url mergedAt createdAt"
            " repository { nameWithOwner description url owner { login } } } } } }"
        ) % (json.dumps(query), after)
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=json.dumps({"query": q}).encode(),
            headers={"Authorization": f"bearer {TOKEN}"},
        )
        data = json.load(urllib.request.urlopen(req))["data"]["search"]
        nodes += [n for n in data["nodes"] if n]
        if not data["pageInfo"]["hasNextPage"]:
            return nodes
        cursor = data["pageInfo"]["endCursor"]


def plain(title):
    title = re.sub(r"^[^\w\[]+", "", title)  # leading emoji
    title = re.sub(r"^\[[^\]]+\]\s*", "", title)  # [popups] style prefixes
    title = re.sub(r"^\w+(\([^)]*\))?!?:\s*", "", title)  # fix(scope): prefixes
    return title[:1].upper() + title[1:]


DISPLAY = {
    "mdx-editor/editor": "MDXEditor",
    "radix-ui/primitives": "Radix",
    "mui/base-ui": "Base UI",
    "TanStack/virtual": "TanStack Virtual",
    "react-hook-form/react-hook-form": "React Hook Form",
    "Threadlines/threadlines": "Threadlines",
    "dizys/t3code-docker": "t3code-docker",
    "l0ng-ai/openidea": "OpenIDEA",
    "stablyai/orca": "Orca",
    "chakra-ui/zag": "Zag",
    "microsoft/FreeHand": "Microsoft FreeHand",
    "usememos/memos": "Memos",
}


def show(repo):
    return DISPLAY.get(repo, repo.split("/")[1])


# Merged and later undone by the project, so they no longer count.
REVERTED = {"https://github.com/react-hook-form/react-hook-form/pull/14245"}

merged = search(f"author:{USER} is:pr is:public is:merged -user:{USER}")
merged = [n for n in merged if n["url"] not in REVERTED]
open_prs = search(f"author:{USER} is:pr is:public is:open -user:{USER}")
merged.sort(key=lambda n: n["mergedAt"], reverse=True)

counts = Counter(n["repository"]["nameWithOwner"] for n in merged)
info = {n["repository"]["nameWithOwner"]: n["repository"] for n in merged}
open_repos = {n["repository"]["nameWithOwner"] for n in open_prs}

lines = []
for repo, count in counts.most_common():
    r = info[repo]
    about = ABOUT.get(repo)
    if not about:
        first = re.split(r"(?<=[.!?])\s", (r["description"] or "").strip())[0].rstrip(".")
        about = first[:1].lower() + first[1:] if len(first) <= 90 else ""
    link = f"{r['url']}/pulls?q=is%3Apr+author%3A{USER}+is%3Amerged"
    lines.append(f"- **[{show(repo)}]({link})** ({count}){': ' + about if about else ''}")

recent = [
    f"- [{plain(n['title'])}]({n['url']}) in {show(n['repository']['nameWithOwner'])}"
    for n in merged[:6]
]

now = datetime.now(timezone.utc)
today = f"{now:%B} {now.day}, {now.year}"
readme = f"""# Abdallah Safi

Computer Engineering student at TMU. I build AI products and full-stack apps with TypeScript, React and Node, and I fix bugs in the open source tools I use.

## Open source

{len(merged)} merged pull requests across {len(counts)} projects, with {len(open_prs)} more in review across {len(open_repos)} projects.

{chr(10).join(lines)}

### Latest merged

{chr(10).join(recent)}

[All my open source pull requests](https://github.com/pulls?q=is%3Apr+author%3A{USER}+-user%3A{USER})

## Elsewhere

[Portfolio](https://abdallah-safi.vercel.app)

<sub>Updated from GitHub every few hours. Last update {today}.</sub>
"""

with open("README.md", "w", encoding="utf-8") as f:
    f.write(readme)
