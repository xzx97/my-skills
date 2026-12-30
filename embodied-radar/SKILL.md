---
name: embodied-radar
description: >-
  Low-noise embodied AI frontier radar for R&D engineers: scans recent arXiv
  cs.RO papers and key open-source repositories (openpi, lerobot, IsaacLab)
  across 4 core tracks (VLA real-time inference/RTC, Robot-Use Agent/System
  0-2, dexterous contact & Recovery DAgger, Rust robotics middleware), caps
  output strictly to top 2 papers + 1 repo evolution, generates a sanitized
  Obsidian inbox digest plus an optional taste-visual-studio visual card. Use
  whenever the user says 具身前沿雷达 / 论文雷达 / 扫描前沿 / embodied radar /
  frontier radar.
---

# Embodied Frontier Radar（具身前沿低噪雷达）

Use this skill (manually or via scheduled automation every Monday & Thursday at 08:30) to continuously build an R&D-grade embodied AI knowledge graph without drowning in noisy paper feeds.

All network scanning, keyword relevance ranking, and deduplication are performed by [scripts/radar_fetch.py](./scripts/radar_fetch.py) (Python 3.10+ stdlib only).

## Configuration & State

- Reads `~/.config/daily-secretary/config.json` for `second_brain_dir` and `mode` (`work` vs `personal`).
- Stores seen paper/repo cursor IDs in machine-local `~/.config/embodied-radar/state.json` (kept outside Git).

## 4 Core Focus Tracks

1. **VLA Real-Time Inference**: Flow Matching / Diffusion step reduction, Real-Time Chunking (RTC), CUDA Graph / `torch.compile`, KV cache reuse.
2. **Robot-Use Agent (RUA) & System 0–2**: Hierarchical orchestration, Spotter exception interrupts, Slot-Skill decoupling, safety envelopes.
3. **Dexterous Contact & Data Flywheels**: Tactile/force-aware grasping, visual servoing, Recovery DAgger, OOD closed-loop evaluation.
4. **Systems & Middleware**: Rust robotics runtimes, zero-copy cross-language data planes (PyO3 / DLPack / Iceoryx), deterministic sensor synchronization.

## Workflow

### Step 1 — Fetch & Rank Recent Frontier Signals
```bash
python3 "$HOME/.gemini/config/skills/embodied-radar/scripts/radar_fetch.py" fetch --days 7
```

### Step 2 — Enforce Strict Anti-Noise Cap (Top 2 Papers + 1 Code Evolution)
- Filter the fetched JSON to at most **2 highest-leverage papers** and **1 meaningful open-source repo evolution** (`openpi` / `lerobot` / `IsaacLab`). Never emit a bloated laundry list.
- Synthesize through an R&D engineer's lens:
  - One-line core mechanism (TL;DR)
  - Control frequency / representation / training data assumptions
  - Real-robot deployment caveats & hidden costs
  - Cross-links to existing notes in `<second_brain_dir>/02_Topics/`

### Step 3 — Write Inbox Briefing + Optional `taste-visual-studio` Card
- Write the concise briefing to `<second_brain_dir>/00_Inbox/radar_YYYY-MM-DD.md`.
- For the **#1 top pick** (when genuinely high-signal), invoke `taste-visual-studio` (`academic_sage` or `eink_monograph` theme, `--scope personal`) to generate:
  - Offline interactive HTML → `<second_brain_dir>/03_Visuals/interactive/YYYY-MM-DD_<slug>.html`
  - 2× compressed summary WebP (`<300 KB`) → `<second_brain_dir>/03_Visuals/assets/YYYY-MM-DD_<slug>.webp`
  - Run `visual_studio.py lint` + `check` + `export` and embed `![[YYYY-MM-DD_<slug>.webp]]` in the briefing.

### Step 4 — Mandatory Zero-Leak Check & Cursor Advance
- In `work` mode, run `check-sanitize` on EVERY created/modified file inside `<second_brain_dir>`:
```bash
python3 "$HOME/.gemini/config/skills/daily-secretary/scripts/patrol_collect.py" check-sanitize "<path>"
```
- Record processed IDs so subsequent runs never repeat the same items:
```bash
python3 "$HOME/.gemini/config/skills/embodied-radar/scripts/radar_fetch.py" mark-seen <id1> <id2> ...
```

## Safety Invariants
- Pure notification stream: never delete or overwrite existing notes in `02_Topics/`.
- Zero-leak into `second_brain`: never mention internal company names, private IPs, or local machine home paths.
- Never fabricate paper metrics, release numbers, or commit hashes not present in the fetched data.
