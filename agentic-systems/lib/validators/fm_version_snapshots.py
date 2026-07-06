"""DIB version snapshot validators -- FM 73."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List

_LIB_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_LIB_DIR))

from dib_version_snapshots import (  # type: ignore[import-not-found]
    SNAPSHOT_NAME_RE,
    SnapshotError,
    latest_snapshot_version,
    read_dib_version,
    snapshot_path,
)

from .core import Finding, Mode, Severity, walk_dib_tree


def check_fm_73(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 73: `DIB.md` Version line matches latest immutable snapshot."""

    findings: List[Finding] = []
    severity = _severity(mode)
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.is_file():
            continue
        try:
            current_version = read_dib_version(dib_md)
        except SnapshotError as exc:
            findings.append(_finding(
                dib_md,
                str(exc),
                severity,
                sub_case="missing_version_line",
                extra={"dib_dir": str(dib_dir)},
            ))
            continue

        latest = latest_snapshot_version(dib_dir)
        if latest is None:
            findings.append(_finding(
                dib_dir / "versions",
                "Missing versions/vNNN.md snapshots for DIB.md",
                severity,
                sub_case="missing_versions",
                extra={"dib_dir": str(dib_dir), "current_version": current_version},
            ))
            continue

        numbers = _snapshot_numbers(dib_dir)
        missing = [f"v{n:03d}" for n in range(1, max(numbers) + 1) if n not in numbers]
        if missing:
            findings.append(_finding(
                dib_dir / "versions",
                "versions/vNNN.md history has sequence gaps (monotonic numbering violated)",
                severity,
                sub_case="sequence_gap",
                extra={"missing": missing, "latest_snapshot_version": latest},
            ))

        if latest != current_version:
            findings.append(_finding(
                dib_md,
                "DIB.md Version does not match latest versions/vNNN.md snapshot",
                severity,
                sub_case="version_mismatch",
                extra={"current_version": current_version, "latest_snapshot_version": latest},
            ))
            continue

        latest_path = snapshot_path(dib_dir, latest)
        try:
            if latest_path.read_bytes() != dib_md.read_bytes():
                findings.append(_finding(
                    latest_path,
                    "Latest versions/vNNN.md is not an exact snapshot of current DIB.md",
                    severity,
                    sub_case="snapshot_content_mismatch",
                    extra={"current_version": current_version, "latest_snapshot": str(latest_path)},
                ))
        except OSError as exc:
            findings.append(_finding(
                latest_path,
                f"Latest snapshot is not readable: {exc}",
                severity,
                sub_case="snapshot_unreadable",
                extra={"latest_snapshot": str(latest_path)},
            ))
    return findings


def _snapshot_numbers(dib_dir: Path) -> set:
    numbers = set()
    vdir = dib_dir / "versions"
    if vdir.is_dir():
        for path in vdir.iterdir():
            match = SNAPSHOT_NAME_RE.match(path.name)
            if match and path.is_file():
                numbers.add(int(match.group(1)))
    return numbers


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
        fm=73,
        severity=severity,
        path=path,
        message=message,
        mode_dependent=True,
        mode_default=Severity.WARN,
        sub_case=sub_case,
        extra=extra,
    )

