#!/usr/bin/env python3
"""Cross-platform collector & sanitizer for the daily-secretary Antigravity skill.

Pure Python 3.10+ stdlib (works on Linux, macOS, and Windows).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "machine_name": os.uname().nodename if hasattr(os, "uname") else os.environ.get("COMPUTERNAME", "unknown"),
    "mode": "personal",
    "second_brain_dir": "~/Documents/Obsidian/second_brain",
    "work_local_dir": "~/Documents/Obsidian/work_local",
    "brain_dir": "~/.gemini/antigravity/brain",
    "idle_archive_days": 5,
    "trivial_max_turns": 2,
    "naming_prefixes": ["[主线]", "[设计]", "[手册]", "[复盘]", "[探索]", "[草稿]"],
    "sanitize_patterns": [],
}

PRIVATE_IP_RE = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
    r"172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}|"
    r"192\.168\.\d{1,3}\.\d{1,3})\b"
)
USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)


def expand(path_str: str) -> Path:
    return Path(os.path.expanduser(path_str)).resolve()


def load_config() -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    cfg_path = Path.home() / ".config" / "daily-secretary" / "config.json"
    if cfg_path.is_file():
        try:
            loaded = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception as exc:
            print(f"[warn] failed to parse {cfg_path}: {exc}", file=sys.stderr)
    cfg["second_brain_path"] = str(expand(cfg["second_brain_dir"]))
    cfg["work_local_path"] = str(expand(cfg["work_local_dir"]))
    cfg["brain_path"] = str(expand(cfg["brain_dir"]))
    return cfg


def state_file_path(cfg: dict[str, Any]) -> Path:
    if cfg.get("mode") == "work":
        base = Path(cfg["work_local_path"])
        base.mkdir(parents=True, exist_ok=True)
        return base / "state.json"
    base = Path(cfg["second_brain_path"])
    base.mkdir(parents=True, exist_ok=True)
    return base / ".secretary_state.json"


def load_state(cfg: dict[str, Any]) -> dict[str, Any]:
    p = state_file_path(cfg)
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"last_patrol_at": None, "patrol_count": 0}


def parse_iso(ts: str | None) -> dt.datetime | None:
    if not ts:
        return None
    try:
        # Handle RFC3339 with nanoseconds and trailing Z
        cleaned = ts.rstrip("Z")
        if "." in cleaned:
            head, frac = cleaned.split(".", 1)
            frac = re.sub(r"[^0-9].*", "", frac)[:6]
            cleaned = f"{head}.{frac}"
        return dt.datetime.fromisoformat(cleaned).replace(tzinfo=dt.timezone.utc)
    except Exception:
        return None


def call_conversation_api(method: str, body: dict[str, Any]) -> dict[str, Any]:
    addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS")
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "")
    if not addr:
        raise RuntimeError("ANTIGRAVITY_LS_ADDRESS is not set in environment")
    url = f"http://{addr}/product.v1.ConversationService/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def list_active_conversations() -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    page_token: str | None = None
    while True:
        body: dict[str, Any] = {"pageSize": 100, "includeArchived": False}
        if page_token:
            body["pageToken"] = page_token
        res = call_conversation_api("ListConversations", body)
        results.extend(res.get("conversations", []))
        page_token = res.get("nextPageToken")
        if not page_token:
            break
    return results


def inspect_brain(brain_root: Path, cid: str, since_dt: dt.datetime | None) -> dict[str, Any]:
    bdir = brain_root / cid
    artifacts: list[str] = []
    all_msgs: list[tuple[str, str]] = []
    new_msgs: list[tuple[str, str]] = []

    if bdir.is_dir():
        for entry in sorted(bdir.iterdir()):
            if entry.is_file() and entry.suffix == ".md" and ".resolved" not in entry.name:
                artifacts.append(entry.name)

        tpath = bdir / ".system_generated" / "logs" / "transcript.jsonl"
        if tpath.is_file():
            try:
                with tpath.open("r", encoding="utf-8", errors="replace") as tf:
                    for line in tf:
                        if '"USER_INPUT"' not in line:
                            continue
                        try:
                            obj = json.loads(line)
                        except Exception:
                            continue
                        if obj.get("type") != "USER_INPUT":
                            continue
                        raw_content = obj.get("content", "")
                        if not isinstance(raw_content, str):
                            continue
                        m = USER_REQ_RE.search(raw_content)
                        clean = " ".join((m.group(1) if m else raw_content).split())
                        if not clean:
                            continue
                        ts = obj.get("created_at") or ""
                        all_msgs.append((ts, clean[:200]))
                        msg_dt = parse_iso(ts)
                        if since_dt is None or (msg_dt is not None and msg_dt > since_dt):
                            new_msgs.append((ts, clean[:220]))
            except Exception:
                pass

    return {
        "artifacts": artifacts,
        "user_turns": len(all_msgs),
        "first_msg": all_msgs[0][1] if all_msgs else None,
        "recent_new_msgs": [f"[{ts[:16]}] {txt}" for ts, txt in new_msgs[-6:]],
        "new_turns_since_last_patrol": len(new_msgs),
    }


def cmd_collect() -> int:
    cfg = load_config()
    state = load_state(cfg)
    cur_id = os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "")
    now_utc = dt.datetime.now(dt.timezone.utc)
    now_local = dt.datetime.now().astimezone()

    last_patrol_str = state.get("last_patrol_at")
    since_dt = parse_iso(last_patrol_str) if last_patrol_str else (now_utc - dt.timedelta(hours=24))

    convs = list_active_conversations()
    brain_root = Path(cfg["brain_path"])
    prefixes = tuple(cfg.get("naming_prefixes", []))
    idle_days_thresh = int(cfg.get("idle_archive_days", 5))
    trivial_max = int(cfg.get("trivial_max_turns", 2))

    all_items: list[dict[str, Any]] = []
    updated_items: list[dict[str, Any]] = []

    for c in convs:
        cid = c.get("id", "")
        if cid == cur_id:
            continue
        meta = c.get("metadata", {})
        ann = c.get("annotations", {})
        st = c.get("state", {})
        title = ann.get("title") or st.get("summary") or "(无标题)"
        pinned = bool(ann.get("pinned", False))
        update_time = st.get("updateTime") or meta.get("createTime") or ""
        upd_dt = parse_iso(update_time)
        days_idle = (now_utc - upd_dt).days if upd_dt else 0
        updated_since = bool(upd_dt and since_dt and upd_dt > since_dt)

        info = inspect_brain(brain_root, cid, since_dt if updated_since else None)
        has_prefix = any(title.startswith(p) for p in prefixes) if prefixes else True

        item = {
            "id": cid,
            "title": title,
            "pinned": pinned,
            "projectId": meta.get("projectId"),
            "updateTime": update_time[:19],
            "days_idle": days_idle,
            "updated_since_last_patrol": updated_since,
            "user_turns": info["user_turns"],
            "new_turns_since_last_patrol": info["new_turns_since_last_patrol"] if updated_since else 0,
            "artifacts": info["artifacts"],
            "first_msg": info["first_msg"],
            "recent_new_msgs": info["recent_new_msgs"] if updated_since else [],
            "flags": {
                "is_trivial_candidate": (not pinned) and (not info["artifacts"]) and (info["user_turns"] <= trivial_max),
                "is_idle_archive_candidate": (not pinned) and (days_idle >= idle_days_thresh),
                "needs_naming_prefix": not has_prefix,
            },
        }
        all_items.append(item)
        if updated_since:
            updated_items.append(item)

    payload = {
        "generated_at_local": now_local.isoformat(timespec="seconds"),
        "today_local": now_local.strftime("%Y-%m-%d"),
        "config": {
            "machine_name": cfg["machine_name"],
            "mode": cfg["mode"],
            "second_brain_path": cfg["second_brain_path"],
            "work_local_path": cfg["work_local_path"],
            "idle_archive_days": idle_days_thresh,
            "trivial_max_turns": trivial_max,
        },
        "window": {
            "last_patrol_at": last_patrol_str or "(first run — default last 24h)",
            "since_utc": since_dt.isoformat(timespec="seconds"),
            "now_utc": now_utc.isoformat(timespec="seconds"),
        },
        "summary_counts": {
            "total_active_excluding_self": len(all_items),
            "updated_since_last_patrol": len(updated_items),
            "pinned": sum(1 for x in all_items if x["pinned"]),
            "trivial_candidates": sum(1 for x in all_items if x["flags"]["is_trivial_candidate"]),
            "idle_archive_candidates": sum(1 for x in all_items if x["flags"]["is_idle_archive_candidate"]),
            "needs_naming_prefix": sum(1 for x in all_items if x["flags"]["needs_naming_prefix"]),
        },
        "updated_conversations": updated_items,
        "all_active_conversations": all_items,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_mark_patrolled() -> int:
    cfg = load_config()
    state = load_state(cfg)
    now_utc = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    state["last_patrol_at"] = now_utc
    state["patrol_count"] = int(state.get("patrol_count", 0)) + 1
    state["machine_name"] = cfg["machine_name"]
    sf = state_file_path(cfg)
    sf.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "state_file": str(sf), "last_patrol_at": now_utc}, ensure_ascii=False))
    return 0


def cmd_check_sanitize(paths: list[str]) -> int:
    cfg = load_config()
    patterns = [p for p in cfg.get("sanitize_patterns", []) if p]
    findings: list[dict[str, Any]] = []

    for raw_p in paths:
        p = Path(raw_p)
        if not p.is_file():
            findings.append({"file": raw_p, "error": "file not found"})
            continue
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        for lineno, line in enumerate(lines, 1):
            for ip in PRIVATE_IP_RE.findall(line):
                findings.append({"file": str(p), "line": lineno, "rule": "private_ip", "match": ip})
            low = line.lower()
            for pat in patterns:
                if pat.lower() in low:
                    findings.append({"file": str(p), "line": lineno, "rule": "custom_pattern", "match": pat})
            if "/home/" in line or "/Users/" in line or "C:\\Users\\" in line:
                findings.append({"file": str(p), "line": lineno, "rule": "local_home_path", "match": line.strip()[:80]})

    result = {"passed": len(findings) == 0, "findings_count": len(findings), "findings": findings}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["passed"] else 2


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily Secretary conversation patrol helper")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("collect", help="Collect incremental active conversation snapshot")
    sub.add_parser("mark-patrolled", help="Advance last_patrol_at cursor")
    chk = sub.add_parser("check-sanitize", help="Check files for private IPs, home paths, or work keywords")
    chk.add_argument("files", nargs="+", help="Files to audit")

    args = parser.parse_args()
    if args.cmd == "collect":
        return cmd_collect()
    if args.cmd == "mark-patrolled":
        return cmd_mark_patrolled()
    if args.cmd == "check-sanitize":
        return cmd_check_sanitize(args.files)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
