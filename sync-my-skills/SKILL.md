---
name: sync-my-skills
description: >-
  Automatically synchronize global Antigravity skills (~/.gemini/config/skills)
  with the cloud Git repository (git@github.com:xzx97/my-skills.git): pull cloud
  updates safely, push new/updated local skills after hygiene checks, sync skills
  to remote SSH containers, or configure unattended periodic auto-sync via cron.
  Use whenever the user says 同步 skill / 更新 skills / 拉取云端 skill / 推送 skill 到
  github / 开启自动同步 skill / sync my skills / update global skills.
---

# Sync My Skills

Use this skill to keep `~/.gemini/config/skills` synchronized with `git@github.com:xzx97/my-skills.git` across workstations and remote containers without manual `git clone` / `git pull` / `git push` boilerplate.

All actions are executed by the zero-dependency script [sync_skills.py](./scripts/sync_skills.py) (Python 3.10+ stdlib only).

## Workflows

### 1. Pull Cloud Updates (Default)
Safely clone (if missing) or fast-forward pull latest skills from GitHub without overwriting uncommitted local edits:

```bash
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" pull
```

- Existing non-Git skills directory (e.g., copied manually on a container): pass `--adopt` to back up existing files first and connect to `origin/main`.
- Dirty working tree that should be preserved on top of cloud updates: pass `--autostash`.

### 2. Push Local New or Updated Skills to GitHub
Runs a mandatory pre-push hygiene audit (blocks nested `.git` folders, secrets, and hardcoded machine-local home directory paths in `SKILL.md`), commits with a Conventional Commit message, rebases if needed, and pushes:

```bash
# Preview audit and commit message first (optional)
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" push --dry-run

# Commit and push
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" push
```

### 3. Check Sync Status
Inspect local HEAD, ahead/behind counts against `origin/main`, dirty files, and installed skills:

```bash
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" status
```

### 4. Push All Skills to a Remote SSH Container
Stream a clean `git archive` snapshot of all tracked skills to a remote host/container (works even when the container has no GitHub SSH keys):

```bash
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" remote --ssh <HOST>
```

### 5. Enable / Disable Unattended Automatic Pull (Cron)
Install an idempotent user-crontab job that silently fast-forward pulls every 30 minutes (or a custom `--schedule`) and logs to `~/.gemini/config/skills/.sync.log`:

```bash
# Enable auto-sync (every 30 minutes by default)
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" install-cron --schedule "*/30 * * * *"

# Disable auto-sync
python3 "$HOME/.gemini/config/skills/sync-my-skills/scripts/sync_skills.py" remove-cron
```

## Safety Invariants
- Never runs destructive `git reset --hard` on an already-managed Git repo.
- Refuses to pull over uncommitted local changes unless `--autostash` is explicitly passed.
- Always creates a timestamped backup directory before `--adopt`.
- Always runs secret, nested-`.git`, and local-path audits before `push`.
