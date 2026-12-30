#!/usr/bin/env python3
"""Read-only 7-day collector for weekly-distiller: daily logs, repo commits, and repeated workflow signals."""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import re
import subprocess
from pathlib import Path
from typing import Any

SECRETARY_CFG = Path.home() / ".config" / "daily-secretary" / "config.json"
DISTILLER_CFG = Path.home() / ".config" / "weekly-distiller" / "config.json"


def load_json(path: Path) -> dict[str, Any]:
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {}


def collect_daily_notes(work_local_dir: Path, days: int) -> list[dict[str, Any]]:
    daily_dir = work_local_dir / "daily"
    if not daily_dir.is_dir():
        return []
    cutoff = dt.date.today() - dt.timedelta(days=days)
    items: list[dict[str, Any]] = []
    for p in sorted(daily_dir.glob("*.md"), reverse=True):
        m = re.match(r"(\d{4}-\d{2}-\d{2})", p.stem)
        if m:
            try:
                d = dt.date.fromisoformat(m.group(1))
                if d < cutoff:
                    continue
            except ValueError:
                pass
        text = p.read_text(encoding="utf-8", errors="replace")
        items.append({
            "file": p.name,
            "chars": len(text),
            "preview": text[:1600] + ("..." if len(text) > 1600 else ""),
        })
    return items[:10]


def collect_git_commits(repo_paths: list[str], days: int) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    since_arg = f"--since={days} days ago"
    for raw in repo_paths:
        rp = Path(raw).expanduser()
        if not (rp / ".git").exists():
            results.append({"repo": rp.name, "error": "not a git repository"})
            continue
        proc = subprocess.run(
            ["git", "-C", str(rp), "log", since_arg, "--pretty=format:%h|%ad|%s", "--date=short", "-n", "30"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        commits = []
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                parts = line.split("|", 2)
                if len(parts) == 3:
                    commits.append({"hash": parts[0], "date": parts[1], "subject": parts[2]})
        results.append({
            "repo": rp.name,
            "commit_count": len(commits),
            "commits": commits,
        })
    return results


def collect_repeated_patterns(brain_dir: Path, days: int) -> dict[str, Any]:
    """Scan recent compact transcripts for recurring command/tool prefixes (>=3 times) as Skill candidates."""
    if not brain_dir.is_dir():
        return {"scanned_conversations": 0, "top_command_prefixes": []}
    cutoff_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).timestamp()
    cmd_counter: collections.Counter[str] = collections.Counter()
    scanned = 0

    for conv_dir in brain_dir.iterdir():
        if not conv_dir.is_dir():
            continue
        tr = conv_dir / ".system_generated" / "logs" / "transcript.jsonl"
        if not tr.is_file() or tr.stat().st_mtime < cutoff_ts:
            continue
        scanned += 1
        try:
            with tr.open("r", encoding="utf-8", errors="replace") as fh:
                for line in fh:
                    if '"run_command"' not in line:
                        continue
                    try:
                        obj = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    for tc in obj.get("tool_calls", []) or []:
                        if tc.get("name") != "run_command":
                            continue
                        raw_cmd = (tc.get("args") or {}).get("CommandLine", "")
                        if isinstance(raw_cmd, str) and raw_cmd.startswith('"') and raw_cmd.endswith('"'):
                            try:
                                raw_cmd = json.loads(raw_cmd)
                            except json.JSONDecodeError:
                                raw_cmd = raw_cmd.strip('"')
                        raw_cmd = str(raw_cmd).strip()
                        # Strip leading shell assignments / comments
                        first_line = next(
                            (ln.strip() for ln in raw_cmd.splitlines() if ln.strip() and not ln.strip().startswith("#")),
                            "",
                        )
                        tokens = re.split(r"\s+", first_line)
                        if not tokens:
                            continue
                        head = tokens[0]
                        if head in ("python3", "uv", "git", "docker", "ssh", "cargo", "ffmpeg") and len(tokens) > 1:
                            arg1 = Path(tokens[1].strip("\"'")).name if "/" in tokens[1] else tokens[1][:24]
                            key = f"{head} {arg1}"
                        else:
                            key = head[:28]
                        cmd_counter[key] += 1
        except OSError:
            continue

    top = [{"pattern": k, "count": v} for k, v in cmd_counter.most_common(12) if v >= 3]
    return {"scanned_conversations": scanned, "top_command_prefixes": top}


def cmd_collect(args: argparse.Namespace) -> int:
    sec = load_json(SECRETARY_CFG)
    dist = load_json(DISTILLER_CFG)
    work_local = Path(sec.get("work_local_dir", "~/Documents/Obsidian/work_local")).expanduser()
    second_brain = Path(sec.get("second_brain_dir", "~/Documents/Obsidian/second_brain")).expanduser()
    brain_dir = Path(sec.get("brain_dir", "~/.gemini/antigravity/brain")).expanduser()
    repos = dist.get("repos", [])
    iso_year, iso_week, _ = dt.date.today().isocalendar()

    payload = {
        "collected_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "iso_week": f"{iso_year}-W{iso_week:02d}",
        "machine_mode": sec.get("mode", "personal"),
        "targets": {
            "work_weekly_md": str(work_local / "weekly" / f"{iso_year}-W{iso_week:02d}.md"),
            "work_visuals_dir": str(work_local / "visuals"),
            "personal_staging_md": str(second_brain / "00_Inbox" / "sanitized_staging.md"),
        },
        "daily_notes": collect_daily_notes(work_local, args.days),
        "git_activity": collect_git_commits(repos, args.days),
        "repeated_workflows": collect_repeated_patterns(brain_dir, args.days),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    dist = load_json(DISTILLER_CFG)
    print(json.dumps({
        "config_path": str(DISTILLER_CFG),
        "configured_repos": dist.get("repos", []),
    }, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="weekly_collect.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sp_c = sub.add_parser("collect")
    sp_c.add_argument("--days", type=int, default=7)
    sub.add_parser("status")
    args = parser.parse_args(argv)
    return cmd_collect(args) if args.cmd == "collect" else cmd_status(args)


if __name__ == "__main__":
    raise SystemExit(main())
