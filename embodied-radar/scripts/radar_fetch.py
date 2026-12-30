#!/usr/bin/env python3
"""Zero-dependency arXiv cs.RO + GitHub embodied AI frontier radar collector."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

STATE_PATH = Path.home() / ".config" / "embodied-radar" / "state.json"

DEFAULT_REPOS = [
    "Physical-Intelligence/openpi",
    "huggingface/lerobot",
    "isaac-sim/IsaacLab",
]

TRACK_KEYWORDS: dict[str, list[str]] = {
    "vla_realtime": [
        "vla", "vision-language-action", "flow matching", "action chunk",
        "real-time chunking", "diffusion policy", "cuda graph", "latency", "inference",
    ],
    "rua_orchestration": [
        "robot-use agent", "embodied agent", "hierarchical", "skill", "orchestration",
        "interrupt", "recovery", "safety envelope", "system 2", "vlm",
    ],
    "dexterous_recovery": [
        "dexterous", "tactile", "contact-rich", "visual servo", "dagger",
        "recovery", "grasp", "manipulation", "bimanual", "ood",
    ],
    "robotics_systems": [
        "rust", "zero-copy", "dds", "ros 2", "middleware", "dlpack", "sim-to-real",
        "real-time control", "teleoperation",
    ],
}


def load_state() -> dict[str, Any]:
    if STATE_PATH.is_file():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {"seen_ids": [], "last_run_at": None}


def save_state(state: dict[str, Any]) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Keep recent 400 seen IDs bounded
    state["seen_ids"] = list(dict.fromkeys(state.get("seen_ids", [])))[-400:]
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def score_text(text: str) -> tuple[int, list[str]]:
    lower = text.lower()
    score = 0
    matched_tracks: list[str] = []
    for track, kws in TRACK_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in lower)
        if hits > 0:
            score += hits * 2
            matched_tracks.append(track)
    return score, matched_tracks


def fetch_arxiv_papers(days: int, max_results: int, seen: set[str]) -> tuple[list[dict[str, Any]], str | None]:
    query = urllib.parse.quote(
        'cat:cs.RO AND (all:"vision-language-action" OR all:"flow matching" OR all:"diffusion policy" '
        'OR all:"dexterous" OR all:"bimanual" OR all:"tactile" OR all:"real-time")'
    )
    url = (
        f"https://export.arxiv.org/api/query?search_query={query}"
        f"&sortBy=submittedDate&sortOrder=descending&max_results={max_results}"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "embodied-radar/1.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except Exception as exc:
        return [], f"arXiv fetch failed: {exc}"

    ns = {"atom": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(raw)
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)
    papers: list[dict[str, Any]] = []

    for entry in root.findall("atom:entry", ns):
        id_url = (entry.findtext("atom:id", default="", namespaces=ns) or "").strip()
        m = re.search(r"(\d{4}\.\d{4,5})", id_url)
        arxiv_id = f"arxiv:{m.group(1)}" if m else id_url
        if arxiv_id in seen:
            continue

        published_str = (entry.findtext("atom:published", default="", namespaces=ns) or "").strip()
        try:
            pub_dt = dt.datetime.fromisoformat(published_str.replace("Z", "+00:00"))
        except ValueError:
            pub_dt = dt.datetime.now(dt.timezone.utc)
        if pub_dt < cutoff:
            continue

        title = re.sub(r"\s+", " ", (entry.findtext("atom:title", default="", namespaces=ns) or "")).strip()
        summary = re.sub(r"\s+", " ", (entry.findtext("atom:summary", default="", namespaces=ns) or "")).strip()
        authors = [
            (a.findtext("atom:name", default="", namespaces=ns) or "").strip()
            for a in entry.findall("atom:author", ns)
        ][:4]
        score, tracks = score_text(f"{title} {summary}")
        if score <= 0:
            continue
        papers.append({
            "id": arxiv_id,
            "title": title,
            "published": published_str[:10],
            "url": id_url,
            "authors": authors,
            "score": score,
            "tracks": tracks,
            "summary": summary[:420] + ("..." if len(summary) > 420 else ""),
        })

    papers.sort(key=lambda p: (p["score"], p["published"]), reverse=True)
    return papers, None


def fetch_repo_updates(repos: list[str], days: int, seen: set[str]) -> tuple[list[dict[str, Any]], list[str]]:
    since_iso = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    updates: list[dict[str, Any]] = []
    warnings: list[str] = []

    for repo in repos:
        url = f"https://api.github.com/repos/{repo}/commits?since={since_iso}&per_page=5"
        try:
            req = urllib.request.Request(
                url,
                headers={
                    "User-Agent": "embodied-radar/1.0",
                    "Accept": "application/vnd.github+json",
                },
            )
            with urllib.request.urlopen(req, timeout=12) as resp:
                commits = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            warnings.append(f"GitHub fetch failed for {repo}: {exc}")
            continue

        if not isinstance(commits, list):
            continue
        for c in commits:
            sha = str(c.get("sha", ""))[:7]
            item_id = f"gh:{repo}@{sha}"
            if not sha or item_id in seen:
                continue
            commit_obj = c.get("commit", {})
            msg = str(commit_obj.get("message", "")).splitlines()[0].strip()
            date = str(commit_obj.get("author", {}).get("date", ""))[:10]
            score, tracks = score_text(f"{repo} {msg}")
            updates.append({
                "id": item_id,
                "repo": repo,
                "sha": sha,
                "date": date,
                "message": msg[:180],
                "url": c.get("html_url", f"https://github.com/{repo}/commit/{sha}"),
                "score": score + 1,
                "tracks": tracks,
            })

    updates.sort(key=lambda u: (u["score"], u["date"]), reverse=True)
    return updates, warnings


def cmd_fetch(args: argparse.Namespace) -> int:
    state = load_state()
    seen = set(state.get("seen_ids", []))
    papers, arxiv_err = fetch_arxiv_papers(args.days, args.max_papers, seen)
    repo_updates, gh_warns = fetch_repo_updates(DEFAULT_REPOS, args.days, seen)

    warnings: list[str] = []
    if arxiv_err:
        warnings.append(arxiv_err)
    warnings.extend(gh_warns)

    payload = {
        "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "window_days": args.days,
        "recommended_cap": {"papers": 2, "repo_updates": 1},
        "papers_candidates": papers[:8],
        "repo_candidates": repo_updates[:6],
        "warnings": warnings,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_mark_seen(args: argparse.Namespace) -> int:
    state = load_state()
    seen = list(state.get("seen_ids", []))
    seen.extend(args.ids)
    state["seen_ids"] = seen
    state["last_run_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    save_state(state)
    print(json.dumps({"marked": len(args.ids), "total_seen": len(state["seen_ids"])}, indent=2))
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    state = load_state()
    print(json.dumps({
        "state_path": str(STATE_PATH),
        "seen_count": len(state.get("seen_ids", [])),
        "last_run_at": state.get("last_run_at"),
        "tracked_repos": DEFAULT_REPOS,
    }, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="radar_fetch.py")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sp_f = sub.add_parser("fetch")
    sp_f.add_argument("--days", type=int, default=7)
    sp_f.add_argument("--max-papers", type=int, default=20)

    sp_m = sub.add_parser("mark-seen")
    sp_m.add_argument("ids", nargs="+")

    sub.add_parser("status")

    args = parser.parse_args(argv)
    if args.cmd == "fetch":
        return cmd_fetch(args)
    if args.cmd == "mark-seen":
        return cmd_mark_seen(args)
    return cmd_status(args)


if __name__ == "__main__":
    raise SystemExit(main())
