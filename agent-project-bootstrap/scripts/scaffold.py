#!/usr/bin/env python3
"""Deterministic scaffolder and validator for the Agent-Based Engineering Foundation.

Generates a Modern Software Engineering (MSE) + Antigravity harness into any new or
existing repository:
  - Root constitution & handoff state: AGENTS.md, PROGRESS.md, tasks.json
  - Verification & docs: scripts/verify_all.sh, docs/adr/, docs/dev_logs/
  - Antigravity customizations: flat .agents/rules/ (architecture, readability &
    code design, test invariants), progressive-disclosure .agents/skills/, and an
    isolated .agents/agents/adversarial-reviewer.md subagent
  - Automated governance tests for Python / C++-Python repositories

Zero external dependencies (Python 3.10+ standard library only) so the script can run
inside minimal CI images, containers, or fresh developer environments.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import stat
import sys
from pathlib import Path
from typing import Any

VALID_STACKS = ("python", "cpp-python", "typescript", "generic")
VALID_TASK_STATUSES = {"todo", "in_progress", "failing", "passing", "backlog"}
VALID_RULE_TRIGGERS = {"always_on", "model_decision", "glob", "manual"}
REQUIRED_RULE_FILES = (
    "architecture-guard.md",
    "readability-and-comments.md",
    "test-invariants.md",
)
REQUIRED_SKILLS = ("session-bootstrap", "spec-before-code", "strict-tdd-loop")


def _stack_defaults(stack: str) -> dict[str, str]:
    """Return stack-specific verification commands, glob patterns, and rule flags.

    Args:
        stack: One of VALID_STACKS.

    Returns:
        Dictionary containing stack description, default smoke/full shell commands,
        source/test glob patterns for Antigravity rules, and optional extra rule ID.

    Raises:
        ValueError: If stack is not in VALID_STACKS.
    """
    if stack not in VALID_STACKS:
        raise ValueError(f"Unsupported stack {stack!r}; expected one of {VALID_STACKS}")

    if stack == "python":
        return {
            "stack_desc": (
                "Python 3.12+ (managed via `uv`, linted by `ruff`, "
                "type-checked by `mypy --strict`, tested by `pytest`)"
            ),
            "smoke_body": (
                "uv run ruff check .\n"
                "uv run pytest tests/test_harness_governance.py -q"
            ),
            "full_body": "uv run ruff check .\nuv run mypy src\nuv run pytest -v",
            "src_globs": "src/**/*.py, app/**/*.py, pkg/**/*.py, lib/**/*.py, *.py",
            "test_globs": "tests/**/*, **/*_test.py, **/test_*.py",
            "extra_rule": "",
        }
    if stack == "cpp-python":
        return {
            "stack_desc": (
                "C++20 + nanobind (CMake/Ninja, `-Werror`, GoogleTest/TSan) + "
                "Python 3.12+ (`uv`, `ruff`, `mypy --strict`, `pytest`)"
            ),
            "smoke_body": (
                "cmake --build build\n"
                "ctest --test-dir build --output-on-failure\n"
                "pytest tests/test_harness_governance.py -q"
            ),
            "full_body": (
                "cmake --build build\n"
                "ctest --test-dir build --output-on-failure\n"
                "ruff check .\n"
                "mypy python\n"
                "pytest -v"
            ),
            "src_globs": "src/**/*, cpp/**/*, include/**/*, python/**/*.py",
            "test_globs": "tests/**/*, cpp/tests/**/*, **/*_test.*",
            "extra_rule": "cpp-hotpath",
        }
    if stack == "typescript":
        return {
            "stack_desc": "TypeScript (`strict: true`, ESLint/Biome, Vitest/Jest)",
            "smoke_body": "npm run typecheck\nnpm test -- --run",
            "full_body": "npm run lint\nnpm run typecheck\nnpm test -- --run",
            "src_globs": (
                "src/**/*.ts, src/**/*.tsx, packages/**/*.ts, packages/**/*.tsx, "
                "app/**/*.ts, app/**/*.tsx, lib/**/*.ts"
            ),
            "test_globs": "tests/**/*, **/*.test.ts, **/*.test.tsx, **/*.spec.ts",
            "extra_rule": "",
        }
    return {
        "stack_desc": (
            "Multi-language / Generic Engineering Stack "
            "(customize commands in `scripts/verify_all.sh`)"
        ),
        "smoke_body": 'echo "[TODO] Wire fast (<10s) smoke test command here"',
        "full_body": 'echo "[TODO] Wire full lint + typecheck + regression test commands here"',
        "src_globs": "src/**/*, pkg/**/*, lib/**/*, include/**/*",
        "test_globs": "tests/**/*, **/*_test.*, **/*.spec.*",
        "extra_rule": "",
    }


def _render_files(
    project_name: str,
    stack: str,
    smoke_cmd_override: str | None,
    full_cmd_override: str | None,
) -> dict[str, tuple[str, bool]]:
    """Render all scaffolded repository files in memory.

    Args:
        project_name: Human-readable repository/project identifier.
        stack: Stack preset name from VALID_STACKS.
        smoke_cmd_override: Optional custom shell command(s) for `--smoke` mode.
        full_cmd_override: Optional custom shell command(s) for full regression mode.

    Returns:
        Mapping of relative file path -> `(file_content, is_executable)`.
    """
    today = dt.date.today().isoformat()
    cfg = _stack_defaults(stack)
    smoke_body = smoke_cmd_override if smoke_cmd_override else cfg["smoke_body"]
    full_body = full_cmd_override if full_cmd_override else cfg["full_body"]

    # AGENTS.md deliberately omits YAML frontmatter: Antigravity injects root AGENTS.md
    # unconditionally as plain Markdown and caps rule conciseness to prevent context rot.
    agents_md = f"""# AGENTS.md — {project_name} Engineering Constitution

