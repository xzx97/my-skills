# Generated Repository Blueprint & Engineering Flywheel

## 1. Directory Layout Produced by `scaffold.py`
```text
<project-root>/
├── AGENTS.md                                  # Root constitution (no YAML frontmatter, <=200 lines)
├── PROGRESS.md                                # Cross-session handoff snapshot
├── tasks.json                                 # Structured JSON task checklist & acceptance criteria
├── scripts/
│   └── verify_all.sh                          # One-command deterministic gate (--smoke & full check)
├── docs/
│   ├── adr/
│   │   └── 0001-initial-architecture.md       # Architecture Decision Record template
│   └── dev_logs/
│       ├── DEV_LOG.md                         # Chronological milestone log (pitfalls, root causes, fixes)
│       └── TROUBLESHOOTING_KB.md              # Numbered reusable troubleshooting knowledge base (KB-001+)
├── tests/
│   └── test_harness_governance.py             # Automated gate for tasks.json & Antigravity .agents/ rules
└── .agents/
    ├── rules/                                 # MUST stay flat (nested subdirs are ignored by Antigravity)
    │   ├── architecture-guard.md              # trigger: model_decision (boundaries, modules, Docs-First, Stub-First)
    │   ├── readability-and-comments.md        # trigger: glob on src (comments, docstrings, class & function design)
    │   ├── test-invariants.md                 # trigger: glob on tests (test matrix, AAA, isolation, anti-flakiness)
    │   └── cpp-hotpath-safety.md              # (cpp-python stack only) trigger: glob on cpp/**/*
    ├── skills/                                # Progressive Disclosure workflow skills
    │   ├── session-bootstrap/SKILL.md
    │   ├── spec-before-code/SKILL.md
    │   └── strict-tdd-loop/SKILL.md
    └── agents/
        └── adversarial-reviewer.md            # subagent: true, mainAgent: false (Generator != Evaluator)
```

## 2. Antigravity Parsing Rules Enforced by `--verify`
1. `AGENTS.md` is non-empty, has **no** YAML frontmatter, and stays concise (`<= 200` lines).
2. `.agents/rules/` is strictly **flat** (no nested folders), contains at least `architecture-guard.md`, `readability-and-comments.md`, and `test-invariants.md`, and every `.md` uses **snake_case** `trigger` (`always_on`, `model_decision`, `glob`, `manual`) with non-empty `globs` whenever `trigger: glob`.
3. Every `.agents/skills/<name>/SKILL.md` declares matching `name` + non-empty `description` and stays `< 500` lines.
4. `.agents/agents/adversarial-reviewer.md` declares `subagent: true` and `mainAgent: false`.
5. `tasks.json` is valid JSON with unique task IDs, valid statuses (`todo`, `in_progress`, `failing`, `passing`, `backlog`), valid `depends_on` references, non-empty `acceptance_criteria`, and non-empty `verification_cmd`.

## 3. Code & Testing Craftsmanship Pillars Embedded in `.agents/rules/`
- **Module Boundaries (`architecture-guard.md`)**: Split by domain cohesion and reason to change (forbid catch-all `utils/`/`helpers/`), expose explicit public APIs, keep dependencies unidirectional with zero cycles, provide module overviews, and write types + public signatures + docstrings/invariants before bodies.
- **Readability, Comments & Design (`readability-and-comments.md`)**: Comment *Why / Trade-offs*, invariants, and non-obvious edge cases (never syntax); require docstrings on public interfaces; decompose complex expressions; keep comments synced with code; build construct-valid classes with minimal mutable state, composition over inheritance, and immutable value objects; write flat guard-clause functions with explicit I/O and contract-oriented names.
- **High-Trust Testing (`test-invariants.md`)**: Design tests across **Behavioral Contracts**, **Boundary & Equivalence**, **Failure Modes / Recovery / Idempotency**, and **Property-Based / Golden fixtures**; write AAA-structured, self-documenting, strictly isolated tests using real objects or in-memory Fakes over over-mocking; ban bare `sleep()`, assertion weakening, and flaky-test masks.

## 4. Daily 5-Step Long-Horizon Flywheel
1. **Cold Start** (`session-bootstrap`): Inspect `git status/log`, read `PROGRESS.md` & `tasks.json`, run `./scripts/verify_all.sh --smoke`, claim **1** task.
2. **Docs, Spec & Test Matrix First** (`spec-before-code`): Update affected `docs/` first, present 4-part Spec + Signatures/Docstring Stubs + Happy/Boundary/Failure Test Matrix, wait for human approval.
3. **Small-Step TDD** (`strict-tdd-loop`): Red (failing Test Matrix cases) -> Green (minimal readable, documented code) -> Refactor & Full Check (`./scripts/verify_all.sh`) -> Update `tasks.json` / `PROGRESS.md` / `DEV_LOG.md` / `TROUBLESHOOTING_KB.md` -> Atomic Commit.
4. **Isolated Review** (`@adversarial-reviewer`): Clean-context evaluation of `git diff` across 6 dimensions (Contracts/Boundaries, Readability/Comments/Design, Test Authenticity, Failure Modes, Scope, Handoff Hygiene).
5. **Compound Learnings** (`/learn`): Turn recurring corrections into permanent rules in `.agents/rules/` or deterministic tests.
