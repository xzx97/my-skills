#!/usr/bin/env python3
"""Safe, zero-dependency synchronization engine for Antigravity global skills.

Synchronizes `~/.gemini/config/skills` with a backing Git repository (default:
`git@github.com:xzx97/my-skills.git`) across local workstations and remote SSH
containers.

Design invariants:
  - Never silently overwrite uncommitted local edits (`pull` uses `--ff-only` unless
    `--autostash` is explicitly requested).
  - Never commit nested `.git` directories, obvious secrets, or machine-local home
    paths inside `SKILL.md` files during `push`.
  - Zero third-party dependencies (Python 3.10+ stdlib only) so it runs in minimal
    containers and cron jobs without a virtualenv.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_SSH_REPO = "git@github.com:xzx97/my-skills.git"
DEFAULT_HTTPS_REPO = "https://github.com/xzx97/my-skills.git"
DEFAULT_BRANCH = "main"
DEFAULT_SKILLS_DIR = Path.home() / ".gemini" / "config" / "skills"
CRON_MARKER = "# antigravity-sync-my-skills"

# Patterns caught before `push` to prevent accidental credential leaks.
SECRET_PATTERNS = (
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
)
LOCAL_HOME_PATTERN = re.compile(r"(?:/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/)")


@dataclasses.dataclass(frozen=True)
class SyncConfig:
    """Validated immutable configuration for a sync operation.

    Attributes:
        skills_dir: Target Antigravity skills directory (usually `~/.gemini/config/skills`).
        repo_url: Primary Git remote URL (SSH or local path for tests).
        https_fallback_url: Optional HTTPS fallback URL used when SSH clone fails.
        branch: Git branch name to track.
    """

    skills_dir: Path
    repo_url: str = DEFAULT_SSH_REPO
    https_fallback_url: str | None = DEFAULT_HTTPS_REPO
    branch: str = DEFAULT_BRANCH

    def __post_init__(self) -> None:
        if not self.repo_url.strip():
            raise ValueError("repo_url must not be empty")
        if not self.branch.strip():
            raise ValueError("branch must not be empty")


class SyncError(RuntimeError):
    """Raised when a sync invariant or Git operation fails safely."""


def _run(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    check: bool = True,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run a subprocess command capturing stdout/stderr as UTF-8 text."""
    result = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise SyncError(f"Command failed ({result.returncode}): {' '.join(cmd)}\n{detail}")
    return result


def _is_git_repo(path: Path) -> bool:
    """Return True if `path` is the root of a Git working tree."""
    return (path / ".git").exists()


def _dirty_lines(repo_dir: Path) -> list[str]:
    """Return `git status --porcelain` lines indicating uncommitted local changes."""
    res = _run(["git", "status", "--porcelain"], cwd=repo_dir)
    return [line for line in res.stdout.splitlines() if line.strip()]


def _list_installed_skills(skills_dir: Path) -> list[str]:
    """Return sorted names of valid skill subdirectories containing `SKILL.md`."""
    if not skills_dir.is_dir():
        return []
    return sorted(
        p.name for p in skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
    )


def audit_skills_tree(skills_dir: Path, *, allow_local_paths: bool = False) -> list[str]:
    """Audit `skills_dir` before pushing to catch nested `.git`, secrets, or host paths.

    Args:
        skills_dir: Root skills repository directory.
        allow_local_paths: Skip `/home/<user>/` and `/Users/<user>/` checks in `SKILL.md`.

    Returns:
        List of human-readable violation strings; empty list means clean.
    """
    issues: list[str] = []
    if not skills_dir.is_dir():
        return [f"Skills directory does not exist: {skills_dir}"]

    for path in sorted(skills_dir.rglob("*")):
        rel_parts = path.relative_to(skills_dir).parts
        if rel_parts and rel_parts[0] == ".git":
            continue
        if path.name == ".git":
            issues.append(f"Nested .git found (would create broken submodule): {path.relative_to(skills_dir)}")
            continue
        if not path.is_file():
            continue
        # Skip binary files by decoding strictly as UTF-8 only for small text files.
        if path.stat().st_size > 2 * 1024 * 1024:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        rel = path.relative_to(skills_dir)
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                issues.append(f"Potential secret matched `{pattern.pattern}` in {rel}")
        if not allow_local_paths and path.name == "SKILL.md":
            match = LOCAL_HOME_PATTERN.search(text)
            if match:
                issues.append(
                    f"Hardcoded machine-local path {match.group(0)!r} in {rel} "
                    "(use $HOME or relative paths, or pass --allow-local-paths)"
                )

    return issues