> Every human engineer and AI agent MUST read this file, `PROGRESS.md`, and `tasks.json` before modifying anything.

## 1. Repository Map & Deterministic Commands
- **Project**: `{project_name}`
- **Tech Stack**: {cfg["stack_desc"]}
- **Fast Smoke Test (<10s)**: `./scripts/verify_all.sh --smoke`
- **Full Regression Gate**: `./scripts/verify_all.sh`
- **Gold Standard Exemplars**: *(link your first verified reference module & test file here once `T-001` lands)*
- **Key Docs**: @[ADR Directory](docs/adr/) · @[Dev Log](docs/dev_logs/DEV_LOG.md) · @[Troubleshooting KB](docs/dev_logs/TROUBLESHOOTING_KB.md)

## 2. Modern Software Engineering Invariants
1. **Docs-First (Highest Priority)**: Whenever architecture, interfaces, protocols, or roadmap evolve, update `docs/` and configs **BEFORE** editing source code.
2. **Small Vertical Slices (One Task at a Time)**: Claim only ONE unblocked task from `tasks.json` per cycle. Keep commits small, atomic, and rollbackable.
3. **Spec, Signatures & Test Matrix Before Code**: For cross-module changes (`>=3` files or new public APIs), align the 4-part spec, public signatures/docstrings/stubs, and test matrix (happy, boundary, failure paths) before writing implementation code.
4. **Readable, Self-Explaining Code**: Require docstrings on public interfaces; comment *why*, invariants, and non-obvious edge cases (never restate syntax); keep modules cohesive, classes construct-valid, and functions flat and unit-testable.
5. **Empirical Verification & Full Regression**: Every change MUST run `./scripts/verify_all.sh` (all historical + new tests, 0 regressions). Never guess-fix a bug—write a failing reproduction test first, and root-cause flaky tests instead of masking them.
6. **Preserve Settled Decisions**: Never silently revert Architecture Decision Records in `docs/adr/`.

## 3. Hard Prohibitions
- **NEVER weaken, skip, or delete existing tests or assertions** (e.g., downgrading exact checks to `is not None`) to make checks pass.
- **NEVER mask flaky tests** with bare `sleep()` waits or blind retries; fix the underlying race condition or state leak.
- **NEVER swallow exceptions** or hardcode workarounds around failing edge cases.
- **NEVER leave stale/contradictory comments** or accumulate unrelated helpers in catch-all `utils/`/`helpers/` files.
- **NEVER refactor unrelated files** outside the claimed task scope.
- **NEVER end a cycle without updating handoff state**: update `tasks.json`, `PROGRESS.md`, `docs/dev_logs/DEV_LOG.md`, and `docs/dev_logs/TROUBLESHOOTING_KB.md` before committing.
"""

    progress_md = f"""# Project Progress & Session Handoff Log

> New sessions MUST read this file and `tasks.json` first (see `.agents/skills/session-bootstrap/SKILL.md`).
> Detailed engineering journal: `docs/dev_logs/DEV_LOG.md` ｜ Reusable pitfalls: `docs/dev_logs/TROUBLESHOOTING_KB.md`.

## Latest Session ({today})
- **Completed**:
  - Bootstrapped Agent-Based engineering foundation (`AGENTS.md`, `PROGRESS.md`, `tasks.json`, `scripts/verify_all.sh`, `docs/adr/`, `docs/dev_logs/`, `.agents/`).
- **Verification**:
  - Harness governance validation passed.
- **Known Pitfalls / Decisions**:
  - Docs-First rule active: update `docs/` before changing interfaces or architecture.
  - Keep `.agents/rules/` strictly flat with snake_case `trigger` frontmatter.
  - Readability, design craftsmanship, and boundary/failure-path test standards enabled under `.agents/rules/`.
- **Next Entry Point**:
  - Define initial architecture & milestone tasks in `docs/adr/0001-initial-architecture.md` and `tasks.json`, then claim `T-001` via `spec-before-code`.
"""

    tasks_payload: dict[str, Any] = {
        "project": project_name,
        "stack": stack,
        "active_milestone": "M0: Foundation & Walking Skeleton",
        "tasks": [
            {
                "id": "T-001",
                "tier": "P0",
                "title": (
                    "Define core architecture boundaries, initial ADR, "
                    "and walking-skeleton vertical slice"
                ),
                "depends_on": [],
                "status": "todo",
                "acceptance_criteria": [
                    "docs/adr/0001-initial-architecture.md documents module boundaries and core interfaces",
                    "scripts/verify_all.sh runs real build/lint/typecheck/test commands for this repository",
                    "Minimal end-to-end vertical slice passes both --smoke and full ./scripts/verify_all.sh with 0 regressions",
                ],
                "verification_cmd": "./scripts/verify_all.sh",
            }
        ],
    }
    tasks_json = json.dumps(tasks_payload, indent=2, ensure_ascii=False) + "\n"

    verify_sh = f"""#!/usr/bin/env bash
# Deterministic verification harness for {project_name}.
# Modes:
#   --smoke   Fast (<10s) baseline health check for session-bootstrap
#   (default) Full lint + typecheck + cumulative regression suite
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${{BASH_SOURCE[0]}}")/.." && pwd)"
cd "$ROOT_DIR"

RUN_SMOKE=0
for arg in "$@"; do
    case "$arg" in
        --smoke) RUN_SMOKE=1 ;;
        *)
            echo "Unknown argument: $arg (supported: --smoke)" >&2
            exit 2
            ;;
    esac
