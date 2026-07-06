"""DIB-System validators package — FM 37/39/40+ validators and publisher checks.

# Touchpoint → FM map

| Touchpoint | FMs |
|---|---|
| 14 (bidirectional `.dib/` boundary) | 65 |
| 15 (activation overlay walking) | 40-46 |
| 16 (T1/T2/T3 not-parent vocabulary) | 44-46 |
| 17 (no-descendant + acyclic) | 41, 42 |
| 18 (authority ≠ completion scope) | 47, 55 |
| 19 (dib_schema 4-mode) | 61 |
| 20 (managed-block at registered roots + hook taxonomy) | 58, 59, 60, 64 |
| 21 (query-time auth resolution; persisted overlay non-authoritative) | 51, 52, 57 |
| 22 (progressive enhancement) | 48, 49, 62, 63, 66 |

Plus:
- FM 37 (DIB-tree gate block missing/incomplete)
- FM 39 (governing-write without doctrine-read)
- FM 67 (ForestRegistryMalformed)
- FM 68 (alias-vs-tree-root overlap)
- FM 69-71 (publisher provenance / install-invisible tags / delta containment)

# Validators are non-mutating, deterministic, and progressive-enhancement-aware.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from .core import (
    Finding,
    Mode,
    Severity,
    load_forests_yaml,
    registered_root_paths,
)

# Per-FM imports — direct, so callers can `from validators import check_fm_NN`
from .fm_nested_governance import (  # noqa: F401
    check_fm_40,
    check_fm_41,
    check_fm_42,
    check_fm_43,
    check_fm_44,
    check_fm_45,
    check_fm_46,
    check_fm_56,
)
from .fm_gate_placement import (  # noqa: F401
    check_fm_37,
    check_fm_58,
    check_fm_59,
    check_fm_60,
    check_fm_64,
)
from .fm_progressive_enhancement import (  # noqa: F401
    check_fm_48,
    check_fm_49,
    check_fm_62,
    check_fm_63,
    check_fm_67,
)
from .fm_authority_resolution import (  # noqa: F401
    check_fm_50,
    check_fm_51,
    check_fm_52,
    check_fm_57,
    check_fm_68,
)
from .fm_deferrals import (  # noqa: F401
    check_fm_47,
    check_fm_53,
    check_fm_54,
    check_fm_55,
)
from .fm_dib_schema import check_fm_61  # noqa: F401
from .fm_misc import (  # noqa: F401
    check_fm_39_cached_read_recognizer,
    check_fm_65,
    check_fm_66,
)
from .fm_publisher import (  # noqa: F401
    check_fm_69,
    check_fm_70,
    check_fm_71,
)
from .fm_refresh import check_fm_72  # noqa: F401
from .fm_version_snapshots import check_fm_73  # noqa: F401


# Public re-exports for ImportError-resilient `Classification` lookup (some callers
# may want it; default to the dib_schema enum)
try:
    from dib_schema import Classification  # type: ignore[import-not-found]
except ImportError:
    Classification = None


# Touchpoint→FM map for callers / verifiers
TOUCHPOINT_FM_MAP = {
    14: [65],
    15: [40, 41, 42, 43, 44, 45, 46],
    16: [44, 45, 46],
    17: [41, 42],
    18: [47, 55],
    19: [61],
    20: [58, 59, 60, 64],
    21: [51, 52, 57],
    22: [48, 49, 62, 63, 66],
}


def validate_tree(
    tree_root: Path,
    mode: Mode = Mode.LEVEL_3PLUS,
    forests_yaml_path: Optional[Path] = None,
    transcript_path: Optional[Path] = None,
    ignore: Optional[set] = None,
) -> List[Finding]:
    """Run all per-FM validators against a tree and aggregate findings.

    Args:
        tree_root: registered DIB tree root path.
        mode: validation mode (default LEVEL_3PLUS).
        forests_yaml_path: optional path to forests.yaml; auto-resolved if None.
        transcript_path: optional session transcript path for FM 39 detection.
        ignore: set of FM numbers to skip (e.g., {58, 64} for non-hygiene runs).

    Returns:
        Aggregated list of Finding objects.
    """
    ignore = ignore or set()
    findings: List[Finding] = []

    # Load forests.yaml (optional)
    if forests_yaml_path is None:
        # Default: look up via AGENTIC_SYSTEMS_HOME or fall back to ~/.agentic-systems/forests.yaml
        import os
        env_home = os.environ.get("AGENTIC_SYSTEMS_HOME")
        if env_home:
            forests_yaml_path = Path(env_home).expanduser().resolve() / "forests.yaml"
        else:
            forests_yaml_path = (Path.home() / ".agentic-systems" / "forests.yaml").resolve()
    forests_data = load_forests_yaml(forests_yaml_path) if forests_yaml_path.exists() else {}
    registered_roots = registered_root_paths(forests_data) if forests_data else set()

    # Run each FM
    # FM 37 (gate placement at root)
    if 37 not in ignore:
        findings.extend(check_fm_37(tree_root, mode))
    # FM 40-46 + 56 (nested governance)
    if 40 not in ignore:
        findings.extend(check_fm_40(tree_root, mode))
    if 41 not in ignore:
        findings.extend(check_fm_41(tree_root, mode))
    if 42 not in ignore:
        findings.extend(check_fm_42(tree_root, mode))
    if 43 not in ignore:
        findings.extend(check_fm_43(tree_root, mode))
    if 44 not in ignore:
        findings.extend(check_fm_44(tree_root, mode))
    if 45 not in ignore:
        findings.extend(check_fm_45(tree_root, mode))
    if 46 not in ignore:
        findings.extend(check_fm_46(tree_root, mode))
    if 56 not in ignore:
        findings.extend(check_fm_56(tree_root, mode))
    # FM 47 + 53 + 54 + 55 (deferrals)
    if 47 not in ignore:
        findings.extend(check_fm_47(tree_root, mode))
    if 53 not in ignore:
        findings.extend(check_fm_53(tree_root, mode))
    if 54 not in ignore:
        findings.extend(check_fm_54(tree_root, mode, forests_data))
    if 55 not in ignore:
        findings.extend(check_fm_55(tree_root, mode))
    # FM 48 + 49 + 62 + 63 + 67 (progressive enhancement)
    if 48 not in ignore:
        findings.extend(check_fm_48(tree_root, mode, forests_data))
    if 49 not in ignore:
        findings.extend(check_fm_49(tree_root, mode, forests_data))
    if 62 not in ignore:
        findings.extend(check_fm_62(tree_root, mode, forests_data))
    if 63 not in ignore:
        findings.extend(check_fm_63(tree_root, mode, forests_data))
    if 67 not in ignore:
        findings.extend(check_fm_67(tree_root, mode, forests_yaml_path))
    # FM 50 + 51 + 52 + 57 + 68 (authority resolution)
    if 50 not in ignore:
        findings.extend(check_fm_50(tree_root, mode, forests_data))
    if 51 not in ignore:
        findings.extend(check_fm_51(tree_root, mode))
    if 52 not in ignore:
        findings.extend(check_fm_52(tree_root, mode))
    if 57 not in ignore:
        findings.extend(check_fm_57(tree_root, mode))
    if 68 not in ignore:
        findings.extend(check_fm_68(tree_root, mode, forests_data))
    # FM 58 + 59 + 60 + 64 (gate placement non-root)
    if 58 not in ignore:
        findings.extend(check_fm_58(tree_root, mode, registered_roots))
    if 59 not in ignore:
        findings.extend(check_fm_59(tree_root, mode))
    if 60 not in ignore:
        findings.extend(check_fm_60(tree_root, mode, registered_roots))
    if 64 not in ignore:
        findings.extend(check_fm_64(tree_root, mode, registered_roots))
    # FM 61 (dib_schema)
    if 61 not in ignore:
        findings.extend(check_fm_61(tree_root, mode))
    # FM 65 (bidirectional lease leak)
    if 65 not in ignore:
        findings.extend(check_fm_65(tree_root, mode, registered_roots))
    # FM 66 (single-DIB registered tree root)
    if 66 not in ignore:
        findings.extend(check_fm_66(tree_root, mode, forests_data))
    # FM 69-71 (publisher generated artifacts + canonical provider deltas)
    if 69 not in ignore:
        findings.extend(check_fm_69(tree_root, mode))
    if 70 not in ignore:
        findings.extend(check_fm_70(tree_root, mode))
    if 71 not in ignore:
        findings.extend(check_fm_71(tree_root, mode))
    # FM 72 (REFRESH.md recovery surfaces)
    if 72 not in ignore:
        findings.extend(check_fm_72(tree_root, mode))
    # FM 73 (DIB version snapshot invariant)
    if 73 not in ignore:
        findings.extend(check_fm_73(tree_root, mode))
    # FM 39 (cached-read recognizer) — requires transcript
    if 39 not in ignore and transcript_path is not None:
        # FM 39 is per-write; the validator surface here is a placeholder
        # (call check_fm_39_cached_read_recognizer directly for per-write checks)
        pass

    return findings


__all__ = [
    "Finding",
    "Severity",
    "Mode",
    "TOUCHPOINT_FM_MAP",
    "validate_tree",
    "check_fm_37",
    "check_fm_39_cached_read_recognizer",
    "check_fm_40",
    "check_fm_41",
    "check_fm_42",
    "check_fm_43",
    "check_fm_44",
    "check_fm_45",
    "check_fm_46",
    "check_fm_47",
    "check_fm_48",
    "check_fm_49",
    "check_fm_50",
    "check_fm_51",
    "check_fm_52",
    "check_fm_53",
    "check_fm_54",
    "check_fm_55",
    "check_fm_56",
    "check_fm_57",
    "check_fm_58",
    "check_fm_59",
    "check_fm_60",
    "check_fm_61",
    "check_fm_62",
    "check_fm_63",
    "check_fm_64",
    "check_fm_65",
    "check_fm_66",
    "check_fm_67",
    "check_fm_68",
    "check_fm_69",
    "check_fm_70",
    "check_fm_71",
    "check_fm_72",
    "check_fm_73",
]
