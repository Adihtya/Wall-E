"""Git snapshot — Step 15.

Captures baseline SHA, working diff, changed files, new dependencies,
and deletions for an AI session being verified.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class GitSnapshot:
    repo_path: Path
    baseline_sha: str
    head_sha: str
    diff_text: str
    changed_files: list[str]
    added_files: list[str]
    deleted_files: list[str]
    new_deps: list[str] = field(default_factory=list)
    new_imports: list[str] = field(default_factory=list)
    clean: bool = True  # no uncommitted changes beyond what we captured


def _run(cmd: list[str], cwd: Path) -> str:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"git command failed ({' '.join(cmd)}): {result.stderr.strip()}")
    return result.stdout.strip()


def snapshot(repo_path: Path | str) -> GitSnapshot:
    repo = Path(repo_path).resolve()
    if not (repo / ".git").is_dir():
        raise RuntimeError(f"not a git repo: {repo}")

    head_sha = _run(["git", "rev-parse", "HEAD"], repo)

    # Stash-free approach: capture working-tree diff vs HEAD
    diff_text = _run(["git", "diff", "HEAD"], repo)

    # Changed (modified) files
    changed = _run(["git", "diff", "--name-only", "HEAD"], repo)
    changed_files = [f for f in changed.splitlines() if f]

    # Added (untracked) files
    untracked = _run(["git", "ls-files", "--others", "--exclude-standard"], repo)
    added_files = [f for f in untracked.splitlines() if f]

    # Deleted files (in index vs HEAD)
    deleted = _run(["git", "diff", "--name-only", "--diff-filter=D", "HEAD"], repo)
    deleted_files = [f for f in deleted.splitlines() if f]

    clean = not diff_text and not added_files and not deleted_files

    return GitSnapshot(
        repo_path=repo,
        baseline_sha=head_sha,
        head_sha=head_sha,
        diff_text=diff_text,
        changed_files=changed_files,
        added_files=added_files,
        deleted_files=deleted_files,
        clean=clean,
    )


def detect_new_deps(snapshot: GitSnapshot) -> list[str]:
    """Heuristic: scan diff for new dependency lines in common lock/manifest files."""
    deps: list[str] = []
    dep_files = {
        "package.json", "package-lock.json", "requirements.txt",
        "pyproject.toml", "poetry.lock", "Pipfile", "Cargo.toml",
        "go.mod", "Gemfile",
    }
    for f in snapshot.added_files + snapshot.changed_files:
        if Path(f).name in dep_files:
            # Very light heuristic — full parsing lands in Phase 3 audit
            deps.append(f)
    return deps
