---
name: daily-secretary
description: >-
  Personal AI secretary for daily or on-demand Antigravity conversation patrol:
  summarizes work completed since the last patrol, recommends conversations to
  delete, archive, or rename with unified prefixes, maintains an INTP
  curiosity deep-dive radar in second_brain, and enforces strict work/personal
  sanitization boundaries. Use whenever the user says 每日巡检 / 今日巡检 /
  昨日复盘 / 个人秘书 / 巡检会话 / 好奇心雷达 / 整理今天会话 / 执行秘书审批 /
  审批脱敏稿 / daily patrol / daily secretary.
---

# Daily Secretary（个人秘书巡检与认知参谋）

Use this skill to run a structured, low-friction daily or on-demand patrol over local Antigravity conversations. It turns scattered exploratory chats into a calm daily review, actionable cleanup suggestions, and a curated INTP deep-dive backlog — **without ever deleting or archiving conversations behind the user's back**.

All data collection and safety checks are executed by the zero-dependency script [patrol_collect.py](./scripts/patrol_collect.py) (Python 3.10+ stdlib only; works across Ubuntu, macOS, and Windows).

## Machine-Local Configuration

Read machine-specific settings from `~/.config/daily-secretary/config.json` (kept outside the shared skills repo so work and personal machines use distinct modes):

- `mode`:
  - `"work"` (company machine): full detailed daily reviews are written ONLY to `<work_local_dir>/daily/YYYY-MM-DD.md` (never synced to personal cloud). Any generalizable tech insight or curiosity spark written into `<second_brain_dir>` MUST pass strict sanitization first.
  - `"personal"` (personal machine): daily reviews and topics can be written directly into `<second_brain_dir>/01_Daily/YYYY-MM-DD.md` and `<second_brain_dir>/02_Topics/`.
- `second_brain_dir`: path to the synced Obsidian Vault / exploration project (default `~/Documents/Obsidian/second_brain`).
- `work_local_dir`: path to the unsynced company local archive (default `~/Documents/Obsidian/work_local`).
- `naming_prefixes`: standard sidebar tags (`[主线]`, `[设计]`, `[手册]`, `[复盘]`, `[探索]`, `[草稿]`).

## Standard Patrol Workflow

### Step 1 — Collect Incremental Session Snapshot

Run the collector script to fetch all active conversations via Antigravity's `ConversationService` and compute deltas since `last_patrol_at`:

```bash
python3 "$HOME/.gemini/config/skills/daily-secretary/scripts/patrol_collect.py" collect
```

The JSON output includes:
- `config`: active `mode`, resolved paths, thresholds
- `window`: `last_patrol_at` → `now` (if a previous scheduled run was missed due to sleep/shutdown, the incremental window automatically covers everything since the last patrol!)
- `updated_conversations`: conversations modified since `last_patrol_at`, with their recent user message snippets and artifacts
- `all_active_conversations`: all non-archived conversations with heuristic flags (`is_trivial_candidate`, `is_idle_archive_candidate`, `needs_naming_prefix`)

### Step 2 — Produce the 4-Part Patrol Report

Present a concise, scannable report in the conversation with **exactly 4 sections**:

1. **① 工作与进展回顾（Daily Review）**
   - Summarize what was worked on since `last_patrol_at`, key breakthroughs/decisions, and unfinished TODOs.
   - If zero conversations changed since the last patrol, say so cleanly in 1 line and skip filler.

2. **② 会话减负与规范建议（Hygiene Triage — 仅建议，绝不擅自操作）**
   - Group recommendations with short numbers (`1, 2, 3...`) and clickable `[title](conversation://<id>)` links so the user can approve in 10 seconds:
     - 🗑️ **建议删除**：1–2 轮一次性查询、报错或空测试（跳过置顶会话和带 Artifact 的会话，除非明确已过时）
     - 📦 **建议归档**：已告一段落且超过 `idle_archive_days` 天未活跃的深度会话
     - ✏️ **建议改名**：尚未使用统一前缀 `[主线] / [设计] / [手册] / [复盘] / [探索] / [草稿]` 的会话
   - **Hard Safety Rule**: NEVER call `DeleteConversation` or `UpdateConversation` during the patrol itself. Only propose actions and wait for explicit user approval.

