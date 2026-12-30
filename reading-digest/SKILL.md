---
name: reading-digest
description: >-
  AI-Native paper and technical article reading workflow for R&D engineers:
  fetches arXiv/alphaXiv metadata or reads local PDFs and clipped Markdown
  articles, synthesizes structured first-principles engineering notes into
  Obsidian second_brain (02_Topics/Papers or 02_Topics), runs work-mode
  sanitization checks, and logs follow-up sparks into curiosity_backlog.md.
  Use whenever the user says 精读这篇论文 / 读一下这篇论文 / 论文入库 /
  写入 Obsidian / 消化 Clippings / 整理剪藏文章 / 对比论文 / digest paper /
  reading digest.
---

# Reading Digest（研发工程师 AI-Native 论文与文章精读工作流）

Use this skill to turn raw arXiv/alphaXiv links, local PDFs, or clipped web articles (`00_Inbox/Clippings/`) into high-signal, first-principles Markdown notes inside the user's Obsidian `second_brain` vault — without maintaining Zotero or polluting Git with heavy PDF binaries.

All metadata fetching and inbox scanning are handled by [fetch_paper_meta.py](./scripts/fetch_paper_meta.py) (Python 3.10+ stdlib only; works across Linux, macOS, and Windows).

## Paths & Machine-Local Config

Reads `~/.config/daily-secretary/config.json` (same machine config as `daily-secretary`):
- `second_brain_dir` (default `~/Documents/Obsidian/second_brain`)
- `mode`: `"work"` (strict sanitization required before writing into `second_brain`) or `"personal"`

Destination folders inside `<second_brain_dir>`:
- **Papers**: `02_Topics/Papers/YYYY-MM-DD_<slug>.md`
- **Digested Articles**: `02_Topics/YYYY-MM-DD_<slug>.md` (or update in place inside `00_Inbox/Clippings/` and set `status: done` when the user just wants a summary added to the clipping)
- **Raw Clippings Inbox**: `00_Inbox/Clippings/`
- **Curiosity Radar**: `00_Inbox/curiosity_backlog.md`

> **Binary Storage Rule**: Never copy large PDF binaries into `second_brain` (Git repo). Keep PDF originals in Google Drive (`Papers/`) and record the share URL in the note's `drive_pdf:` frontmatter field if provided.

## Workflows

### 1. Digest an arXiv / alphaXiv Paper or Local PDF

1. **Fetch metadata** (for arXiv/alphaXiv URL or ID):
   ```bash
   python3 "$HOME/.gemini/config/skills/reading-digest/scripts/fetch_paper_meta.py" arxiv "<url_or_id>"
   ```
   - For a **local PDF**, read it directly via `read_file` (or extract text as needed).
   - For an **arXiv/alphaXiv URL**, supplement the metadata with web search / full-text inspection (or the `scientific-literature` plugin if installed) so methodology, ablations, and limitations are grounded in the actual paper — never fabricate numbers or claims.
2. **Synthesize through an R&D Systems & Algorithm Engineer's lens** (using `<second_brain_dir>/04_Templates/paper_note.md`):
   - Fill clean YAML frontmatter: `type: paper`, `title`, `date`, `year`, `area`, `status: done` (or `reading`), `rating` (`1`–`5`), `source`, `code`, `drive_pdf`, `tags: [paper, ...]`.
   - Cover all 5 high-signal sections concisely:
     1. **一句话核心贡献（TL;DR）**
     2. **第一性原理：解决了什么本质瓶颈？**
     3. **核心架构、表示与关键工程细节**（输入/输出维度与频率、训练数据配方、硬件/仿真假设）
     4. **批判性审视：局限性与真机落地隐坑**
     5. **对个人技术体系的启发（通用脱敏版）** + 衍生火花
3. **Write note & run mandatory sanitization check** (in `work` mode):
   ```bash
   python3 "$HOME/.gemini/config/skills/daily-secretary/scripts/patrol_collect.py" check-sanitize "<written_note_path>"
   ```
   - Fix any private IPs, company codenames, or local home paths immediately.
4. **Interactive Visual Companion (`taste-visual-studio` — Mode 2 Distill Explorable Essay)**:
   - For paper deep-dives, invoke `taste-visual-studio` in **Mode 2 (Multi-Chapter Distill Explorable Essay)** (`academic_sage` or `eink_monograph` by default) — **NEVER settle for a shallow 1-screen conclusion card**.
   - Before building the HTML, inspect the paper's methodology, appendices, proofs, causal/negative results, and complete ablation tables so the interactive page delivers genuine depth:
     - 4–6 progressive chapters with sticky TOC and reading progress;
     - ≥2 real playable causal labs (e.g., live physics/ODE simulator, step-by-step trace/race playback, draggable alignment/hyperparameter microscope with live-highlighted pseudocode);
     - Collapsible formal derivations/proofs + multi-tab full benchmark/ablation explorer + critical engineering pitfalls for real-world deployment;
     - Clean `?export=still` rules (`.tvs-still-hide-chapter`) so the exported 2× `.webp` card (`03_Visuals/assets/YYYY-MM-DD_<slug>.webp`, `<300 KB`) embeds crisply into Obsidian via `![[YYYY-MM-DD_<slug>.webp]]` alongside the link to `03_Visuals/interactive/YYYY-MM-DD_<slug>.html`.
   - Always visually inspect rendered screenshots via `read_file` AND run `check-sanitize` on the generated HTML before finishing.
5. **Update Curiosity Radar (optional)**: If the paper sparks a deeper systemic question worth investigating later, append a 1-line sanitized entry to `<second_brain_dir>/00_Inbox/curiosity_backlog.md`.
6. **Sync hint**: Remind the user (or commit/push if explicitly asked) so `second_brain` syncs cleanly via GitHub.

### 2. Digest Unread Web Clippings (`00_Inbox/Clippings/`)

1. List unread (`status: inbox`) clippings and papers:
   ```bash
   python3 "$HOME/.gemini/config/skills/reading-digest/scripts/fetch_paper_meta.py" list-inbox
   ```
2. Read the selected clipping(s), distill into 3 key insights + actionable takeaways (using `04_Templates/article_note.md` or prepending a crisp summary to the clipping), flip `status: inbox` → `status: done`, and move high-value pieces into `02_Topics/` if warranted.
3. Run `check-sanitize` in `work` mode before finalizing.

### 3. Cross-Paper Synthesis

When the user asks to compare papers already in `02_Topics/Papers/`:
- Read the relevant notes from `<second_brain_dir>/02_Topics/Papers/`, build a structured comparison table (problem formulation, representation, frequency, data requirement, pros/cons), and optionally save the synthesis as a new topic note in `02_Topics/`.

## Safety Invariants
- Never commit large PDF files into `second_brain`.
- In `work` mode, NEVER write company project codenames, internal IPs, or proprietary code into `second_brain`; always pass `check-sanitize`.
- Never invent experimental metrics or architecture details not verified from the paper.
