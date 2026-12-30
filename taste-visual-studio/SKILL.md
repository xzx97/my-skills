---
name: taste-visual-studio
description: >-
  Personal frontend visual & interactive asset studio combining Taste Craft
  anti-slop guardrails with 7 orthogonal style triads (Visual × Interaction ×
  Motion Physics): academic_sage (A1/A6 day-night), eink_monograph (A3),
  editorial_atelier (13 pen-and-watercolor), ink_wash_xuan (11 ink mountain),
  industrial_hardware (04 tactile panel), bento_precision (03 Light / 06 Dark),
  and retro_pixel_os (12 Classic OS / GameBoy). Outputs offline single-file
  interactive HTML plus headless-Chrome 2x compressed summary PNG/WebP for
  Obsidian second_brain or work_local. Use whenever the user says 视觉总结 /
  总结图 / 交互HTML / 交互式解读 / 风格化卡片 / 钢笔淡彩 / 水墨宣纸 / 复古像素 /
  低对比学术页 / 工业面板 / 便当总结 / visual summary / interactive explainer /
  taste visual.
---

# Taste Visual Studio（个人前端视觉与交互资产工坊）

Use this skill to transform dense papers, engineering deep-dives, weekly reviews, or benchmark results into **bespoke, offline single-file interactive HTML pages** paired with **2× compressed summary images** — without falling into generic "AI-slop" templates or shallow CSS re-skinning.

> **First Principle**: A style is NEVER just a color palette. Every theme in this studio enforces a strict **Triad Contract**: **Visual Material × Interaction Grammar × Motion Physics**. The exact same content must *behave* and *move* differently in Ink-Wash vs. Retro Pixel vs. Academic Sage.

All linting, scaffolding, headless-Chrome dual-scale visual checks, and `?export=still` 2× exports are driven by [scripts/visual_studio.py](./scripts/visual_studio.py) (Python 3.10+ + Pillow + local Chrome/Chromium; zero Node.js dependency).

---

## 1. Progressive Topic → Style Router (7 Orthogonal Families)

Read ONLY the selected theme's `themes/<id>/contract.md` (plus `tokens.css` and `motion.css`) to keep context lean.

| Theme ID | Name & Modes | Best-Fit Topics | Signature Interaction Grammar | Motion Physics (Enforced by Lint) |
| :--- | :--- | :--- | :--- | :--- |
| `academic_sage` | 低对比学术主力 (`light` 暖宣纸鼠尾草 ↔ `dark` 暖炭夜读) | 论文精读、算法原理推导、概率/控制机制 | 文内参数拖拽（Inline Scrubber）、右侧眉批淡入、直觉/推导/实践三态切换 | 极克制微过渡（`160–220ms ease-out`），禁纯黑 `#000` 与高饱和红蓝 |
| `eink_monograph` | 电子墨水屏专著 (`mono` 纯粹灰墨) | 数学证明、消融实验表、LaTeX 归档 | 交互式 Booktabs 三线表（点行切换基准）、Proof Sketch 折叠推演 | 墨水屏瞬态极简过渡（`<=140ms`），近乎无色零装饰 |
| `editorial_atelier` | 钢笔淡彩 · 杂志知识分子风 (`cream`) | 重磅专题封面、长文方法论总结、对外高质感卡片 | 水彩试色卡联动状态、文内下划线切换、可选 Nano Banana 同纸色局部插画 | SVG `stroke-dashoffset` 描线 + 水彩柔晕渐显，零卡片边框 |
| `ink_wash_xuan` | 水墨宣纸 · 淡墨山水 (`xuan`) | 第一性原理随笔、系统范式沉淀、哲学意境卡 | 拨墨观势滑条、朱砂印章切换意境、水墨远山 SVG 实时形变隐喻曲线 | 舒缓墨晕曲线 `cubic-bezier(0.16, 1, 0.3, 1)`（`420–680ms`） |
| `industrial_hardware` | 博朗 / TE 工业硬件面板 (`panel`) | 机器人控制链路、传感器/延迟调优物理沙盒 | 实体拨片 Toggle、步进按键、LED 状态指示灯、内凹 LCD 仪表读数 | 物理阻尼回弹 `cubic-bezier(0.34, 1.45, 0.64, 1)` + 按压凹陷 |
| `bento_precision` | 现代高密度仪表 (`light` 便当盒 ↔ `dark` Linear 暗黑) | 周五 STAR 成果卡、Profiling 火焰条、实验归因总览 | Light/Dark 双态直切、瀑布流耗时探针、快捷键风格预设切换 | 利落微弹 `cubic-bezier(0.22, 1, 0.36, 1)`（`180–220ms`） |
| `retro_pixel_os` | 复古像素 (`mac` Classic OS ↔ `gb` GameBoy 双皮肤) | 周报、高频踩坑图鉴、极客趣味交互小工具 | 20 格 8-bit 血条/能耗条、阶梯 `K-`/`K+` 按键、带色块预览的双皮肤直切 | **严格 `steps(2)` / `steps(4)` 离散像素步进**（严禁平滑缓动！） |