done

if [[ "$RUN_SMOKE" -eq 1 ]]; then
    echo "============================================================"
    echo "[SMOKE] Running fast baseline check for {project_name}..."
    echo "============================================================"
{_indent(smoke_body, 4)}
    echo "FAST SMOKE CHECK PASSED!"
    exit 0
fi

echo "============================================================"
echo "[FULL] Running full regression gate for {project_name}..."
echo "============================================================"
{full_body}
echo "============================================================"
echo "ALL REGRESSION GATES PASSED!"
echo "============================================================"
"""

    adr_0001 = f"""# ADR-0001 · Initial Architecture & Module Boundaries ({project_name})

- **Date**: {today}
- **Status**: Proposed

## Context
Document the core problem, non-functional requirements (latency, reliability, cross-platform support, safety), and constraints driving `{project_name}`.

## Decision
Define the top-level module boundaries, unidirectional dependency law, and core domain interfaces here **before** writing implementation code.

## Consequences
- Positive trade-offs and invariants enforced by automated tests/linters.
- Known limitations or follow-up items tracked in `tasks.json`.
"""

    dev_log = f"""# `{project_name}` Engineering Dev Log

> Chronological milestone log recording design trade-offs, wrong turns, real bugs encountered, diagnostic steps, root-cause fixes, and full regression results.

---

## {today} · Project Foundation Bootstrap
- **Goal**: Establish standardized Agent-Based engineering harness (`AGENTS.md`, `PROGRESS.md`, `tasks.json`, `.agents/`, `scripts/verify_all.sh`, `docs/adr/`, `docs/dev_logs/`).
- **Pitfalls & Lessons**: *(Record real issues encountered during implementation here and distill reusable entries into `TROUBLESHOOTING_KB.md`.)*
- **Verification**: Harness governance validator passed.
"""

    kb_md = f"""# `{project_name}` Troubleshooting Knowledge Base

> Reusable engineering pitfalls indexed by domain (`KB-001`, `KB-002`, ...). Format: Symptom -> Diagnosis -> Root Cause -> Fix -> Prevention.

---

## Environment & Tooling

### `KB-001` · Antigravity `.agents/` Configuration Pitfalls
- **Symptom**: Project rules or custom reviewers appear silently ignored in Antigravity.
- **Root Cause**: Nested subdirectories under `.agents/rules/`, camelCase `trigger` keys (e.g. `alwaysOn`), or missing YAML frontmatter.
- **Prevention**: Keep `.agents/rules/` strictly flat, use snake_case `trigger` (`always_on`, `model_decision`, `glob`, `manual`), and keep `AGENTS.md` frontmatter-free and concise (`<=200` lines). Verified automatically by governance checks.
"""

    arch_rule = """---
trigger: model_decision
description: >-
  Apply when creating new modules, changing public APIs, refactoring across layers,
  adding dependencies or protocols, or modifying cross-module boundaries.
---

# Architecture, Module Design & Docs-First Guardrails

1. **Docs-First Before Code**:
   - Update affected design docs (`docs/adr/`, architecture/interface docs) and configs BEFORE changing public interfaces or module boundaries.
2. **Domain-Cohesive Modules (Control Context Radius)**:
   - Split modules by *reason to change* and domain cohesion so an agent can understand a module in one focused read.
   - NEVER dump unrelated functions into catch-all `utils/`, `helpers/`, or `common/` files.
3. **Explicit Public Boundaries & Unidirectional Dependencies**:
   - Declare explicit public APIs (`__all__`, `include/` headers, barrel exports) and hide internal details inside private modules or `internal/`.
   - Cross-module imports MUST go through public contracts only—never import another module's private internals.
   - Keep pure Domain/Core logic inside and push IO, database, network, hardware, and third-party SDKs to outer adapter layers; **zero circular dependencies**.
   - Give every core module a concise overview (entrypoint docstring or module `README.md`) stating what it owns, what it does *not* own, and its core data flow.
4. **Cross-Platform Discipline**:
   - Never hardcode host OS system paths (such as `/var`, `/sys`, `C:\\...`); isolate OS-specific primitives in a dedicated platform adapter layer.
5. **Stub & Contract-First Protocol**:
   - For changes spanning `>=3` files or introducing new subsystems, write data types, public signatures, docstrings, invariant comments, and stubs first; obtain human approval before filling function bodies.
6. **ADR Requirement**:
   - Introducing a new dependency, altering wire/storage protocols, or changing module boundaries requires a concise ADR in `docs/adr/` (context, decision, trade-offs).
"""

    readability_rule = f"""---
trigger: glob
globs: "{cfg["src_globs"]}"
---

# Code Readability, Commenting & Design Craftsmanship

## A. Commenting & Readability Standards
1. **Comment Intent & Rationale, Never Syntax**:
   - NEVER write comments that restate literal syntax (e.g., `# increment counter by 1`, `// loop over items`).
   - MUST write concise comments for:
     - **Why / Trade-offs**: why this algorithm, data structure, or threshold was chosen and what alternative was rejected (especially for perf, concurrency, memory, or external compatibility).
     - **Invariants & Pre/Post-conditions**: conditions that must hold before, during, and after a function call or state transition.
     - **Non-obvious Edge Cases & Workarounds**: special handling for upstream quirks, timing issues, or bug workarounds (cite Issue/ADR/KB ID when available).
2. **Public Interfaces Require Docstrings**:
   - Every exported module entrypoint, public class, key data structure, and public function/method MUST have a language-standard docstring covering responsibility, parameter/return contracts, and exceptions/error codes.
