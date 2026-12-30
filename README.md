# `my-skills` — Personal Antigravity Global Skills Collection

> Personal collection of Antigravity (`~/.gemini/config/skills/`) skills synced across workstations and remote containers.
>
> 个人 Antigravity 全局 Skill 集合，方便在本机与远端容器间一键同步。

## Skills Catalog / Skill 清单

| Skill | Purpose / 用途 |
| --- | --- |
| [`agent-project-bootstrap`](./agent-project-bootstrap/SKILL.md) | Scaffold or upgrade a standardized MSE + Antigravity software engineering harness (`AGENTS.md`, `PROGRESS.md`, `tasks.json`, `docs/adr/`, `docs/dev_logs/`, flat `.agents/rules/` for architecture/readability/comments/design/testing, `.agents/skills/`, `adversarial-reviewer`, `verify_all.sh`, and governance tests). |
| [`arch-diagram`](./arch-diagram/SKILL.md) | Turn repos, technical articles, PDFs, or notes into interactive multi-theme architecture diagrams (HTML + optional PNG/MP4/GIF/Mermaid export). |
| [`code-video-explainer`](./code-video-explainer/SKILL.md) | Audio-First programmatic technical explainer video pipeline (`edge-tts` + clause-timed SRT/`timeline.json`, Blender 5.2+ `bpy` Cycles OptiX 5 style presets `studio`/`clay`/`blueprint`/`drafting_ink`/`exploded_cutaway`, Remotion+Three.js or MuJoCo+Manim 8x speedup, FFmpeg overlay/subtitle mux, and mandatory keyframe contact-sheet self-check). |
| [`daily-secretary`](./daily-secretary/SKILL.md) | Personal AI secretary for daily or on-demand conversation patrol, session hygiene triage, INTP curiosity radar, and strict work/personal sanitization boundaries. |
| [`deep-research`](./deep-research/SKILL.md) | Multi-agent parallel research workflow for broad surveys, multi-angle investigations, and grounded technical reports. |
| [`embodied-radar`](./embodied-radar/SKILL.md) | Low-noise embodied AI frontier radar scanning arXiv `cs.RO` and key open-source repos (`openpi`, `lerobot`, `IsaacLab`), capped at top 2 papers + 1 code evolution with sanitized Obsidian briefings and `taste-visual-studio` visual cards. |
| [`gemini-frontend-design`](./gemini-frontend-design/SKILL.md) | Design and build polished websites and web apps with strong visual direction, typography, color, imagery, and motion. |
| [`grill-me`](./grill-me/SKILL.md) | Relentless decision-tree adversarial design interviewer: stress-tests plans, architectures, and research ideas in dependency-ordered frontier rounds with opinionated defaults before writing any code. |
| [`marimo-interactive-debug`](./marimo-interactive-debug/SKILL.md) | Create, edit, and interactively debug Marimo reactive Python notebooks (`.py`) with `uv` and `--watch` live reload. |
| [`reading-digest`](./reading-digest/SKILL.md) | AI-Native paper and technical article reading workflow into Obsidian `second_brain` with first-principles synthesis and sanitization checks. |
| [`robot-ops-preflight`](./robot-ops-preflight/SKILL.md) | Strictly read-only one-command cluster preflight (Chrony NTP sync/regression, ROS 2 RMW/Domain process drift, GPU VRAM, gateway HTTP health) via machine-local `~/.config/robot-ops-preflight/targets.json`. |
| [`sync-my-skills`](./sync-my-skills/SKILL.md) | Automatically pull cloud skill updates, push local skills after hygiene audits, sync to remote SSH containers, or install unattended periodic cron auto-sync. |
| [`taste-visual-studio`](./taste-visual-studio/SKILL.md) | Personal frontend visual & interactive asset studio combining Taste Craft anti-slop guardrails with 7 orthogonal style triads (Visual × Interaction × Motion Physics: `academic_sage`, `eink_monograph`, `editorial_atelier`, `ink_wash_xuan`, `industrial_hardware`, `bento_precision`, `retro_pixel_os`), reusable zero-dependency Vanilla JS primitives, headless-Chrome dual-scale self-check, and `?export=still` 2× compressed PNG/WebP export. |
| [`ubuntu-app-launcher`](./ubuntu-app-launcher/SKILL.md) | Generate `.desktop` shortcuts and icons on Ubuntu/Linux for portable apps, Electron bundles, AppImages, and standalone binaries. |
| [`uv-python-project`](./uv-python-project/SKILL.md) | Enforce modern Python project management, virtual environments, dependencies, and test/script execution via `uv`. |
| [`weekly-distiller`](./weekly-distiller/SKILL.md) | Weekly dual-track engineering distiller & Skill miner: turns 7-day logs, Git history, and repeated workflows into quantified STAR cards + `bento_precision` scorecards in `work_local`, and sanitized architecture patterns + Skill proposals in `second_brain`. |

## Quick Sync / 快速同步

### Install on a New Machine or Container / 新环境一键安装
```bash
git clone git@github.com:xzx97/my-skills.git ~/.gemini/config/skills
```

### Pull Latest Updates / 拉取最新更新
```bash
python3 ~/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py pull
```

### Push Local Changes / 推送本地新增或升级的 Skill
```bash
python3 ~/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py push
```

### Enable Unattended Auto-Sync (Cron) / 开启无人值守定时自动拉取
```bash
python3 ~/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py install-cron --schedule "*/30 * * * *"
```

## Verification / 自测验证

Run all skill self-test suites:
```bash
python3 -m unittest discover -s ~/.gemini/config/skills/agent-project-bootstrap/tests -v
python3 -m unittest discover -s ~/.gemini/config/skills/sync-my-skills/tests -v
python3 -m unittest discover -s ~/.gemini/config/skills/taste-visual-studio/tests -v
```
