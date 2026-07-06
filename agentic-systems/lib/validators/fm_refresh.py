"""REFRESH.md validators -- FM 72.

Per-system and per-skill compaction recovery surfaces are required. The check
is deterministic: "current" means the file carries the read-policy shape and
names the fuller canonical source it refreshes, not filesystem timestamp
comparison.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from .core import Finding, Mode, Severity, safe_read


def check_fm_72(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 72: REFRESH.md present and current for system / skill roots."""

    findings: List[Finding] = []
    for target in _iter_refresh_targets(tree_root):
        refresh = target / "REFRESH.md"
        severity = _severity(mode)
        if not refresh.exists():
            findings.append(_finding(
                refresh,
                "Missing REFRESH.md compaction recovery surface",
                severity,
                sub_case="missing_refresh",
                extra={"target": str(target)},
            ))
            continue

        text = safe_read(refresh)
        if text is None:
            findings.append(_finding(
                refresh,
                "REFRESH.md is not readable",
                severity,
                sub_case="unreadable_refresh",
                extra={"target": str(target)},
            ))
            continue

        missing = _missing_policy_terms(text, target)
        if missing:
            findings.append(_finding(
                refresh,
                "REFRESH.md is stale or incomplete relative to its canonical source",
                severity,
                sub_case="stale_refresh",
                extra={"missing_terms": missing, "target": str(target)},
            ))
    return findings


def _iter_refresh_targets(tree_root: Path):
    if not tree_root.exists():
        return
    paths = [tree_root] if tree_root.is_dir() else [tree_root.parent]
    root = tree_root if tree_root.is_dir() else tree_root.parent
    paths.extend(p for p in sorted(root.rglob("*")) if p.is_dir())

    seen: set[Path] = set()
    for path in paths:
        if path in seen:
            continue
        seen.add(path)
        if "_archive" in path.parts:
            continue
        if _is_skill_root(path) or _is_system_root(path):
            yield path


def _is_skill_root(path: Path) -> bool:
    return (path / "SKILL.md").is_file()


def _is_system_root(path: Path) -> bool:
    if not (path / "README.md").is_file():
        return False
    return (
        (path / "forests.yaml").exists()
        or (path / "lib" / "paths.py").exists()
        or (path / "CURRENT.md").exists()
    )


def _missing_policy_terms(text: str, target: Path) -> list[str]:
    lowered = text.lower()
    missing: list[str] = []
    required = {
        "read policy": "read policy",
        "fresh session": "fresh session",
        "post-compaction": "post-compaction",
        "stale": "stale",
    }
    for label, needle in required.items():
        if needle not in lowered:
            missing.append(label)
    if (target / "README.md").exists() and "README.md" not in text:
        missing.append("README.md")
    if (target / "SKILL.md").exists() and "SKILL.md" not in text:
        missing.append("SKILL.md")
    return missing


def _severity(mode: Mode) -> Severity:
    if mode in {Mode.STRICT, Mode.CANONIZATION}:
        return Severity.FAIL_HARD
    return Severity.WARN


def _finding(
    path: Path,
    message: str,
    severity: Severity,
    *,
    sub_case: str,
    extra: dict,
) -> Finding:
    return Finding(
        fm=72,
        severity=severity,
        path=path,
        message=message,
        mode_dependent=True,
        mode_default=Severity.WARN,
        sub_case=sub_case,
        extra=extra,
    )