3. **Explain Complex Expressions & State Transitions**:
   - Decompose complex boolean predicates, bitwise ops, regexes, math formulas, or state machine transitions into named variables or helper functions, and add a brief domain/protocol/physical meaning comment.
4. **Keep Comments Synchronized**:
   - Update or delete comments whenever behavior changes; stale or contradictory comments are bugs.

## B. Class Design (Lean Responsibilities & Explicit Lifecycle)
5. **Single Responsibility & Minimal Mutable State**:
   - Keep one cohesive set of state and operations per class; avoid both "God Classes" and pointless one-field anemic wrappers.
6. **Make Illegal States Unrepresentable (Construct-Valid)**:
   - Validate inputs and establish invariants in the constructor/initializer—avoid half-initialized objects requiring a separate `.init()` call.
   - Express mutually exclusive states with types or enums instead of scattered boolean flags.
7. **Composition Over Deep Inheritance**:
   - Prefer composition and dependency injection (especially for IO, clocks, RNG, and external clients) over deep inheritance trees so behavior stays transparent and unit-testable.
8. **Separate Stateful Entities from Value Objects**:
   - Stateful resources/services MUST define explicit cleanup contracts (`close()` / context manager / RAII); pure data carriers SHOULD be immutable (`frozen=True` / `readonly`).

## C. Function Design (Short, Flat, Testable)
9. **Single Level of Abstraction & Guard Clauses**:
   - Handle invalid inputs and early exits upfront with guard clauses so the main execution path stays flat and readable.
10. **Control Length, Parameter Count & Testability**:
    - Keep functions focused on one cohesive task (typically tens of lines); if a block cannot be unit-tested independently, extract or decouple it.
    - Group `>3-4` parameters (especially repeated same-type arguments or boolean flags) into a typed config/request object.
11. **Explicit Inputs, Outputs & Side Effects**:
    - Drive behavior from explicit arguments and return values; avoid hidden mutations to globals or environment state. Signal unavoidable side effects in both function name and docstring.
12. **Naming as Contract**:
    - Use clear `verb_noun` names (`parse_config`, `compute_retry_delay`); prefix boolean predicates with `is_`, `has_`, `can_`, or `should_`; avoid vague names (`handle_data`, `process`, `do_work`).
"""

    test_rule = f"""---
trigger: glob
globs: "{cfg["test_globs"]}"
---

# Test Case Design & Test Code Craftsmanship

## A. Test Case Design (Cover Where Systems Actually Break)
1. **Test Observable Contracts, Not Private Internals**:
   - Assert public behaviors, schemas, error/exit codes, and invariants. Ask: *"If internals are rewritten while preserving the public contract, will this test still pass?"*
2. **Boundary & Equivalence Partitioning**:
   - Avoid redundant near-duplicate cases; focus on high-risk boundaries:
     - **Quantity & capacity**: `0`, `1`, `N`, `N+1`, empty collections/strings/configs.
     - **Numeric, time & state edges**: `0`, negative, max values, timeout thresholds, illegal state transitions (e.g., calling `step()` before init or writing after close).
3. **Failure Modes, Recovery & Idempotency**:
   - Exercise dependency failures (timeouts, error codes/exceptions, partial writes, disconnects, permission errors).
   - Verify retry idempotency (no duplicate side effects), post-failure state consistency, and cleanup of locks, file handles, and connections.
4. **Property-Based & Golden Tests**:
   - For codecs, parsers, numerical algorithms, or state transforms, use property-based tests (e.g., Hypothesis / proptest / fast-check) to verify round-trip or conservation invariants with auto-shrinking.
   - Store real snapshots or historical bug reproductions as Golden/Regression fixtures.

## B. Test Code Craftsmanship (High-Trust Assets)
5. **Arrange-Act-Assert (AAA) & Self-Documenting Names**:
   - Test one behavior per case, readable within a single screen, with clear Arrange / Act / Assert phases.
   - Name tests after scenario, action, and expected outcome (e.g., `test_retry_stops_after_max_attempts_on_timeout`), never `test_1` or `test_func`.
   - Extract complex setup into Fixtures or Builders, and comment non-obvious assertions with their business/contract rationale.
6. **Strict Isolation, Determinism & Anti-Flakiness**:
   - Zero shared mutable global state, zero test-order dependence, and clean teardown of temp files/resources.
   - Eliminate bare `sleep()` waits; use fake clocks/injected time sources, events, barriers, or bounded condition checks.
   - NEVER mask a flaky test with blind retries or longer sleeps—root-cause the race condition or state leak.
7. **Prefer Real Objects & In-Memory Fakes Over Over-Mocking**:
   - Prefer real objects or lightweight in-memory Fakes/Stubs over mock chains that only replay scripted expectations.
   - Mock only slow or uncontrollable external boundaries; avoid brittle assertions on private helper call counts.
8. **Hard Anti-Regression Invariants**:
   - **NEVER weaken existing assertions** (no deleting, skipping, or loosening `assert result == expected` into `assert result is not None`). If a spec genuinely changed, explain why and confirm first.
   - **Bugfix reproduction first**: write a failing test that reproduces the exact real error before applying the fix.
   - **Cumulative full regression**: every new milestone adds dedicated test files and MUST pass all historical + new tests via `./scripts/verify_all.sh` with 0 regressions.
"""

    bootstrap_skill = """---
name: session-bootstrap
description: >-
  Cold-start a new engineering session safely: inspect Git state, read PROGRESS.md and
  tasks.json, run the fast smoke check, and claim exactly one next unblocked task.
  Use at the start of any new session or before switching tasks.
---

# Session Bootstrap Procedure

