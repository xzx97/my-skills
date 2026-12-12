"""Offline unit tests for `sync-my-skills/scripts/sync_skills.py`.

Uses temporary local bare Git repositories so all clone, fast-forward pull, adopt,
autostash, rebase, push, and pre-push audit flows run deterministically with zero
network access and zero shared global state.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

import sync_skills  # noqa: E402


def _git(args: list[str], cwd: Path) -> str:
    """Run git in `cwd` with deterministic test author identity."""
    res = subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _create_bare_origin_with_seed_skill(tmp_dir: Path) -> Path:
    """Create a local bare origin repo containing one initial `demo-skill`."""
    bare = tmp_dir / "origin.git"
    bare.mkdir()
    _git(["init", "--bare", "-b", "main"], cwd=bare)

    seed = tmp_dir / "seed"
    seed.mkdir()
    _git(["init", "-b", "main"], cwd=seed)
    skill_dir = seed / "demo-skill"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        "---\nname: demo-skill\ndescription: Demo\n---\n# Demo\n",
        encoding="utf-8",
    )
    _git(["add", "-A"], cwd=seed)
    _git(["commit", "-m", "chore: initial demo skill"], cwd=seed)
    _git(["remote", "add", "origin", str(bare)], cwd=seed)
    _git(["push", "-u", "origin", "main"], cwd=seed)
    return bare


class TestSyncPullAndAdopt(unittest.TestCase):
    """Verify clone, fast-forward pull, dirty protection, fallback, and --adopt."""

    def test_fresh_pull_clones_and_subsequent_pull_fast_forwards(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = _create_bare_origin_with_seed_skill(root)
            local_skills = root / "local-skills"
            cfg = sync_skills.SyncConfig(
                skills_dir=local_skills,
                repo_url=str(bare),
                https_fallback_url=None,
            )

            # 1. Fresh clone
            msg1 = sync_skills.sync_pull(cfg)
            self.assertIn("Cloned 1 skill(s)", msg1)
            self.assertTrue((local_skills / "demo-skill" / "SKILL.md").is_file())

            # 2. Idempotent pull when already up to date
            msg2 = sync_skills.sync_pull(cfg)
            self.assertIn("Already up to date", msg2)

            # 3. Remote gets a new skill -> pull fast-forwards cleanly
            peer = root / "peer"
            _git(["clone", str(bare), str(peer)], cwd=root)
            (peer / "new-skill").mkdir()
            (peer / "new-skill" / "SKILL.md").write_text(
                "---\nname: new-skill\ndescription: New\n---\n", encoding="utf-8"
            )
            _git(["add", "-A"], cwd=peer)
            _git(["commit", "-m", "feat: add new-skill"], cwd=peer)
            _git(["push", "origin", "main"], cwd=peer)

            msg3 = sync_skills.sync_pull(cfg)
            self.assertIn("Updated", msg3)
            self.assertIn("new-skill", msg3)
            self.assertTrue((local_skills / "new-skill" / "SKILL.md").is_file())

    def test_pull_falls_back_to_https_url_when_primary_clone_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = _create_bare_origin_with_seed_skill(root)
            local_skills = root / "fallback-skills"
            cfg = sync_skills.SyncConfig(
                skills_dir=local_skills,
                repo_url=str(root / "nonexistent-ssh-target.git"),
                https_fallback_url=str(bare),
            )
            msg = sync_skills.sync_pull(cfg)
            self.assertIn("Cloned 1 skill(s)", msg)

    def test_dirty_pull_blocks_by_default_and_succeeds_with_autostash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = _create_bare_origin_with_seed_skill(root)
            local_skills = root / "dirty-skills"
            cfg = sync_skills.SyncConfig(
                skills_dir=local_skills, repo_url=str(bare), https_fallback_url=None
            )
            sync_skills.sync_pull(cfg)

            # Introduce an uncommitted local modification.
            readme = local_skills / "demo-skill" / "SKILL.md"
            readme.write_text(readme.read_text(encoding="utf-8") + "\nLocal edit\n", encoding="utf-8")

            with self.assertRaises(sync_skills.SyncError) as ctx:
                sync_skills.sync_pull(cfg, autostash=False)
            self.assertIn("dirty", str(ctx.exception))

            msg = sync_skills.sync_pull(cfg, autostash=True)
            self.assertIn("demo-skill", msg)
            self.assertIn("Local edit", readme.read_text(encoding="utf-8"))

    def test_adopt_backs_up_unmanaged_directory_before_attaching_git(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = _create_bare_origin_with_seed_skill(root)
            local_skills = root / "unmanaged-skills"
            local_skills.mkdir()
            (local_skills / "local-only.txt").write_text("precious", encoding="utf-8")

            cfg = sync_skills.SyncConfig(
                skills_dir=local_skills, repo_url=str(bare), https_fallback_url=None
            )
            with self.assertRaises(sync_skills.SyncError) as ctx:
                sync_skills.sync_pull(cfg, adopt=False)
            self.assertIn("--adopt", str(ctx.exception))

            msg = sync_skills.sync_pull(cfg, adopt=True)
            self.assertIn("Adopted", msg)
            backups = list(root.glob("unmanaged-skills.backup-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(
                (backups[0] / "local-only.txt").read_text(encoding="utf-8"),
                "precious",
            )
            self.assertTrue((local_skills / ".git").is_dir())
            self.assertTrue((local_skills / "demo-skill" / "SKILL.md").is_file())


class TestSyncPushAndAudits(unittest.TestCase):
    """Verify pre-push hygiene audits, dry-run, commit/push, and cron formatting."""

    def test_push_blocks_nested_git_secrets_and_hardcoded_home_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = _create_bare_origin_with_seed_skill(root)
            local_skills = root / "audit-skills"
            cfg = sync_skills.SyncConfig(
                skills_dir=local_skills, repo_url=str(bare), https_fallback_url=None
            )
            sync_skills.sync_pull(cfg)

            bad_skill = local_skills / "bad-skill"
            bad_skill.mkdir()
            (bad_skill / ".git").mkdir()
            fake_token = "ghp_" + "a" * 24
            (bad_skill / "SKILL.md").write_text(
                "---\nname: bad-skill\ndescription: bad\n---\n"
                f"Run /home/alice/secret.py with {fake_token}\n",
                encoding="utf-8",
            )

            issues = sync_skills.audit_skills_tree(local_skills)
            self.assertTrue(any("Nested .git" in i for i in issues))
            self.assertTrue(any("Potential secret" in i for i in issues))
            self.assertTrue(any("Hardcoded machine-local path" in i for i in issues))

            with self.assertRaises(sync_skills.SyncError):
                sync_skills.sync_push(cfg)

    def test_push_dry_run_and_real_push_updates_origin(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bare = _create_bare_origin_with_seed_skill(root)
            local_skills = root / "push-skills"
            cfg = sync_skills.SyncConfig(
                skills_dir=local_skills, repo_url=str(bare), https_fallback_url=None
            )
            sync_skills.sync_pull(cfg)
            _git(["config", "user.name", "Test"], cwd=local_skills)
            _git(["config", "user.email", "test@example.com"], cwd=local_skills)

            added = local_skills / "cool-skill"
            added.mkdir()
            (added / "SKILL.md").write_text(
                "---\nname: cool-skill\ndescription: Cool\n---\n# Cool\n",
                encoding="utf-8",
            )

            dry = sync_skills.sync_push(cfg, dry_run=True)
            self.assertIn("[dry-run]", dry)
            self.assertIn("cool-skill", dry)

            pushed = sync_skills.sync_push(cfg)
            self.assertIn("pushed to origin/main", pushed)

            status = sync_skills.sync_status(cfg)
            self.assertIn("ahead=0, behind=0", status)
            self.assertIn("cool-skill", status)

    def test_render_cron_entry_contains_marker_and_log_path(self) -> None:
        cfg = sync_skills.SyncConfig(skills_dir=Path("/tmp/skills-test"))
        entry = sync_skills.render_cron_entry(cfg, "*/30 * * * *", Path("/tmp/sync_skills.py"))
        self.assertTrue(entry.startswith("*/30 * * * * "))
        self.assertIn(sync_skills.CRON_MARKER, entry)
        self.assertIn(".sync.log", entry)

    def test_sync_skill_md_is_portable(self) -> None:
        skill_md = SKILL_ROOT / "SKILL.md"
        text = skill_md.read_text(encoding="utf-8")
        self.assertIn("name: sync-my-skills", text)
        self.assertNotIn("/home/", text)
        self.assertNotIn("/Users/", text)
        self.assertLess(len(text.splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