def sync_pull(
    cfg: SyncConfig,
    *,
    adopt: bool = False,
    autostash: bool = False,
) -> str:
    """Pull cloud updates from `cfg.repo_url` into `cfg.skills_dir`.

    Handles three states cleanly:
      1. Missing directory -> fresh `git clone` (with optional HTTPS fallback on SSH failure).
      2. Existing non-Git directory -> refuses unless `adopt=True`, which backs up any
         conflicting files before attaching to `origin/<branch>`.
      3. Existing Git repo -> safe fast-forward pull (or `--rebase --autostash` when requested).

    Returns:
        Concise human-readable summary of the sync result.

    Raises:
        SyncError: If local dirty state, adopt precondition, or Git command fails.
    """
    target = cfg.skills_dir

    # Case 1: Fresh environment — clone directly.
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        clone_res = _run(
            ["git", "clone", "-b", cfg.branch, cfg.repo_url, str(target)],
            check=False,
        )
        if clone_res.returncode != 0:
            if cfg.https_fallback_url and cfg.https_fallback_url != cfg.repo_url:
                _run(["git", "clone", "-b", cfg.branch, cfg.https_fallback_url, str(target)])
            else:
                detail = (clone_res.stderr or clone_res.stdout).strip()
                raise SyncError(f"git clone failed: {detail}")
        skills = _list_installed_skills(target)
        return f"Cloned {len(skills)} skill(s) into {target}: {', '.join(skills)}"

    # Case 2: Existing directory that is not yet a Git repository.
    if not _is_git_repo(target):
        existing_items = [p.name for p in target.iterdir()]
        if not adopt:
            raise SyncError(
                f"{target} exists ({len(existing_items)} item(s)) but is not a Git repository. "
                "Re-run with --adopt to safely back up local files and connect it to the cloud repo."
            )
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        backup_dir = target.parent / f"{target.name}.backup-{stamp}"
        shutil.copytree(target, backup_dir)
        try:
            _run(["git", "init", "-b", cfg.branch], cwd=target)
            _run(["git", "remote", "add", "origin", cfg.repo_url], cwd=target)
            fetch_res = _run(["git", "fetch", "origin", cfg.branch], cwd=target, check=False)
            if fetch_res.returncode != 0:
                if cfg.https_fallback_url and cfg.https_fallback_url != cfg.repo_url:
                    _run(["git", "remote", "set-url", "origin", cfg.https_fallback_url], cwd=target)
                    _run(["git", "fetch", "origin", cfg.branch], cwd=target)
                else:
                    detail = (fetch_res.stderr or fetch_res.stdout).strip()
                    raise SyncError(f"git fetch failed during --adopt: {detail}")
            # Checkout remote branch cleanly while keeping the full pre-adopt backup intact.
            _run(["git", "checkout", "-f", "-B", cfg.branch, f"origin/{cfg.branch}"], cwd=target)
            _run(["git", "branch", "--set-upstream-to", f"origin/{cfg.branch}", cfg.branch], cwd=target)
        except Exception:
            raise
        skills = _list_installed_skills(target)
        return (
            f"Adopted {target} (backup saved at {backup_dir}); "
            f"synced {len(skills)} skill(s): {', '.join(skills)}"
        )

    # Case 3: Existing Git repository — inspect dirtiness before pulling.
    dirty = _dirty_lines(target)
    if dirty and not autostash:
        preview = "\n  ".join(dirty[:10])
        raise SyncError(
            f"Refusing to pull into dirty skills directory {target}:\n  {preview}\n"
            "Commit/push local changes first (`push`), or re-run with `--autostash`."
        )

    before_sha = _run(["git", "rev-parse", "--short", "HEAD"], cwd=target).stdout.strip()
    _run(["git", "fetch", "origin", cfg.branch], cwd=target)
    if autostash:
        _run(["git", "pull", "--rebase", "--autostash", "origin", cfg.branch], cwd=target)
    else:
        _run(["git", "pull", "--ff-only", "origin", cfg.branch], cwd=target)
    after_sha = _run(["git", "rev-parse", "--short", "HEAD"], cwd=target).stdout.strip()
    skills = _list_installed_skills(target)

    if before_sha == after_sha:
        return f"Already up to date at {after_sha} ({len(skills)} skill(s): {', '.join(skills)})"
    return f"Updated {target} {before_sha} -> {after_sha} ({len(skills)} skill(s): {', '.join(skills)})"