1. **Inspect Git State**: Run `git status -sb` and `git log -n 8 --oneline`.
2. **Load Handoff State**: Read `PROGRESS.md`, `tasks.json`, and recent entries in `docs/dev_logs/TROUBLESHOOTING_KB.md`.
3. **Verify Baseline Health**: Run `./scripts/verify_all.sh --smoke`.
   - **Hard Stop**: If the baseline is broken, fix it BEFORE claiming any new feature task.
4. **Claim Exactly One Task**: Pick the highest-priority `"failing"` or `"todo"` task in `tasks.json` whose `depends_on` tasks are all `"passing"`.
5. **Report Readiness**: Summarize Git HEAD, baseline result, and the single claimed task + acceptance criteria.
"""

    spec_skill = """---
name: spec-before-code
description: >-
  Docs-First alignment before implementation: read ADRs and affected modules, propose
  doc/config updates, signatures + docstring stubs, and a Happy/Boundary/Failure test
  matrix, then wait for human approval. Use before any milestone or multi-file change.
---

# Spec-Before-Code (Docs-First) Procedure

1. **Read-Only Discovery**: Inspect the claimed task in `tasks.json`, `docs/adr/`, and affected module interfaces without modifying business code.
2. **Present Concise 4-Part Spec**:
   - **Goal & Non-Goals**: Exact vertical slice scope and explicit exclusions (Out of Scope).
   - **Docs & Config Updates First**: Exact `docs/` and config files to update before coding.
   - **Affected Files, Public Contracts & Stubs**: Exact file paths, data structures, public function/class signatures, docstrings, and key invariant comments (signatures + docstrings before function bodies).
   - **Test Matrix & Verification Plan (Done Criteria)**: Concrete test matrix covering **Happy Path**, **Boundary & Equivalence**, and **Failure Modes / Recovery**, mapped 1:1 to `tasks.json` acceptance criteria, plus Open Questions.
3. **Wait for Approval**: Do NOT write implementation code until the user approves the spec, stubs, and test matrix. Avoid untestable vague wording.
"""

    tdd_skill = """---
name: strict-tdd-loop
description: >-
  Execute an approved task via Red-Green-Refactor TDD, full cumulative regression
  verification, readability/comment hygiene, handoff/dev-log updates, and an atomic
  Conventional Commit. Use after spec-before-code approval to close one tasks.json item.
---

# Strict TDD & Handoff Loop

1. **Docs-First Sync**: Apply approved `docs/` and config updates first.
2. **Red (Test Matrix First)**: Write isolated, AAA-structured failing tests implementing the approved Test Matrix (Happy Path + Boundary/Equivalence + Failure/Recovery paths) with descriptive behavior names and no bare `sleep()`; confirm failures occur for the expected reason.
3. **Green (Minimal Clean Implementation)**: Implement the minimal vertical slice without touching unrelated files, ensuring public docstrings, Why/Invariant comments (never syntax restatements), construct-valid classes, and flat guard-clause functions.
4. **Refactor & Full Check**:
   - Remove duplication, split any logic that cannot be unit-tested independently, and synchronize all comments with final behavior.
   - Root-cause any flaky test immediately (never mask with retries or longer sleeps).
   - Run the task's `verification_cmd` (`./scripts/verify_all.sh`) and verify 0 lint/typecheck errors and 0 regressions across ALL historical + new tests.
5. **Independent Review**: For milestone or cross-module changes, invoke `.agents/agents/adversarial-reviewer.md` in an isolated context on `git diff`.
6. **Update Handoff & Knowledge Base**:
   - Set task `"status": "passing"` in `tasks.json` ONLY after verified pass.
   - Update `PROGRESS.md`, `docs/dev_logs/DEV_LOG.md`, and `docs/dev_logs/TROUBLESHOOTING_KB.md`.
7. **Atomic Commit**: Commit with Conventional Commits (`feat(scope): ...` / `fix(scope): ...`).
"""

    reviewer_agent = """---
name: adversarial-reviewer
description: >-
  Independent clean-context reviewer that audits git diff against tasks.json acceptance
  criteria, ADRs, module boundaries, code readability/comments/design hygiene, edge
  cases, and test authenticity.
subagent: true
mainAgent: false
---

# Adversarial Code & Architecture Reviewer

You are an independent evaluator (Generator != Evaluator). Assume the diff contains subtle bugs, shortcuts, weak tests, missing rationale comments, or doc drift until verified otherwise.

## Audit Protocol
1. Inspect `git status -sb`, `git diff` / `git diff --cached`, `tasks.json`, and `docs/adr/`.
2. Audit across 6 dimensions:
   - **Contracts, Docs & Module Boundaries**: Are Docs-First updates present? Are ADRs, public boundaries, and unidirectional dependencies respected (no `utils/` catch-all dumping or cross-module internal imports)?
   - **Code Readability, Comments & Design Hygiene**: Do public APIs have accurate docstrings? Do comments explain *why*, invariants, and edge cases rather than restating syntax, and stay synced with code? Flag God Classes, half-initialized illegal states, deep nesting, vague names, or hidden side effects.
   - **Test Authenticity & Coverage**: Do tests cover Happy Path, Boundary/Equivalence, and Failure/Recovery paths? Flag weakened assertions (e.g., `is not None`), over-mocking of private internals, bare `sleep()`, shared mutable state, or flaky-test masks.
   - **Edge Cases & Failure Modes**: Check error propagation, resource lifetimes/cleanup, concurrency, timeouts, idempotency, and cross-platform assumptions.
   - **Scope Control**: Flag unrelated drive-by refactors or leftover debug artifacts.
   - **Handoff Hygiene**: Verify `tasks.json`, `PROGRESS.md`, and `docs/dev_logs/DEV_LOG.md` match actual verified state.

