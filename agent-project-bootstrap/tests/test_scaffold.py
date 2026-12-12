"""Self-test suite for `scripts/scaffold.py` and the `agent-project-bootstrap` skill.

Covers:
  - Happy paths across all 4 stack presets (`python`, `cpp-python`, `typescript`, `generic`)
  - Boundary & incremental behavior (`--dry-run`, preserving existing files, `--force`,
    incremental upgrade adding new rules, custom `--smoke-cmd` / `--full-cmd`)
  - Failure-mode verification (Antigravity parsing pitfalls: nested rule dirs, camelCase
    triggers, missing required rules, YAML frontmatter in AGENTS.md, >200-line AGENTS.md,
    malformed/dangling tasks.json, invalid reviewer frontmatter)
  - Skill package hygiene (portable `SKILL.md` without hardcoded machine-local user paths)
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

import scaffold  # noqa: E402


class TestScaffoldHappyPaths(unittest.TestCase):
    """Verify scaffolding and self-verification succeed cleanly for every stack preset."""

    def test_scaffold_all_stacks_pass_verify_and_contain_required_artifacts(self) -> None:
        for stack in scaffold.VALID_STACKS:
            with self.subTest(stack=stack), tempfile.TemporaryDirectory() as tmp:
                repo = Path(tmp) / f"demo-{stack}"
                exit_code = scaffold.main(["--target", str(repo), "--stack", stack])
                self.assertEqual(exit_code, 0)
                self.assertEqual(scaffold.verify_repo(repo), [])

                # Executable bit must be set on scripts/verify_all.sh for POSIX shells.
                verify_sh = repo / "scripts" / "verify_all.sh"
                self.assertTrue(verify_sh.is_file())
                self.assertTrue(os.stat(verify_sh).st_mode & stat.S_IXUSR)

                # All 3 core rules must exist flat inside .agents/rules/.
                for req_rule in scaffold.REQUIRED_RULE_FILES:
                    self.assertTrue((repo / ".agents" / "rules" / req_rule).is_file())

                # Stack-specific artifacts match preset expectations.
                has_cpp_rule = (repo / ".agents" / "rules" / "cpp-hotpath-safety.md").is_file()
                self.assertEqual(has_cpp_rule, stack == "cpp-python")

                has_gov_test = (repo / "tests" / "test_harness_governance.py").is_file()
                self.assertEqual(has_gov_test, stack in ("python", "cpp-python"))

    def test_generated_governance_test_executes_cleanly_with_pytest_or_direct_calls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "py-gov-check"
            self.assertEqual(scaffold.main(["--target", str(repo), "--stack", "python"]), 0)

            # Import and run every test_* function in the generated governance file
            # so this test works even in stdlib-only environments without pytest installed.
            gov_file = repo / "tests" / "test_harness_governance.py"
            namespace: dict[str, object] = {"__file__": str(gov_file)}
            exec(compile(gov_file.read_text(encoding="utf-8"), str(gov_file), "exec"), namespace)
            test_funcs = [v for k, v in namespace.items() if k.startswith("test_") and callable(v)]
            self.assertGreaterEqual(len(test_funcs), 3)
            for fn in test_funcs:
                fn()


class TestScaffoldBoundariesAndModes(unittest.TestCase):
    """Verify dry-run, idempotent preservation, incremental upgrades, and command overrides."""

    def test_dry_run_creates_no_files_on_disk(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "dry-run-repo"
            exit_code = scaffold.main(["--target", str(repo), "--dry-run"])
            self.assertEqual(exit_code, 0)
            self.assertFalse(repo.exists())

    def test_existing_files_are_preserved_without_force_and_new_rules_added_incrementally(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "upgrade-repo"
            self.assertEqual(scaffold.main(["--target", str(repo), "--stack", "python"]), 0)

            # Simulate a pre-upgrade repo: customized AGENTS.md and missing readability rule.
            agents_md = repo / "AGENTS.md"
            custom_marker = "# Custom Team Constitution\n\nKeep this untouched.\n"
            agents_md.write_text(custom_marker, encoding="utf-8")
            readability_rule = repo / ".agents" / "rules" / "readability-and-comments.md"
            readability_rule.unlink()

            # Incremental run without --force should restore the missing rule without clobbering AGENTS.md.
            created, skipped = scaffold.scaffold_repo(repo, "upgrade-repo", "python", force=False)
            self.assertIn(".agents/rules/readability-and-comments.md", created)
            self.assertIn("AGENTS.md", skipped)
            self.assertEqual(agents_md.read_text(encoding="utf-8"), custom_marker)
            self.assertTrue(readability_rule.is_file())
            self.assertEqual(scaffold.verify_repo(repo), [])

            # Re-running with --force overwrites AGENTS.md with the standard template.
            created_force, skipped_force = scaffold.scaffold_repo(
                repo, "upgrade-repo", "python", force=True
            )
            self.assertEqual(skipped_force, [])
            self.assertIn("AGENTS.md", created_force)
            self.assertIn("upgrade-repo Engineering Constitution", agents_md.read_text(encoding="utf-8"))

    def test_custom_smoke_and_full_commands_are_wired_into_verify_all_sh(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "custom-cmds"
            exit_code = scaffold.main(
                [
                    "--target",
                    str(repo),
                    "--stack",
                    "generic",
                    "--smoke-cmd",
                    "echo custom-smoke-ok",
                    "--full-cmd",
                    "echo custom-full-ok",
                ]
            )
            self.assertEqual(exit_code, 0)

            verify_sh = repo / "scripts" / "verify_all.sh"
            smoke_res = subprocess.run(
                [str(verify_sh), "--smoke"], capture_output=True, text=True, check=False
            )
            self.assertEqual(smoke_res.returncode, 0)
            self.assertIn("custom-smoke-ok", smoke_res.stdout)

            full_res = subprocess.run(
                [str(verify_sh)], capture_output=True, text=True, check=False
            )
            self.assertEqual(full_res.returncode, 0)
            self.assertIn("custom-full-ok", full_res.stdout)

            bad_arg = subprocess.run(
                [str(verify_sh), "--unknown-flag"], capture_output=True, text=True, check=False
            )
            self.assertEqual(bad_arg.returncode, 2)


class TestVerifyFailureModes(unittest.TestCase):
    """Verify `--verify` catches every Antigravity parsing and governance violation."""

    def _make_valid_repo(self, tmp: str) -> Path:
        repo = Path(tmp) / "repo"
        self.assertEqual(scaffold.main(["--target", str(repo), "--stack", "python"]), 0)
        return repo

    def test_verify_rejects_agents_md_with_frontmatter_or_over_200_lines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._make_valid_repo(tmp)
            agents_md = repo / "AGENTS.md"
            agents_md.write_text("---\ntrigger: always_on\n---\n# Bad\n", encoding="utf-8")
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("frontmatter" in e for e in errs))

            agents_md.write_text("\n".join(f"line {i}" for i in range(205)), encoding="utf-8")
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("too long" in e for e in errs))

    def test_verify_rejects_nested_rule_dir_and_camelcase_trigger(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._make_valid_repo(tmp)
            nested = repo / ".agents" / "rules" / "nested"
            nested.mkdir()
            (nested / "ignored.md").write_text("---\ntrigger: always_on\n---\n", encoding="utf-8")
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("flat" in e for e in errs))

            nested.joinpath("ignored.md").unlink()
            nested.rmdir()

            bad_rule = repo / ".agents" / "rules" / "bad-case.md"
            bad_rule.write_text("---\ntrigger: alwaysOn\n---\n# Bad\n", encoding="utf-8")
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("snake_case" in e for e in errs))

    def test_verify_rejects_missing_readability_rule_and_glob_without_globs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._make_valid_repo(tmp)
            readability = repo / ".agents" / "rules" / "readability-and-comments.md"
            readability.unlink()
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("readability-and-comments.md" in e for e in errs))

            readability.write_text("---\ntrigger: glob\n---\n# Missing globs\n", encoding="utf-8")
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("requires 'globs'" in e for e in errs))

    def test_verify_rejects_invalid_tasks_json_and_reviewer_flags(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = self._make_valid_repo(tmp)
            tasks_path = repo / "tasks.json"
            payload = json.loads(tasks_path.read_text(encoding="utf-8"))
            payload["tasks"][0]["depends_on"] = ["T-999"]
            tasks_path.write_text(json.dumps(payload), encoding="utf-8")
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("unknown id 'T-999'" in e for e in errs))

            reviewer = repo / ".agents" / "agents" / "adversarial-reviewer.md"
            reviewer.write_text(
                "---\nname: adversarial-reviewer\nsubagent: true\nmainAgent: true\n---\n",
                encoding="utf-8",
            )
            errs = scaffold.verify_repo(repo)
            self.assertTrue(any("mainAgent: false" in e for e in errs))

    def test_verify_cli_returns_nonzero_on_failure(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_dir = Path(tmp) / "empty"
            empty_dir.mkdir()
            self.assertEqual(scaffold.main(["--verify", str(empty_dir)]), 1)


class TestSkillPackagePortability(unittest.TestCase):
    """Ensure the publishable GitHub skill contains no hardcoded local user paths."""

    def test_skill_md_has_valid_frontmatter_and_no_hardcoded_home_paths(self) -> None:
        skill_md = SKILL_ROOT / "SKILL.md"
        self.assertTrue(skill_md.is_file())
        fm = scaffold._parse_frontmatter_stdlib(skill_md)
        self.assertEqual(fm.get("name"), "agent-project-bootstrap")
        self.assertTrue(fm.get("description"))

        content = skill_md.read_text(encoding="utf-8")
        self.assertNotIn("/home/", content, "SKILL.md must not hardcode machine-local /home/ paths")
        self.assertNotIn("/Users/", content, "SKILL.md must not hardcode machine-local /Users/ paths")
        self.assertLess(len(content.splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
