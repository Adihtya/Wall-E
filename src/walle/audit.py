"""Diff-vs-claim audit — Step 18.

Flags:
- unrelated files changed beyond what claims cover
- broken exports / missing modules in changed Python/JS files
- hallucinated imports (imports of packages not in repo deps)
- secrets left in changed files
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class AuditFinding:
    severity: str  # low / medium / high / critical
    category: str  # unrelated-change | broken-export | hallucinated-import | secret
    file: str
    detail: str
    line: int | None = None


def _find_secret_lines(text: str) -> list[tuple[int, str]]:
    findings = []
    patterns = [
        (re.compile(r"sk-(?:proj-)?[A-Za-z0-9_-]{8,}"), "openai key"),
        (re.compile(r"gh[pousr]_[A-Za-z0-9_]{10,}"), "github token"),
        (re.compile(r"(?i)(api[_-]?key|secret|password)\s*[:=]\s*['\"]?[^\s'\"]{8,}"), "hardcoded secret"),
   ]
    for i, line in enumerate(text.splitlines(), start=1):
        for pat, label in patterns:
            if pat.search(line):
                findings.append((i, f"{label} on line {i}"))
    return findings


def _python_issues(text: str, path: Path) -> list[AuditFinding]:
    findings: list[AuditFinding] = []
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        findings.append(AuditFinding("high", "broken-export", str(path), f"syntax error: {exc.msg}", exc.lineno))
        return findings

    imported_modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imported_modules.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imported_modules.add(node.module.split(".")[0])

    # Hallucinated imports: stdlib is allowed; anything not stdlib and not a local file is suspicious
    import importlib.util

    for mod in sorted(imported_modules):
        if mod in sys_stdlib():
            continue
        # Local file import?
        local = path.with_suffix(".py").parent / f"{mod}.py"
        if local.exists():
            continue
        # Package installed?
        if importlib.util.find_spec(mod) is None:
            findings.append(
                AuditFinding("medium", "hallucinated-import", str(path), f"import '{mod}' not installed locally", None)
            )
    return findings


def sys_stdlib() -> set[str]:
    import sys

    return set(sys.stdlib_module_names)


def audit_diff(snapshot, claims) -> list[AuditFinding]:
    """Run audits against the snapshot and claims."""
    findings: list[AuditFinding] = []
    repo = snapshot.repo_path

    # Secrets in any changed/added file
    for f in snapshot.added_files + snapshot.changed_files:
        p = repo / f
        if not p.is_file():
            continue
        text = p.read_text(errors="ignore")
        for lineno, detail in _find_secret_lines(text):
            findings.append(AuditFinding("critical", "secret", f, detail, lineno))

    # Python issues in changed/added .py files
    for f in snapshot.added_files + snapshot.changed_files:
        p = repo / f
        if not p.is_file() or p.suffix != ".py":
            continue
        text = p.read_text(errors="ignore")
        findings.extend(_python_issues(text, p))

    # Unrelated changes: claims reference files; changed files not touched by any claim
    claim_files: set[str] = set()
    for c in claims:
        # crude extraction of file paths mentioned in claim text
        for token in c.text.split():
            token = token.strip(".,():;[]\"'")
            if "/" in token or token.endswith((".py", ".js", ".ts", ".tsx", ".jsx")):
                claim_files.add(token)

    for f in snapshot.changed_files + snapshot.added_files:
        if f not in claim_files and not any(f.startswith(cf) for cf in claim_files):
            findings.append(
                AuditFinding("low", "unrelated-change", f, "file changed but not referenced in any claim", None)
            )

    return findings
