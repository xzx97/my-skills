---
name: weekly-distiller
description: >-
  Weekly dual-track engineering distiller and Skill miner: collects past 7 days
  of local daily logs, Git commit history, and repeated conversation workflows
  to produce (1) a quantified STAR weekly report + bento_precision visual card
  in work_local, and (2) 1-2 strictly sanitized architectural patterns + 1
  concrete next-week Skill proposal in second_brain/00_Inbox/sanitized_staging.md
  with optional editorial_atelier/ink_wash_xuan visual card. Use whenever the
  user says 周五蒸馏 / 周度复盘 / 本周成果 / Skill 挖掘 / weekly distiller /
  weekly review.
---

# Weekly Dual-Track Distiller（周五双轨成果蒸馏器 & Skill 挖掘）

Use this skill every Friday (or on demand) to convert scattered daily firefighting logs and commits into **two strictly isolated compounding assets**:
1. **Work Track (`work_local/weekly/`)**: Quantified STAR engineering impact cards + interactive `bento_precision` scorecard for weekly reviews / promotion defense.
2. **Personal Generic Track (`second_brain/00_Inbox/sanitized_staging.md`)**: Generalized, 100%-sanitized architectural patterns + 1 high-leverage Skill proposal mined from workflows repeated `>= 3` times this week.

All data collection is handled read-only by [scripts/weekly_collect.py](./scripts/weekly_collect.py) (Python 3.10+ stdlib only).

## Machine-Local Configuration

- Reads `~/.config/daily-secretary/config.json` (`mode`, `second_brain_dir`, `work_local_dir`, `brain_dir`).
- Reads optional `~/.config/weekly-distiller/config.json` (`repos`: list of local Git repo paths to summarize read-only; kept strictly outside Git).

## Workflow

### Step 1 — Collect 7-Day Signals (Read-Only)
```bash
python3 "$HOME/.gemini/config/skills/weekly-distiller/scripts/weekly_collect.py" collect --days 7
```

### Step 2 — Work Local Track (`<work_local_dir>/weekly/YYYY-Www.md`)
- Synthesize **2–4 Quantified STAR Cards** (Situation/Bottleneck → Trade-off/Architecture → Quantified Outcome) directly from verified commits and daily logs (never invent metrics).
- Optionally invoke `taste-visual-studio` (`bento_precision` theme, `--scope work`) to save an offline interactive HTML + 2× WebP weekly dashboard into `<work_local_dir>/visuals/YYYY-Www_summary.{html,webp}` and embed it at the top of the weekly report.

### Step 3 — Personal Generic Track (`<second_brain_dir>/00_Inbox/sanitized_staging.md`)
- Extract **1–2 generalizable architectural/debugging patterns** (completely stripped of company names, internal project codenames, private IPs, SSH ports, and local paths).
- Inspect `repeated_workflows` from Step 1 and propose **at most 1 high-ROI Skill to create or upgrade next week** (trigger, problem saved, minimal script boundary).
- Append the staged draft to `<second_brain_dir>/00_Inbox/sanitized_staging.md`.
- Optionally invoke `taste-visual-studio` (`editorial_atelier` or `ink_wash_xuan`, `--scope personal`) for the single highest-value generalized insight.

### Step 4 — Mandatory Zero-Leak Gate
- Run `check-sanitize` on every file created or edited inside `<second_brain_dir>`:
```bash
python3 "$HOME/.gemini/config/skills/daily-secretary/scripts/patrol_collect.py" check-sanitize "<path>"
```
- Fix any flagged string before finishing. Never write unsanitized work details directly into `second_brain/02_Topics/`.

## Safety Invariants
- Strictly read-only on workspace Git repos (`git log` only — never commits, pushes, or mutates code).
- Pure notification stream: remind the user at the end to review and approve staged drafts via cross-window approval (`执行秘书审批：...`).