> **Separation of Concerns**: For pure multi-node architecture/pipeline wiring diagrams, use `arch-diagram`. For full multi-section marketing websites, use `gemini-frontend-design`.

---

## 1.5 Two-Tier Depth Standard (Summary Card vs. Distill Explorable Essay)

**NEVER ship a thin 1-screen conclusion card for a paper deep-dive or complex mechanism!** Choose the depth tier explicitly based on task scope:

| Output Tier | When to Use | Required Structure & Depth | `?export=still` Strategy |
| :--- | :--- | :--- | :--- |
| **Mode 1 · 1-Screen Summary Card** | Weekly STAR reviews, ops/incident runbook cards, radar inbox previews, quick concept snapshots | 1–2 viewports; 1 dominant interactive widget + crisp key evidence table; zero filler | Exports the entire card at 2× (`<300 KB`) |
| **Mode 2 · Multi-Chapter Distill Explorable Essay** (**Default for Paper Deep-Dives & Complex Algorithms**) | `reading-digest` paper deep reads, control/physics mechanisms, multi-table benchmark dissections, deep architectural essays | **4–6 narrative chapters** with sticky left TOC + reading progress; **≥2 genuine playable labs/simulators** (real physics ODE/step loop, live-highlighted pseudocode, draggable alignment microscope, step-by-step playback); **collapsible mathematical proofs**; **multi-tab full experimental explorer** (never cherry-picked 3 numbers); **critical engineering audit** (failure modes & deployment pitfalls) | Mark secondary chapters with `.tvs-still-hide-chapter` and compact `html.tvs-still` spacing so the exported 2× `.webp` card captures the sharpest 2–3 core sections cleanly under `<300 KB`, while the HTML itself stays a full interactive monograph |

> **Anti-Shallow Rule (Mode 2)**: Read the actual paper methodology, appendices, ablations, negative results, and failure boundaries BEFORE designing the HTML. Every interactive control must reveal a *causal mechanism* from the source (e.g., changing PD gains `kp`/`kv`, injecting disturbances, scrubbing alignment shifts, inspecting real ablations) — never decorate static bullet summaries with dummy sliders.

---

## 2. Taste Craft Laws (Absorbed from Taste Skill v2.6)

Always read [references/taste_craft.md](./references/taste_craft.md) before authoring complex pages. Non-negotiable gates:
1. **3-Second Focal Opening**: Open directly with the primary subject, headline, and working live example — never waste the first viewport on marketing filler or decorative hero banners.
2. **Zero AI-Slop Clutter**: Ban decorative `01 / 02` section prefixes, `ALL CAPS` monospace eyebrow kickers, non-interactive capsule badge walls, card-inside-card cages, generic 3-equal-column feature cards, fake `"LIVE"` pulsing dots, neon purple glows, and `transition: all`.
3. **Color From Real Materials**: Every hue traces to paper, ink, cinnabar, anodized aluminum, or e-ink — never arbitrary neon gradients.
4. **Controls Beside Results**: Place sliders, switches, and tabs immediately adjacent to the graphic/number they mutate; visual-mode buttons preview the real color/tone difference directly on the button.
5. **100% Offline Self-Contained**: Zero external CDN URLs (`fonts.googleapis.com`, `unpkg.com`, `jsdelivr`, etc.). Inline all theme CSS, component JS, and SVG/data URIs so the artifact remains runnable years later offline.
6. **Dual-Mode Export (`?export=still`)**: Every HTML file must support `?export=still` (automatically hiding pure interactive hints/chrome and freezing motion at the highest-information frame for crisp 2× summary image export) AND honor `@media (prefers-reduced-motion: reduce)`.

---

## 3. End-to-End Execution Workflow