def sync_push(
    cfg: SyncConfig,
    *,
    message: str | None = None,
    allow_local_paths: bool = False,
    dry_run: bool = False,
) -> str:
    """Audit, commit, and push local skill additions or updates to `origin/<branch>`.

    Args:
        cfg: Sync configuration.
        message: Optional custom commit message; auto-generated from touched skill dirs if omitted.
        allow_local_paths: Bypass machine-local path audit when explicitly desired.
        dry_run: Run audit and report what would be committed without modifying Git state.

    Returns:
        Concise human-readable summary of the push result.
    """
    target = cfg.skills_dir
    if not _is_git_repo(target):
        raise SyncError(f"{target} is not a Git repository; run `pull` (or `pull --adopt`) first.")

    issues = audit_skills_tree(target, allow_local_paths=allow_local_paths)
    if issues:
        formatted = "\n  - ".join(issues)
        raise SyncError(f"Pre-push hygiene audit failed:\n  - {formatted}")

    dirty = _dirty_lines(target)
    if not dirty:
        # Check if local branch has unpushed commits even when working tree is clean.
        _run(["git", "fetch", "origin", cfg.branch], cwd=target)
        ahead_str = _run(
            ["git", "rev-list", "--count", f"origin/{cfg.branch}..HEAD"], cwd=target
        ).stdout.strip()
        ahead = int(ahead_str or "0")
        if ahead == 0:
            return f"Nothing to push: {target} is clean and up to date with origin/{cfg.branch}."
        if dry_run:
            return f"[dry-run] Would push {ahead} existing commit(s) to origin/{cfg.branch}."
        _run(["git", "push", "origin", cfg.branch], cwd=target)
        return f"Pushed {ahead} existing commit(s) to origin/{cfg.branch}."

    # Infer touched top-level skill names for a meaningful default commit message.
    touched_skills = sorted(
        {
            line[3:].strip().strip('"').split("/", 1)[0]
            for line in dirty
            if len(line) > 3
        }
    )
    commit_msg = message or f"feat(skills): sync {', '.join(touched_skills)}"

    if dry_run:
        return (
            f"[dry-run] Audit passed. Would commit {len(dirty)} change(s) "
            f"with message {commit_msg!r} and push to origin/{cfg.branch}."
        )

    _run(["git", "add", "-A"], cwd=target)
    _run(["git", "commit", "-m", commit_msg], cwd=target)
    # Rebase onto remote if cloud moved forward concurrently.
    _run(["git", "fetch", "origin", cfg.branch], cwd=target)
    _run(["git", "pull", "--rebase", "origin", cfg.branch], cwd=target)
    _run(["git", "push", "origin", cfg.branch], cwd=target)
    sha = _run(["git", "rev-parse", "--short", "HEAD"], cwd=target).stdout.strip()
    return f"Committed {sha} ({commit_msg}) and pushed to origin/{cfg.branch}."


