---
name: agent-project-bootstrap
description: >-
  Scaffold or upgrade a standardized Agent-Based software engineering foundation
  (AGENTS.md, PROGRESS.md, tasks.json, docs/adr, docs/dev_logs, flat .agents/rules
  for architecture/readability/comments/design/testing, .agents/skills,
  .agents/agents/adversarial-reviewer.md, scripts/verify_all.sh, and automated
  governance tests) into any new or existing repository. Use whenever the user
  starts a new project, initializes a repo, upgrades project coding/testing rules,
  asks to set up development standards/harness/governance, or says 新建项目 /
  初始化项目 / 搭建开发规范框架 / 搭基础框架 / 升级项目规范 / bootstrap agent project.
---

# Agent-Based Project Bootstrap

Use this skill to establish or upgrade a deterministic, long-horizon engineering harness grounded in Modern Software Engineering (MSE), Docs-First discipline, readable code & design craftsmanship, high-trust testing, structured session handoffs, and isolated adversarial review.

## Workflow

### 1. Clarify Minimal Project Parameters (If Unknown)
Before scaffolding, determine from the user prompt or existing repo files (ask only what is genuinely missing):
- **Target directory** (`--target`): repository root path.
- **Project name** (`--name`): defaults to target directory basename.
- **Tech stack preset** (`--stack`): `python` | `cpp-python` | `typescript` | `generic` (default: `python`).
- **Optional custom commands**: `--smoke-cmd` (<10s fast check) and `--full-cmd` (full lint + typecheck + regression suite).

### 2. Run the Deterministic Scaffolder
Run [scaffold.py](./scripts/scaffold.py) from this skill directory (Python 3.10+ stdlib only, zero external dependencies). Existing files are preserved by default unless `--force` is explicitly passed:

```bash
python3 <SKILL_DIR>/scripts/scaffold.py \
  --target <REPO_DIR> \
  --name <PROJECT_NAME> \
  --stack <python|cpp-python|typescript|generic>
```

*(When installed globally, `<SKILL_DIR>` is `$HOME/.gemini/config/skills/agent-project-bootstrap`; when installed per-project, it is `<REPO>/.agents/skills/agent-project-bootstrap`.)*

- Preview changes without writing files: add `--dry-run`.
- Safely add newly introduced rules (e.g., `readability-and-comments.md`) to an already-bootstrapped repo: run **without** `--force`.
- Refresh all templates to the latest standard (review `git diff` afterward): pass `--force`.

### 3. Tailor Project-Specific Content
After scaffolding, customize generated placeholders to match the real project:
1. Fill `AGENTS.md` Section 1 with real repo paths, stack details, and Gold Standard exemplar links once `T-001` lands.
2. Replace starter task `T-001` in `tasks.json` with concrete vertical-slice milestones and testable `acceptance_criteria`.
3. Wire real build, lint, typecheck, and regression test commands into `scripts/verify_all.sh`.
4. Verify `globs` in `.agents/rules/readability-and-comments.md` and `.agents/rules/test-invariants.md` match the repo's actual source and test directories.

### 4. Validate the Generated Harness (Mandatory)
Run the built-in validator to confirm zero Antigravity parsing pitfalls (flat `.agents/rules/`, snake_case `trigger`, concise frontmatter-free `AGENTS.md`, required rules/skills/reviewer, valid `tasks.json`):

```bash
python3 <SKILL_DIR>/scripts/scaffold.py --verify <REPO_DIR>
```

For `python` or `cpp-python` stacks with `pytest` available, also run:
```bash
pytest <REPO_DIR>/tests/test_harness_governance.py -v
```

### 5. Reference
See [FILE_MAP.md](./resources/FILE_MAP.md) for the full directory blueprint, Antigravity customization constraints, code/test craftsmanship pillars, and the daily 5-step flywheel.
