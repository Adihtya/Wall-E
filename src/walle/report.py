"""Report generator — Step 19.

Produces REPORT.md + JSON evidence table:
Claim → Verdict → Evidence → Risk
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from walle.audit import AuditFinding
from walle.claim_extractor import Claim
from walle.config import ensure_walle_home
from walle.git_snapshot import GitSnapshot
from walle.redaction import redact
from walle.test_runner import TestResult


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def generate_report(
    snapshot: GitSnapshot,
    claims: list[Claim],
    test_results: list[TestResult],
    audit_findings: list[AuditFinding],
    overall: str,
    risk_level: str,
) -> tuple[Path, Path]:
    """Write REPORT.md + evidence JSON. Returns (report_path, json_path)."""
    home = ensure_walle_home()
    artifacts = home / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    report_path = artifacts / f"REPORT-{ts}.md"
    json_path = artifacts / f"REPORT-{ts}.json"

    # Build evidence table rows
    rows = []
    for c in claims:
        evidence = c.evidence_ref or "pending"
        risk = "low"
        for af in audit_findings:
            if af.file == c.text or af.file in c.text:
                risk = "high" if af.severity == "critical" else "medium"
        rows.append((c.id, c.text, c.claim_type, "pass" if c.verified else "fail", evidence, risk))

    lines = [
        f"# wall-e Verify Report — {_now()}",
        "",
        f"**Overall verdict:** {overall}",
        f"**Risk level:** {risk_level}",
        f"**Repo:** {snapshot.repo_path}",
        f"**Baseline SHA:** {snapshot.baseline_sha}",
        f"**Changed files:** {len(snapshot.changed_files)} | "
        f"**Added:** {len(snapshot.added_files)} | **Deleted:** {len(snapshot.deleted_files)}",
        "",
        "## Test results",
        "",
    ]
    for tr in test_results:
        status = "✅ pass" if tr.passed else "❌ fail"
        lines.append(f"- `{tr.command}` → {status} (exit {tr.exit_code}, {tr.duration_seconds}s)")
        if tr.artifact_path:
            lines.append(f"  - log: {tr.artifact_path}")

    lines.append("")
    lines.append("## Evidence table")
    lines.append("")
    lines.append("| Claim | Type | Verdict | Evidence | Risk |")
    lines.append("|-------|------|---------|----------|------|")
    for cid, text, ctype, verdict, evidence, risk in rows:
        lines.append(f"| {cid} | {ctype} | {verdict} | {evidence} | {risk} |")

    lines.append("")
    lines.append("## Audit findings")
    lines.append("")
    if not audit_findings:
        lines.append("None.")
    else:
        lines.append("| Severity | Category | File | Detail |")
        lines.append("|----------|----------|------|--------|")
        for af in audit_findings:
            lines.append(f"| {af.severity} | {af.category} | {af.file} | {af.detail} |")

    lines.append("")
    lines.append("## Next steps")
    lines.append("- Review failing claims above")
    lines.append("- Run teach-back on riskiest changed concepts")

    report_path.write_text("\n".join(lines) + "\n")

    payload = {
        "overall": overall,
        "risk_level": risk_level,
        "repo": str(snapshot.repo_path),
        "baseline_sha": snapshot.baseline_sha,
        "generated_at": _now(),
        "claims": [
            {
                "id": c.id,
                "text": c.text,
                "type": c.claim_type,
                "verified": c.verified,
                "evidence_ref": c.evidence_ref,
            }
            for c in claims
        ],
        "tests": [
            {
                "command": tr.command,
                "exit_code": tr.exit_code,
                "passed": tr.passed,
                "duration_seconds": tr.duration_seconds,
                "artifact": str(tr.artifact_path) if tr.artifact_path else None,
            }
            for tr in test_results
        ],
        "audit": [
            {
                "severity": af.severity,
                "category": af.category,
                "file": af.file,
                "detail": af.detail,
                "line": af.line,
            }
            for af in audit_findings
        ],
    }
    json_path.write_text(json.dumps(payload, indent=2) + "\n")

    return report_path, json_path
