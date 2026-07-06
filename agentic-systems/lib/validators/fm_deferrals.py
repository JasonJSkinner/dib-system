"""Deferrals validators — FM 47 + FM 53 + FM 54 + FM 55.

Authority and completion scope remain distinct.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from .core import Finding, Mode, Severity, walk_dib_tree


def check_fm_47(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 47: Deferral reported as complete.

    A completion-map item with status `covered_by_deferral` is displayed or treated
    as completed work. FAIL in canonization mode (note: canonization-only escalation,
    distinct from FM 55).
    """
    findings: List[Finding] = []
    for cm_path in tree_root.rglob("derived/completeness-map*.md"):
        if not cm_path.is_file():
            continue
        content = cm_path.read_text(encoding="utf-8")
        # Look for `covered_by_deferral` items also tagged as `complete`
        for m in re.finditer(
            r"covered_by_deferral.*?\|.*?(complete|completed)\b",
            content,
            re.IGNORECASE,
        ):
            severity = Severity.FAIL_HARD if mode == Mode.CANONIZATION else Severity.WARN
            findings.append(Finding(
                fm=47,
                severity=severity,
                path=cm_path,
                message='Item with `covered_by_deferral` status displayed as complete (must say "Coverage complete, completion blocked")',
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    return findings


def check_fm_53(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 53: Deferral / governing ref uses absolute local filesystem path as identity.

    Sandbox-unsafe — breaks across mirrored worktrees. WARN; FAIL in strict.
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        # Find deferred_work blocks and governing refs that use absolute local paths.
        for m in re.finditer(r"\bref\s*:\s*([\"\']?)(/[^\"\'\s,]+)\1", content):
            ref_value = m.group(2)
            # Skip URI schemes (e.g., `deferrals://`, `manual://`)
            if "://" in ref_value:
                continue
            severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
            findings.append(Finding(
                fm=53,
                severity=severity,
                path=dib_md,
                message=f"Absolute local filesystem path used as identity: {ref_value}",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    return findings


def check_fm_54(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 54: External deferral reference cannot resolve and lacks human-readable label.

    A `deferred_work:` entry's `ref` URI cannot be resolved by an installed
    provider adapter AND carries no `label`. WARN.
    """
    findings: List[Finding] = []
    providers = (forests_data or {}).get("providers", {})
    known_schemes = set(providers.keys()) | {"manual", "github", "deferrals", "https", "http"}
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        # Find ref: + scheme://; then check for adjacent `label:` within ~5 lines
        for m in re.finditer(r"\bref\s*:\s*[\"\']?([a-z][a-z0-9_-]*)://([^\"\'\s,]+)[\"\']?", content):
            scheme = m.group(1)
            if scheme in known_schemes:
                continue
            # Look for a label: within the surrounding ~5 lines
            start = max(0, m.start() - 200)
            end = min(len(content), m.end() + 200)
            window = content[start:end]
            if not re.search(r"\blabel\s*:\s*[\"\']?\S", window):
                findings.append(Finding(
                    fm=54,
                    severity=Severity.WARN,
                    path=dib_md,
                    message=f"External deferral ref {scheme}://... unresolved + lacks human-readable label",
                    mode_dependent=False,
                    mode_default=Severity.WARN,
                ))
    return findings


def check_fm_55(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 55: Completion verdict counts an open deferral as completed.

    A completion verdict treats an open load-bearing deferral as completed work.
    FAIL in final-completion / canonization mode. (Companion of FM 47.)
    """
    findings: List[Finding] = []
    for cm_path in tree_root.rglob("derived/completeness-map*.md"):
        if not cm_path.is_file():
            continue
        content = cm_path.read_text(encoding="utf-8")
        # Look for "verdict: complete" alongside open deferrals
        has_open_deferral = re.search(
            r"^\s*-\s+D-\S+.*\bmanual://|^\s*-\s+D-\S+.*\bopen\b|covered_by_deferral",
            content,
            re.MULTILINE | re.IGNORECASE,
        )
        complete_verdict = re.search(r"\b(verdict|status)\s*:\s*complete\b", content, re.IGNORECASE)
        if has_open_deferral and complete_verdict:
            severity = Severity.FAIL_HARD if mode == Mode.CANONIZATION else Severity.WARN
            findings.append(Finding(
                fm=55,
                severity=severity,
                path=cm_path,
                message='Completion verdict claims complete despite open deferral (must say "Coverage complete, completion blocked")',
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    return findings
