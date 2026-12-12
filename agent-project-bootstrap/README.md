# `agent-project-bootstrap`

> **A deterministic Antigravity skill & zero-dependency scaffolder for long-horizon AI Agent software engineering.**
>
> **面向长周期 AI Agent 软件开发的确定性 Antigravity Skill 与零依赖项目脚手架。**

Grounded in Dave Farley's *Modern Software Engineering* (Managing Complexity & Optimizing for Learning) and Harness Engineering (`Agent = Model + Harness`), this skill bootstraps—or upgrades—any repository with externalized session memory, deterministic verification gates, Antigravity-compliant rules/skills/subagents, code readability & design craftsmanship standards, and high-trust testing discipline.

---

## English Guide

### What It Generates

Running `scripts/scaffold.py` produces a clean, Antigravity-verified foundation (preserving existing files unless `--force` is passed):

```text
<your-repo>/
├── AGENTS.md                                  # Concise root constitution (no YAML frontmatter, <=200 lines)
├── PROGRESS.md                                # Cross-session handoff snapshot
├── tasks.json                                 # Structured JSON task checklist & acceptance criteria
├── scripts/
│   └── verify_all.sh                          # One-command deterministic gate (--smoke & full check)
├── docs/
│   ├── adr/0001-initial-architecture.md       # Architecture Decision Record template
│   └── dev_logs/
│       ├── DEV_LOG.md                         # Chronological milestone & root-cause journal
│       └── TROUBLESHOOTING_KB.md              # Numbered reusable troubleshooting knowledge base (KB-001+)
├── tests/
│   └── test_harness_governance.py             # Automated governance gate (python / cpp-python stacks)
└── .agents/
    ├── rules/                                 # Strictly flat, snake_case trigger frontmatter
    │   ├── architecture-guard.md              # Module cohesion, boundaries, Docs-First, Stub-First
    │   ├── readability-and-comments.md        # Why-not-syntax comments, docstrings, class & function design
    │   ├── test-invariants.md                 # Test matrix, boundaries, failure paths, AAA, anti-flakiness
    │   └── cpp-hotpath-safety.md              # (cpp-python preset only)
    ├── skills/                                # Progressive Disclosure workflow skills
    │   ├── session-bootstrap/SKILL.md         # Cold start, baseline smoke check, claim 1 task
    │   ├── spec-before-code/SKILL.md          # Docs-First 4-part spec + docstring stubs + test matrix
    │   └── strict-tdd-loop/SKILL.md           # Red-Green-Refactor + readability/comment sync + atomic commit
    └── agents/
        └── adversarial-reviewer.md            # Clean-context 6-dimension code & architecture evaluator
```

### Installation & Usage

Clone the parent `my-skills` repo directly into Antigravity's global skills directory:

```bash
git clone git@github.com:xzx97/my-skills.git ~/.gemini/config/skills
```

Or run the scaffolder CLI directly (Python 3.10+, zero dependencies):

```bash
# Preview generated files without modifying disk
python3 ~/.gemini/config/skills/agent-project-bootstrap/scripts/scaffold.py \
  --target /path/to/repo --name my-project --stack python --dry-run

# Scaffold a new repo (or safely add new rules to an existing repo without overwriting custom files)
python3 ~/.gemini/config/skills/agent-project-bootstrap/scripts/scaffold.py \
  --target /path/to/repo --name my-project --stack python

# Supported stack presets: python | cpp-python | typescript | generic
# Verify Antigravity harness compliance on any repo
python3 ~/.gemini/config/skills/agent-project-bootstrap/scripts/scaffold.py --verify /path/to/repo
```

### Running Self-Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## 中文说明

`agent-project-bootstrap` 是基于《Modern Software Engineering》和 Harness Engineering 理念的 **Antigravity Skill**，一键落地或升级长周期项目工程规范：

- **外部持久化记忆**：`AGENTS.md` + `PROGRESS.md` + `tasks.json` + `docs/adr/` + `docs/dev_logs/`。
- **模块架构护栏（`architecture-guard.md`）**：领域内聚拆分（禁止 `utils/` 大杂烩）、显式导出公共边界、单向依赖、Docs-First 与“先定签名 + Docstring 桩，再填实现”。
- **代码可读性、注释与类/函数设计（`readability-and-comments.md`）**：注释只写 *Why / Trade-off* 与不变量（禁复述语法）、公开接口强制 Docstring、构造即合法、组合优于继承、卫语句扁平化、契约化命名。
- **高可信测试规范（`test-invariants.md`）**：行为契约 + 边界等价类 + 故障注入/恢复幂等 + 性质/Golden 测试；AAA 结构、严格隔离、优先内存 Fake、禁用裸 `sleep()`、严禁放宽断言、根治 Flaky Test。
- **日常 5 步飞轮**：`session-bootstrap` → `spec-before-code` → `strict-tdd-loop` → `@adversarial-reviewer`（6 维度独立审查）→ `/learn`。