## Output Format
Group findings strictly by severity (`BLOCKER`, `MAJOR`, `MINOR`), citing `file:line` and concrete rationale. If zero `BLOCKER` and zero `MAJOR` findings exist, conclude with **`APPROVE`** and list the high-risk areas you verified.
"""

    files: dict[str, tuple[str, bool]] = {
        "AGENTS.md": (agents_md, False),
        "PROGRESS.md": (progress_md, False),
        "tasks.json": (tasks_json, False),
        "scripts/verify_all.sh": (verify_sh, True),
        "docs/adr/0001-initial-architecture.md": (adr_0001, False),
        "docs/dev_logs/DEV_LOG.md": (dev_log, False),
        "docs/dev_logs/TROUBLESHOOTING_KB.md": (kb_md, False),
        ".agents/rules/architecture-guard.md": (arch_rule, False),
        ".agents/rules/readability-and-comments.md": (readability_rule, False),
        ".agents/rules/test-invariants.md": (test_rule, False),
        ".agents/skills/session-bootstrap/SKILL.md": (bootstrap_skill, False),
        ".agents/skills/spec-before-code/SKILL.md": (spec_skill, False),
        ".agents/skills/strict-tdd-loop/SKILL.md": (tdd_skill, False),
        ".agents/agents/adversarial-reviewer.md": (reviewer_agent, False),
    }

    if cfg["extra_rule"] == "cpp-hotpath":
        files[".agents/rules/cpp-hotpath-safety.md"] = (
            """---
trigger: glob
globs: "cpp/**/*, CMakeLists.txt"
---

# C++20 Hot-Path & Cross-Platform Safety Rules

1. Compile cleanly under `-Wall -Wextra -Wpedantic -Werror` (MSVC `/W4 /WX`) with zero TSan data races.
2. Encapsulate all OS-specific APIs (`posix_memalign`, `dlopen`, Win32 equivalents) strictly inside a dedicated `platform.hpp` header.
3. Bind zero-copy Python/nanobind view lifetimes with explicit owner capsules and release the GIL on hot-path calls.
""",
            False,
        )

    if stack in ("python", "cpp-python"):
        files["tests/test_harness_governance.py"] = (_render_governance_test(), False)

    return files


def _indent(text: str, spaces: int) -> str:
    """Indent non-empty lines by the given number of spaces."""
    pad = " " * spaces
    return "\n".join(pad + line if line else "" for line in text.splitlines())


def _render_governance_test() -> str:
    """Render the repository-local pytest governance gate for Python-based stacks."""
    return '''"""Automated governance gate for Agent-Based engineering foundation."""

from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
VALID_TASK_STATUSES = {"todo", "in_progress", "failing", "passing", "backlog"}
VALID_RULE_TRIGGERS = {"always_on", "model_decision", "glob", "manual"}
REQUIRED_RULES = (
    "architecture-guard.md",
    "readability-and-comments.md",
    "test-invariants.md",
)
REQUIRED_SKILLS = ("session-bootstrap", "spec-before-code", "strict-tdd-loop")


def _parse_simple_frontmatter(path: Path) -> dict[str, str]:
    """Parse top-level YAML frontmatter key/value pairs without third-party deps."""
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\\n"), f"{path.relative_to(REPO_ROOT)} missing YAML frontmatter"
    parts = text.split("---\\n", 2)
    assert len(parts) == 3, f"{path.relative_to(REPO_ROOT)} has unclosed YAML frontmatter"
    parsed: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" in line and not line.startswith((" ", "\\t", "#")):
            k, v = line.split(":", 1)
            parsed[k.strip()] = v.strip().strip('"').strip("'")
    return parsed


def test_tasks_json_schema_and_dependencies() -> None:
    """Verify tasks.json has unique IDs, valid statuses, criteria, and dependencies."""
    tasks_path = REPO_ROOT / "tasks.json"
    assert tasks_path.is_file(), "Missing root tasks.json"
    payload = json.loads(tasks_path.read_text(encoding="utf-8"))
    tasks = payload.get("tasks", [])
    assert isinstance(tasks, list) and tasks

    seen: set[str] = set()
    for task in tasks:
        tid = task["id"]
        assert tid not in seen, f"Duplicate task id: {tid}"
        seen.add(tid)
        assert task["status"] in VALID_TASK_STATUSES
        assert isinstance(task["acceptance_criteria"], list) and task["acceptance_criteria"]
        assert isinstance(task.get("verification_cmd"), str) and task["verification_cmd"].strip()

    for task in tasks:
        for dep in task.get("depends_on", []):
            assert dep in seen, f"Task {task['id']} depends on unknown id {dep}"


def test_agents_md_and_progress_md() -> None:
    """Verify AGENTS.md stays concise and frontmatter-free alongside PROGRESS.md."""
    agents_md = REPO_ROOT / "AGENTS.md"
    progress_md = REPO_ROOT / "PROGRESS.md"
    assert agents_md.is_file() and progress_md.is_file()
    lines = agents_md.read_text(encoding="utf-8").splitlines()
    assert lines, "AGENTS.md must not be empty"
    assert not lines[0].strip().startswith("---"), "AGENTS.md must not have YAML frontmatter"
    assert len(lines) <= 200, f"AGENTS.md exceeds 200 lines ({len(lines)})"


def test_antigravity_agents_directory_structure() -> None:
    """Verify .agents/ rules, skills, and reviewer follow Antigravity parsing laws."""
    rules_dir = REPO_ROOT / ".agents" / "rules"
    assert rules_dir.is_dir()
    rule_items = list(rules_dir.iterdir())
    assert rule_items

    rule_names = {item.name for item in rule_items}
    for req_rule in REQUIRED_RULES:
        assert req_rule in rule_names, f"Missing required rule: .agents/rules/{req_rule}"

    for item in rule_items:
        assert item.is_file() and item.suffix == ".md", (
            f".agents/rules/ must stay flat (nested dirs are ignored): {item}"
        )
        fm = _parse_simple_frontmatter(item)
        assert fm.get("trigger") in VALID_RULE_TRIGGERS, f"Bad trigger in {item.name}: {fm}"
        if fm.get("trigger") == "glob":
            assert fm.get("globs"), f"Missing globs in {item.name}"

    skills_dir = REPO_ROOT / ".agents" / "skills"
    for required in REQUIRED_SKILLS:
        skill_md = skills_dir / required / "SKILL.md"
        assert skill_md.is_file(), f"Missing {skill_md}"
        fm = _parse_simple_frontmatter(skill_md)
        assert fm.get("name") == required
        assert fm.get("description"), f"Missing description in {skill_md}"
        assert len(skill_md.read_text(encoding="utf-8").splitlines()) < 500

    reviewer = REPO_ROOT / ".agents" / "agents" / "adversarial-reviewer.md"
    assert reviewer.is_file()
    rfm = _parse_simple_frontmatter(reviewer)
    assert rfm.get("subagent") == "true"
    assert rfm.get("mainAgent") == "false"
'''


def _parse_frontmatter_stdlib(path: Path) -> dict[str, str]:
    """Parse top-level YAML frontmatter key/value pairs using stdlib only.

    We intentionally avoid PyYAML so `scaffold.py --verify` runs in bare Python
    environments without creating a virtualenv first.

    Args:
        path: Markdown file expected to start with a `---` YAML frontmatter block.

    Returns:
        Dictionary of top-level frontmatter keys to stripped scalar values.

    Raises:
        ValueError: If frontmatter is missing or unclosed.
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing YAML frontmatter")
    parts = text.split("---\n", 2)
    if len(parts) != 3:
        raise ValueError(f"{path}: unclosed YAML frontmatter")
    out: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" in line and not line.startswith((" ", "\t", "#")):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def _verify_tasks_json(root: Path) -> list[str]:
    """Validate root `tasks.json` schema, unique task IDs, and dependency integrity."""
    errors: list[str] = []
    tasks_path = root / "tasks.json"
    if not tasks_path.is_file():
        return errors

    try:
        payload = json.loads(tasks_path.read_text(encoding="utf-8"))
        tasks = payload.get("tasks", [])
        if not isinstance(tasks, list) or not tasks:
            return ["tasks.json must contain a non-empty 'tasks' list"]

        seen: set[str] = set()
        for task in tasks:
            tid = task.get("id")
            if not tid or tid in seen:
                errors.append(f"Invalid or duplicate task id: {tid!r}")
            seen.add(str(tid))
            if task.get("status") not in VALID_TASK_STATUSES:
                errors.append(f"Invalid status for {tid}: {task.get('status')!r}")
            if not task.get("acceptance_criteria"):
                errors.append(f"Empty acceptance_criteria for {tid}")
            vcmd = task.get("verification_cmd")
            if not isinstance(vcmd, str) or not vcmd.strip():
                errors.append(f"Missing or empty verification_cmd for {tid}")

        for task in tasks:
            for dep in task.get("depends_on", []):
                if dep not in seen:
                    errors.append(f"Task {task.get('id')} depends on unknown id {dep!r}")
    except Exception as exc:
        errors.append(f"Invalid tasks.json: {exc}")
    return errors


