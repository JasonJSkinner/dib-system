"""dib_schema validator — FM 61.

Uses dib_schema.py's 4-mode resolver for FM 61 detection.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import List

# Import dib_schema module from sibling lib/
_LIB_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_LIB_DIR))
try:
    import dib_schema as ds  # type: ignore[import-not-found]
except ImportError:
    ds = None  # dib_schema may not be installed yet

from .core import Finding, Mode, Severity, is_dib_folder, walk_dib_tree


def check_fm_61(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 61: Missing `dib_schema` by mode.

    4-mode missing-schema fallback:
    - Level_0 / human-read DIB: acceptable (no finding)
    - Legacy import: WARN (INFO-recommendation per ds.Severity mapping)
    - Folderized non-strict: WARN
    - Strict/canonization newly-created folderized: FAIL_HARD

    Mode mapping:
    - Mode.LEVEL_0 → ds.Mode.LEVEL_0
    - Mode.LEGACY_IMPORT → ds.Mode.LEGACY_IMPORT
    - Mode.LEVEL_1_2 / LEVEL_3PLUS → ds.Mode.FOLDERIZED_NON_STRICT
    - Mode.STRICT / CANONIZATION → ds.Mode.STRICT_CANONIZATION
    """
    findings: List[Finding] = []
    if ds is None:
        # dib_schema not installed — degrade gracefully (skip FM 61 detection)
        return findings

    # Map validators mode to dib_schema mode.
    ds_mode = _map_mode(mode)

    # Iterate folderized DIBs (FM 61 is folderized-only by default; flat DIBs
    # are caller-classified)
    for dib_dir in walk_dib_tree(tree_root):
        if not is_dib_folder(dib_dir):
            continue
        # Check marker presence
        marker = ds.read_schema_marker(dib_dir)
        if marker is not None:
            continue  # schema present → no finding
        # Resolve severity via dib_schema.
        severity = ds.resolve_schema_mode(
            dib_dir, ds_mode, ds.Classification.FOLDERIZED,
        )
        if severity == ds.Severity.ACCEPTABLE:
            continue
        findings.append(Finding(
            fm=61,
            severity=_map_severity(severity),
            path=dib_dir / "DIB.md",
            message=f"Missing dib_schema: dib.v1 marker (resolver: {severity.value})",
            mode_dependent=True,
            mode_default=Severity.WARN,
        ))
    return findings


def _map_mode(mode: Mode):
    """Map validators.core.Mode → dib_schema.Mode."""
    if ds is None:
        return None
    return {
        Mode.LEVEL_0: ds.Mode.LEVEL_0,
        Mode.LEVEL_1_2: ds.Mode.FOLDERIZED_NON_STRICT,
        Mode.LEVEL_3PLUS: ds.Mode.FOLDERIZED_NON_STRICT,
        Mode.STRICT: ds.Mode.STRICT_CANONIZATION,
        Mode.CANONIZATION: ds.Mode.STRICT_CANONIZATION,
        Mode.LEGACY_IMPORT: ds.Mode.LEGACY_IMPORT,
    }.get(mode, ds.Mode.FOLDERIZED_NON_STRICT)


def _map_severity(ds_severity) -> Severity:
    """Map dib_schema.Severity → validators.core.Severity."""
    if ds is None:
        return Severity.WARN
    return {
        ds.Severity.ACCEPTABLE: Severity.PASS,
        ds.Severity.INFO_RECOMMENDATION: Severity.INFO,
        ds.Severity.WARN: Severity.WARN,
        ds.Severity.FAIL_HARD: Severity.FAIL_HARD,
    }.get(ds_severity, Severity.WARN)
