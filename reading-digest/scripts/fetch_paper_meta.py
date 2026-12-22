#!/usr/bin/env python3
"""Cross-platform arXiv/alphaXiv metadata fetcher & second_brain reading-inbox scanner.

Pure Python 3.10+ stdlib (works on Linux, macOS, and Windows).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ARXIV_ID_RE = re.compile(r"(\d{4}\.\d{4,5}(?:v\d+)?|[a-z\-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)")
ATOM_NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def load_second_brain_dir() -> Path:
    default_dir = "~/Documents/Obsidian/second_brain"
    cfg_path = Path.home() / ".config" / "daily-secretary" / "config.json"
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if isinstance(cfg, dict) and cfg.get("second_brain_dir"):
                default_dir = cfg["second_brain_dir"]
        except Exception:
            pass
    return Path(os.path.expanduser(default_dir)).resolve()


def slugify(text: str, max_len: int = 56) -> str:
    clean = re.sub(r"[^A-Za-z0-9\u4e00-\u9fff]+", "_", text).strip("_")
    return clean[:max_len].strip("_") or "paper"


def extract_arxiv_id(raw: str) -> str:
    m = ARXIV_ID_RE.search(raw.strip())
    if not m:
        raise ValueError(f"Could not extract arXiv ID from: {raw}")
    return m.group(1)


def cmd_arxiv(raw: str) -> int:
    arxiv_id = extract_arxiv_id(raw)
    base_id = re.sub(r"v\d+$", "", arxiv_id)
    api_url = f"https://export.arxiv.org/api/query?id_list={urllib.parse.quote(arxiv_id)}"
    req = urllib.request.Request(api_url, headers={"User-Agent": "antigravity-reading-digest/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    entry = root.find("atom:entry", ATOM_NS)
    if entry is None:
        raise RuntimeError(f"No arXiv entry found for {arxiv_id}")

    title = " ".join((entry.findtext("atom:title", "", ATOM_NS) or "").split())
    abstract = " ".join((entry.findtext("atom:summary", "", ATOM_NS) or "").split())
    published = (entry.findtext("atom:published", "", ATOM_NS) or "")[:10]
    authors = [
        " ".join((a.findtext("atom:name", "", ATOM_NS) or "").split())
        for a in entry.findall("atom:author", ATOM_NS)
    ]
    categories = [c.attrib.get("term", "") for c in entry.findall("atom:category", ATOM_NS) if c.attrib.get("term")]

    today = dt.datetime.now().strftime("%Y-%m-%d")
    slug = slugify(title)
    sb_dir = load_second_brain_dir()
    suggested_path = sb_dir / "02_Topics" / "Papers" / f"{today}_{slug}.md"

    payload = {
        "arxiv_id": arxiv_id,
        "base_id": base_id,
        "title": title,
        "authors": authors[:10],
        "authors_total": len(authors),
        "published": published,
        "year": published[:4] if published else today[:4],
        "categories": categories,
        "abs_url": f"https://arxiv.org/abs/{base_id}",
        "alphaxiv_url": f"https://www.alphaxiv.org/abs/{base_id}",
        "pdf_url": f"https://arxiv.org/pdf/{base_id}.pdf",
        "abstract": abstract,
        "suggested_note_path": str(suggested_path),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def parse_frontmatter(path: Path) -> dict[str, str]:
    meta: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return meta
    if not text.startswith("---"):
        return meta
    parts = text.split("---", 2)
    if len(parts) < 3:
        return meta
    for line in parts[1].splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta


def cmd_list_inbox() -> int:
    sb_dir = load_second_brain_dir()
    inbox_clippings: list[dict[str, Any]] = []
    inbox_papers: list[dict[str, Any]] = []

    clip_dir = sb_dir / "00_Inbox" / "Clippings"
    if clip_dir.is_dir():
        for p in sorted(clip_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
            fm = parse_frontmatter(p)
            status = fm.get("status", "inbox")
            if status != "done":
                inbox_clippings.append({
                    "file": p.name,
                    "path": str(p),
                    "title": fm.get("title") or p.stem,
                    "status": status,
                    "date": fm.get("date", ""),
                    "source": fm.get("source", ""),
                })

    paper_dir = sb_dir / "02_Topics" / "Papers"
    if paper_dir.is_dir():
        for p in sorted(paper_dir.glob("*.md"), key=lambda x: x.stat().st_mtime, reverse=True):
            fm = parse_frontmatter(p)
            status = fm.get("status", "inbox")
            if status in ("inbox", "reading"):
                inbox_papers.append({
                    "file": p.name,
                    "path": str(p),
                    "title": fm.get("title") or p.stem,
                    "status": status,
                    "date": fm.get("date", ""),
                    "source": fm.get("source", ""),
                })

    print(json.dumps({
        "second_brain_dir": str(sb_dir),
        "unread_clippings_count": len(inbox_clippings),
        "unread_papers_count": len(inbox_papers),
        "unread_clippings": inbox_clippings,
        "unread_papers": inbox_papers,
    }, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Reading Digest helper for Obsidian second_brain")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_arxiv = sub.add_parser("arxiv", help="Fetch arXiv/alphaXiv paper metadata")
    p_arxiv.add_argument("target", help="arXiv URL, alphaXiv URL, or arXiv ID")
    sub.add_parser("list-inbox", help="List unread clippings and papers in second_brain")

    args = parser.parse_args()
    if args.cmd == "arxiv":
        return cmd_arxiv(args.target)
    if args.cmd == "list-inbox":
        return cmd_list_inbox()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