### Step 1 — Pick Style & Read Its Triad Contract
List registered styles or inspect the chosen theme's contract:
```bash
python3 "$HOME/.gemini/config/skills/taste-visual-studio/scripts/visual_studio.py" list-themes
```
Read `themes/<id>/contract.md`, `themes/<id>/tokens.css`, `themes/<id>/motion.css`, and `components/studio_primitives.js`.

### Step 2 — Optional Bespoke Spot Illustration (`editorial_atelier` / `ink_wash_xuan` Deluxe Mode)
- **Default (fast / automated pipelines)**: Use parametric inline SVG that reacts live to interactive controls.
- **Deluxe Cover Mode** (when the user asks for a bespoke hand-painted editorial cover): Invoke `image-generator` with the exact paper ground (`#F6F3EB` for `editorial_atelier`, `#F4F0E6` for `ink_wash_xuan`), specifying `no text, delicate fine black fineliner ink line art with translucent terracotta and charcoal watercolor wash, generous matching background margin`, optimize it to compact WebP/PNG (`<120 KB`), and inline as a base64 data URI.

### Step 3 — Scaffold & Craft the Interactive Single-File HTML
Generate a clean starting skeleton (automatically inlining `base.css`, `tokens.css`, `motion.css`, and `studio_primitives.js`), then populate real domain data, bespoke visuals, and style-native interactions:
```bash
python3 "$HOME/.gemini/config/skills/taste-visual-studio/scripts/visual_studio.py" scaffold \
  --theme academic_sage \
  --title "Your Topic Title" \
  --output /path/to/slug.html
```

### Step 4 — Mandatory Taste Lint + Dual-Scale Chrome Visual Self-Check
Run the deterministic static audit FIRST (catches AI-slop, external CDNs, AND theme color/motion contract violations):
```bash
python3 "$HOME/.gemini/config/skills/taste-visual-studio/scripts/visual_studio.py" lint /path/to/slug.html
```
Then run headless Chrome dual-scale visual verification (renders 1:1 Desktop, 390px Mobile, and a **1/4-scale layout balance thumbnail** stitched into one contact sheet):
```bash
python3 "$HOME/.gemini/config/skills/taste-visual-studio/scripts/visual_studio.py" check /path/to/slug.html \
  --out /tmp/slug_check_sheet.png
```
**Inspect `/tmp/slug_check_sheet.png` with `read_file`!** Check composition balance at quarter-scale and typography/clipping/overlap at full scale. Fix any defects in one pass before exporting.

### Step 5 — Export 2× Compressed Summary Image (`?export=still`)
```bash
python3 "$HOME/.gemini/config/skills/taste-visual-studio/scripts/visual_studio.py" export /path/to/slug.html \
  --out /path/to/slug_summary.webp \
  --width 1200 \
  --scale 2
```
*(Supports `.webp` and `.png`; automatically compresses to stay under the `<300 KB` Git-friendly target while keeping crisp 2× Retina typography.)*

### Step 6 — Dual-Track Output Routing & Zero-Leak Check
Resolve the safe destination directory automatically (reads `~/.config/daily-secretary/config.json`):
```bash
python3 "$HOME/.gemini/config/skills/taste-visual-studio/scripts/visual_studio.py" route-output --scope personal --slug my_topic
# or --scope work --slug internal_triage
```
- **`personal` (generalized knowledge)**:
  - Interactive HTML → `<second_brain_dir>/03_Visuals/interactive/YYYY-MM-DD_<slug>.html`
  - Compressed 2× Summary Image → `<second_brain_dir>/03_Visuals/assets/YYYY-MM-DD_<slug>.webp` (or `.png`)
  - Embed inside the Obsidian note via `![[YYYY-MM-DD_<slug>.webp]]` plus a clickable link to the interactive HTML.
  - **Mandatory in `work` mode**: Run `patrol_collect.py check-sanitize` on BOTH the HTML and the referencing Markdown note before finishing.
- **`work` (proprietary / live-host / internal metrics)**:
  - Strictly write to `<work_local_dir>/visuals/YYYY-MM-DD_<slug>.{html,webp}` — NEVER touch `second_brain`.

---

## 4. Extending Your Personal Frontend Asset Library

To add a brand-new style family later:
1. Create `themes/<new_id>/{contract.md,tokens.css,motion.css}`.
2. Register it in `themes/manifest.json` (including its `lint_rules` for palette & motion enforcement).
3. Add any new zero-dependency interactive primitive to `components/studio_primitives.js`.
4. Run `python3 -m unittest discover -s "$HOME/.gemini/config/skills/taste-visual-studio/tests" -v` and sync via `sync-my-skills`.