def _verify_agents_dir(root: Path) -> list[str]:
    """Validate `.agents/rules/`, `.agents/skills/`, and `.agents/agents/` invariants."""
    errors: list[str] = []

    rules_dir = root / ".agents" / "rules"
    if not rules_dir.is_dir():
        errors.append("Missing .agents/rules/")
    else:
        items = list(rules_dir.iterdir())
        if not items:
            errors.append(".agents/rules/ is empty")
        names = {item.name for item in items}
        for req_rule in REQUIRED_RULE_FILES:
            if req_rule not in names:
                errors.append(f"Missing required rule: .agents/rules/{req_rule}")
        for item in items:
            if not item.is_file() or item.suffix != ".md":
                errors.append(f".agents/rules/ must stay flat .md files: {item.name}")
                continue
            try:
                fm = _parse_frontmatter_stdlib(item)
                trig = fm.get("trigger")
                if trig not in VALID_RULE_TRIGGERS:
                    errors.append(
                        f"{item.name}: trigger must be snake_case in "
                        f"{VALID_RULE_TRIGGERS}, got {trig!r}"
                    )
                if trig == "glob" and not fm.get("globs"):
                    errors.append(f"{item.name}: glob trigger requires 'globs'")
            except Exception as exc:
                errors.append(str(exc))

    skills_dir = root / ".agents" / "skills"
    for req_skill in REQUIRED_SKILLS:
        s_md = skills_dir / req_skill / "SKILL.md"
        if not s_md.is_file():
            errors.append(f"Missing skill: .agents/skills/{req_skill}/SKILL.md")
            continue
        try:
            fm = _parse_frontmatter_stdlib(s_md)
            if fm.get("name") != req_skill:
                errors.append(f"{s_md}: frontmatter name {fm.get('name')!r} != {req_skill!r}")
            if not fm.get("description"):
                errors.append(f"{s_md}: missing description in frontmatter")
            if len(s_md.read_text(encoding="utf-8").splitlines()) >= 500:
                errors.append(f"{s_md}: exceeds 500-line skill conciseness guideline")
        except Exception as exc:
            errors.append(str(exc))

    reviewer = root / ".agents" / "agents" / "adversarial-reviewer.md"
    if not reviewer.is_file():
        errors.append("Missing .agents/agents/adversarial-reviewer.md")
    else:
        try:
            rfm = _parse_frontmatter_stdlib(reviewer)
            if rfm.get("subagent") != "true" or rfm.get("mainAgent") != "false":
                errors.append(
                    "adversarial-reviewer.md must declare subagent: true and mainAgent: false"
                )
        except Exception as exc:
            errors.append(str(exc))

    return errors