def sync_status(cfg: SyncConfig) -> str:
    """Inspect local skills directory state relative to cloud `origin/<branch>`."""
    target = cfg.skills_dir
    if not target.exists():
        return f"Not installed: {target} does not exist (run `pull` to clone {cfg.repo_url})."
    skills = _list_installed_skills(target)
    if not _is_git_repo(target):
        return (
            f"Unmanaged directory: {target} has {len(skills)} skill(s) "
            f"({', '.join(skills)}) but no .git metadata (run `pull --adopt`)."
        )

    dirty = _dirty_lines(target)
    sha = _run(["git", "rev-parse", "--short", "HEAD"], cwd=target).stdout.strip()
    fetch_res = _run(["git", "fetch", "origin", cfg.branch], cwd=target, check=False)
    sync_note = "offline (could not fetch origin)"
    if fetch_res.returncode == 0:
        counts = _run(
            ["git", "rev-list", "--left-right", "--count", f"HEAD...origin/{cfg.branch}"],
            cwd=target,
        ).stdout.strip()
        ahead, behind = (int(x) for x in counts.split())
        sync_note = f"ahead={ahead}, behind={behind} vs origin/{cfg.branch}"

    return (
        f"Skills dir: {target}\n"
        f"HEAD: {sha} ({sync_note})\n"
        f"Dirty entries: {len(dirty)}\n"
        f"Installed skills ({len(skills)}): {', '.join(skills)}"
    )