3. **③ ✨ INTP 好奇心深挖雷达（Curiosity Radar）**
   - Read `<second_brain_dir>/00_Inbox/curiosity_backlog.md`, and check if unread web clippings or clipped papers have accumulated in `<second_brain_dir>/00_Inbox/Clippings/` or `<second_brain_dir>/02_Topics/Papers/` (`status: inbox`).
   - Scan `updated_conversations` for half-explored technical sparks, mathematical abstractions, new tools, or architectural ideas the user touched on but had no time to pursue.
   - Append any **new, sanitized** sparks to `curiosity_backlog.md` (avoid duplicates).
   - Pick **1 high-leverage topic** from the backlog or unread reading inbox (balancing relevance to current mainlines × depth of systematic value) and briefly explain **why it is worth a 30-minute deep dive** and a concrete starting angle.

4. **④ 脱敏知识毕业提醒（Sanitization & Graduation Gate）**
   - In `mode == "work"`:
     - Write the full local daily review to `<work_local_dir>/daily/YYYY-MM-DD.md` (append if the file for today already exists).
     - If today's sessions yielded reusable general tech insights or paper takeaways, write a **fully sanitized draft** (zero company names, internal project codenames, private IPs `10.x`/`172.16-31.x`/`192.168.x`, SSH ports, or raw internal paths) into `<second_brain_dir>/00_Inbox/sanitized_staging.md` and run the mandatory leak check:
       ```bash
       python3 "$HOME/.gemini/config/skills/daily-secretary/scripts/patrol_collect.py" check-sanitize "<path-to-file>"
       ```
     - Never write unsanitized work logs directly into `<second_brain_dir>/01_Daily/` or `02_Topics/` without user review.
   - In `mode == "personal"`:
     - Write the daily review directly to `<second_brain_dir>/01_Daily/YYYY-MM-DD.md`.

### Step 3 — Update Patrol Cursor

Once the report and files are written, advance `last_patrol_at`:

```bash
python3 "$HOME/.gemini/config/skills/daily-secretary/scripts/patrol_collect.py" mark-patrolled
```

### Step 4 — Executing User Approvals (Decoupled From Notification Thread)

The scheduled patrol thread is designed to stay a **pure, read-only notification feed** (so the user never needs to pollute it with ad-hoc dialogue). Approvals can be executed from **any** conversation (e.g., `[草稿] 临时杂问与速查` or a fresh chat) when the user says things like `"执行秘书审批：脱敏稿全入库，会话归档 1、2"` or `"审批脱敏稿"`:

1. Read the latest daily patrol file in `<work_local_dir>/daily/` (in `work` mode) or `<second_brain_dir>/01_Daily/` (in `personal` mode) plus `<second_brain_dir>/00_Inbox/sanitized_staging.md`, and run `patrol_collect.py collect` if fresh conversation IDs are needed.
2. Use the `conversations` skill (`DeleteConversation` / `UpdateConversation`) strictly for the exact approved IDs (never deleting the scheduled patrol notification thread, the current conversation, or unapproved pinned chats).
3. When the user approves staged sanitized notes in `00_Inbox/sanitized_staging.md`, graduate each approved draft into `<second_brain_dir>/02_Topics/<slug>.md` with standard YAML frontmatter (`type: topic`, `title`, `date`, `status: done`, `leverage`, `tags`), clear the graduated entries from `sanitized_staging.md`, run `check-sanitize` across all written files, and `git add && git commit && git push` when a Git remote is configured.
4. **Notification Thread Context Hygiene**: When the reused scheduled patrol thread grows past ~15 runs (or >300k context), remind the user they can simply archive that old patrol thread once — `--reuse-conversation` will automatically spawn a fresh, low-context notification thread on the next scheduled trigger.

## Hard Safety Invariants

- **Read-Only Patrol by Default**: Never delete, archive, or rename conversations until the user explicitly confirms.
- **Zero Leak into `second_brain`**: In `work` mode, ALWAYS run `check-sanitize` on any file written or modified inside `<second_brain_dir>` (including `curiosity_backlog.md` and `sanitized_staging.md`) and fix any flagged matches before finishing.
- **Keep It Short**: The daily patrol report should take under 60 seconds to read.