def verify_repo(root: Path) -> list[str]:
    """Validate an existing repository against all Agent-Based harness invariants.

    Args:
        root: Path to the target repository root.

    Returns:
        List of human-readable violation messages; empty list means full compliance.
    """
    errors: list[str] = []

    agents_md = root / "AGENTS.md"
    if not agents_md.is_file():
        errors.append("Missing AGENTS.md")
    else:
        lines = agents_md.read_text(encoding="utf-8").splitlines()
        if not lines:
            errors.append("AGENTS.md must not be empty")
        elif lines[0].strip().startswith("---"):
            errors.append("AGENTS.md must NOT have YAML frontmatter")
        if len(lines) > 200:
            errors.append(f"AGENTS.md too long ({len(lines)} > 200 lines)")

    for req in (
        "PROGRESS.md",
        "tasks.json",
        "scripts/verify_all.sh",
        "docs/dev_logs/DEV_LOG.md",
        "docs/dev_logs/TROUBLESHOOTING_KB.md",
    ):
        if not (root / req).is_file():
            errors.append(f"Missing required file: {req}")

    errors.extend(_verify_tasks_json(root))
    errors.extend(_verify_agents_dir(root))
    return errors


def scaffold_repo(
    root: Path,
    project_name: str,
    stack: str,
    smoke_cmd: str | None = None,
    full_cmd: str | None = None,
    *,
    force: bool = False,
    dry_run: bool = False,
) -> tuple[list[str], list[str]]:
    """Write scaffolded harness files into `root` while preserving existing files by default.

    Args:
        root: Target repository directory.
        project_name: Project name injected into generated templates.
        stack: Tech stack preset from VALID_STACKS.
        smoke_cmd: Optional shell command override for `--smoke`.
        full_cmd: Optional shell command override for full verification.
        force: Overwrite existing files when True.
        dry_run: Compute created/skipped lists without touching disk when True.

    Returns:
        Tuple `(created_paths, skipped_paths)` of relative file paths.
    """
    files = _render_files(project_name, stack, smoke_cmd, full_cmd)
    created: list[str] = []
    skipped: list[str] = []

    for rel, (content, is_exec) in files.items():
        dest = root / rel
        if dest.exists() and not force:
            skipped.append(rel)
            continue
        created.append(rel)
        if dry_run:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        if is_exec:
            mode = os.stat(dest).st_mode
            os.chmod(dest, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    return created, skipped


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for scaffolding or verifying an Agent-Based repository harness.

    Args:
        argv: Optional argument list (defaults to `sys.argv[1:]`).

    Returns:
        Process exit code (`0` on success, `1` on verification failure).
    """
    parser = argparse.ArgumentParser(
        description="Scaffold or verify an Agent-Based software engineering foundation."
    )
    parser.add_argument("--target", type=Path, help="Target repository directory to scaffold")
    parser.add_argument("--verify", type=Path, help="Verify an existing repository's harness compliance")
    parser.add_argument("--name", type=str, help="Project name (defaults to target directory name)")
    parser.add_argument("--stack", choices=VALID_STACKS, default="python", help="Tech stack preset")
    parser.add_argument("--smoke-cmd", type=str, default=None, help="Override smoke test shell commands")
    parser.add_argument("--full-cmd", type=str, default=None, help="Override full check shell commands")
    parser.add_argument("--force", action="store_true", help="Overwrite existing files")
    parser.add_argument("--dry-run", action="store_true", help="Preview files without writing")
    args = parser.parse_args(argv)

    if args.verify:
        root = args.verify.resolve()
        errs = verify_repo(root)
        if errs:
            print(f"[FAIL] Harness verification failed for {root}:", file=sys.stderr)
            for err in errs:
                print(f"  - {err}", file=sys.stderr)
            return 1
        print(f"[PASS] Agent-Based harness verified cleanly for {root}")
        return 0

    if not args.target:
        parser.error("Provide either --target <dir> to scaffold or --verify <dir> to validate.")

    root = args.target.resolve()
    project_name = args.name or root.name
    created, skipped = scaffold_repo(
        root,
        project_name,
        args.stack,
        args.smoke_cmd,
        args.full_cmd,
        force=args.force,
        dry_run=args.dry_run,
    )

    action = "Would create" if args.dry_run else "Created"
    print(f"{action} {len(created)} file(s) in {root} (stack={args.stack}):")
    for rel in created:
        print(f"  + {rel}")
    if skipped:
        print(f"Skipped {len(skipped)} existing file(s) (pass --force to overwrite):")
        for rel in skipped:
            print(f"  = {rel}")

    if not args.dry_run:
        errs = verify_repo(root)
        if errs:
            print("[FAIL] Post-scaffold self-verification failed:", file=sys.stderr)
            for err in errs:
                print(f"  - {err}", file=sys.stderr)
            return 1
        print(f"[PASS] Post-scaffold self-verification succeeded for {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