def sync_remote_ssh(
    cfg: SyncConfig,
    ssh_host: str,
    remote_skills_dir: str = "$HOME/.gemini/config/skills",
) -> str:
    """Sync local tracked skills to a remote SSH host/container.

    Uses `git archive HEAD` piped over SSH so remote containers without GitHub SSH keys
    or outbound Git access still receive an exact, clean snapshot of all tracked skills.
    """
    target = cfg.skills_dir
    if not _is_git_repo(target):
        raise SyncError(f"Local {target} must be a Git repository to sync over SSH.")

    # Ensure remote directory exists and unpack tracked files cleanly.
    archive = subprocess.Popen(
        ["git", "archive", "--format=tar", "HEAD"],
        cwd=str(target),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    remote_cmd = (
        f'mkdir -p "{remote_skills_dir}" && '
        f'tar -xf - -C "{remote_skills_dir}" && '
        f'find "{remote_skills_dir}" -maxdepth 2 -name SKILL.md | sort'
    )
    ssh_proc = subprocess.Popen(
        ["ssh", ssh_host, remote_cmd],
        stdin=archive.stdout,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert archive.stdout is not None
    archive.stdout.close()
    stdout, stderr = ssh_proc.communicate()
    _, arch_err = archive.communicate()

    if archive.returncode != 0:
        raise SyncError(f"git archive failed: {arch_err.decode('utf-8', errors='replace').strip()}")
    if ssh_proc.returncode != 0:
        raise SyncError(f"Remote SSH sync to {ssh_host} failed: {stderr.strip()}")

    installed = [Path(line).parent.name for line in stdout.splitlines() if line.strip()]
    return f"Synced {len(installed)} skill(s) to {ssh_host}:{remote_skills_dir}: {', '.join(installed)}"


def render_cron_entry(cfg: SyncConfig, schedule: str, script_path: Path) -> str:
    """Build the tagged user-crontab line for unattended periodic pull."""
    log_path = cfg.skills_dir / ".sync.log"
    return (
        f'{schedule} /usr/bin/env python3 "{script_path}" pull '
        f'--dir "{cfg.skills_dir}" --repo "{cfg.repo_url}" --branch "{cfg.branch}" '
        f'>> "{log_path}" 2>&1 {CRON_MARKER}'
    )


def update_crontab(
    cfg: SyncConfig,
    *,
    install_schedule: str | None = None,
    remove: bool = False,
    script_path: Path | None = None,
) -> str:
    """Idempotently install or remove the unattended auto-sync entry in user crontab."""
    existing_res = _run(["crontab", "-l"], check=False)
    lines = (
        existing_res.stdout.splitlines()
        if existing_res.returncode == 0
        else []
    )
    filtered = [line for line in lines if CRON_MARKER not in line]

    if remove:
        new_content = "\n".join(filtered) + ("\n" if filtered else "")
        _run(["crontab", "-"], input_text=new_content)
        return "Removed automatic skills sync entry from user crontab."

    if not install_schedule:
        raise SyncError("Provide a 5-field cron schedule (e.g. '0 * * * *').")
    resolved_script = (script_path or Path(__file__).resolve())
    entry = render_cron_entry(cfg, install_schedule, resolved_script)
    filtered.append(entry)
    _run(["crontab", "-"], input_text="\n".join(filtered) + "\n")
    return f"Installed unattended auto-sync cron entry:\n  {entry}"


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for `sync-my-skills`."""
    parser = argparse.ArgumentParser(
        description="Automatically sync Antigravity global skills with GitHub."
    )
    parser.add_argument(
        "action",
        choices=("pull", "push", "status", "remote", "install-cron", "remove-cron"),
        nargs="?",
        default="pull",
        help="Sync action to perform (default: pull)",
    )
    parser.add_argument("--dir", type=Path, default=DEFAULT_SKILLS_DIR, help="Local skills directory")
    parser.add_argument("--repo", type=str, default=DEFAULT_SSH_REPO, help="Backing Git repository URL")
    parser.add_argument(
        "--https-fallback",
        type=str,
        default=DEFAULT_HTTPS_REPO,
        help="HTTPS fallback URL when SSH clone fails (pass '' to disable)",
    )
    parser.add_argument("--branch", type=str, default=DEFAULT_BRANCH, help="Git branch (default: main)")
    parser.add_argument("--adopt", action="store_true", help="Backup & attach an existing non-Git skills dir")
    parser.add_argument("--autostash", action="store_true", help="Rebase with --autostash when local dir is dirty")
    parser.add_argument("-m", "--message", type=str, default=None, help="Commit message for `push`")
    parser.add_argument("--allow-local-paths", action="store_true", help="Allow /home/ paths during push audit")
    parser.add_argument("--dry-run", action="store_true", help="Audit and preview `push` without committing")
    parser.add_argument("--ssh", type=str, default=None, help="SSH host target for `remote` action")
    parser.add_argument(
        "--remote-dir",
        type=str,
        default="$HOME/.gemini/config/skills",
        help="Remote skills directory for `remote` action",
    )
    parser.add_argument(
        "--schedule",
        type=str,
        default="*/30 * * * *",
        help="Cron expression for `install-cron` (default: every 30 minutes)",
    )
    args = parser.parse_args(argv)

    cfg = SyncConfig(
        skills_dir=args.dir.expanduser().resolve(),
        repo_url=args.repo,
        https_fallback_url=args.https_fallback or None,
        branch=args.branch,
    )

    try:
        if args.action == "pull":
            print(sync_pull(cfg, adopt=args.adopt, autostash=args.autostash))
        elif args.action == "push":
            print(
                sync_push(
                    cfg,
                    message=args.message,
                    allow_local_paths=args.allow_local_paths,
                    dry_run=args.dry_run,
                )
            )
        elif args.action == "status":
            print(sync_status(cfg))
        elif args.action == "remote":
            if not args.ssh:
                parser.error("`remote` action requires --ssh <host>.")
            print(sync_remote_ssh(cfg, args.ssh, args.remote_dir))
        elif args.action == "install-cron":
            print(update_crontab(cfg, install_schedule=args.schedule))
        elif args.action == "remove-cron":
            print(update_crontab(cfg, remove=True))
    except SyncError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
