"""Authority-resolution validators — FM 50 / 51 / 52 / 57 + FM 68.

Query-time authority resolution remains distinct from persisted, non-authoritative
overlays.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from .core import (
    Finding,
    Mode,
    Severity,
    normalize_alias_key,
    strip_one_quote_layer,
    tree_name_view,
    walk_dib_tree,
)


def check_fm_50(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 50: Cross-tree authority conflict not resolved by rank.

    A cross-tree authority conflict cannot be resolved by declared
    `authority_cascade:` rank. FAIL_HARD in strict mode.

    Detection: look for derived/effective-authority-report.md entries that flag
    unresolved conflict, OR a DIB referencing multiple cross-tree DIBs without
    an `authority_cascade:` precedence specified.
    """
    findings: List[Finding] = []
    cascade = (forests_data or {}).get("authority_cascade")
    for dib_dir in walk_dib_tree(tree_root):
        report_path = dib_dir / "derived" / "effective-authority-report.md"
        if not report_path.exists():
            continue
        content = report_path.read_text(encoding="utf-8")
        if re.search(r"\bconflict[_-]unresolved\b|\bcross[_-]tree[_-]conflict\b", content, re.IGNORECASE):
            severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
            findings.append(Finding(
                fm=50,
                severity=severity,
                path=report_path,
                message="Cross-tree authority conflict flagged unresolved in effective-authority report",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))

    # Detection path 2 (anti-shortcut #11): a DIB referencing multiple cross-tree
    # scopes without an `authority_cascade:` precedence rank. Computed directly
    # from forests_data + DIB cross-tree refs — does NOT depend on a pre-existing
    # derived report. Resolves the dead `cascade` variable.
    if not cascade:
        for dib_dir in walk_dib_tree(tree_root):
            dib_md = dib_dir / "DIB.md"
            if not dib_md.exists():
                continue
            content = dib_md.read_text(encoding="utf-8")
            scopes = sorted({m.group(1) for m in re.finditer(r"@([\w-]+)/", content)})
            if len(scopes) >= 2:
                severity = (Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION)
                            else Severity.WARN)
                findings.append(Finding(
                    fm=50,
                    severity=severity,
                    path=dib_md,
                    message=(
                        "DIB references multiple cross-tree scopes ("
                        + ", ".join("@" + s for s in scopes)
                        + ") without an authority_cascade precedence rank"
                    ),
                    mode_dependent=True,
                    mode_default=Severity.WARN,
                ))
    return findings


def check_fm_51(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 51: Persisted effective-authority report lacks required fields.

    A derived/effective-authority-report.md missing required fields. WARN.
    Required fields: 5-field role block, generated_timestamp, resolver_version,
    input DIB refs+hashes, stale_when, selected/skipped refs, does-not-govern statement.
    """
    findings: List[Finding] = []
    required_fields = [
        "role:",
        "generated:",
        "resolver:",
        "stale_when:",
    ]
    for report_path in tree_root.rglob("derived/effective-authority-report.md"):
        if not report_path.is_file():
            continue
        content = report_path.read_text(encoding="utf-8")
        missing = [f for f in required_fields if f not in content]
        if missing:
            findings.append(Finding(
                fm=51,
                severity=Severity.WARN,
                path=report_path,
                message=f"Effective-authority report missing required fields: {', '.join(missing)}",
                mode_dependent=False,
                mode_default=Severity.WARN,
                extra={"missing_fields": missing},
            ))
    return findings


def check_fm_52(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 52: Persisted authority-resolution report treated as authority.

    A derived/effective-authority-report.md is treated as authority rather than
    as a derived non-authoritative report. FAIL in strict/canonization.

    Detection: report claims `authority: true` or "this report is authoritative",
    OR a DIB.md cites the derived report as governing (via Governing DIBs:).
    """
    findings: List[Finding] = []
    for report_path in tree_root.rglob("derived/effective-authority-report.md"):
        if not report_path.is_file():
            continue
        content = report_path.read_text(encoding="utf-8")
        if re.search(r"^authority:\s*true\b|this report is authoritative", content, re.MULTILINE | re.IGNORECASE):
            severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
            findings.append(Finding(
                fm=52,
                severity=severity,
                path=report_path,
                message="Derived effective-authority report claims authority (must be non-authoritative)",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    # Also check DIB.md files for governing-citation of derived reports
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        if re.search(r"Governing\s+DIBs?\s*:.*derived/effective-authority-report\.md", content):
            severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
            findings.append(Finding(
                fm=52,
                severity=severity,
                path=dib_md,
                message="DIB cites derived effective-authority report as governing (must be non-authoritative)",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    return findings


def check_fm_57(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 57: Relevance-selection report missing or malformed.

    A relevance decision was made but no `relevance_selection:` report emitted,
    or it was emitted in a non-uniform shape. WARN.
    """
    findings: List[Finding] = []
    required_keys = ["provider", "selected", "skipped", "confidence"]
    for report_path in tree_root.rglob("derived/effective-authority-report.md"):
        if not report_path.is_file():
            continue
        content = report_path.read_text(encoding="utf-8")
        if "relevance_selection:" not in content:
            # No relevance decision evidence — skip (not an FM 57 trigger by itself)
            continue
        # Found relevance_selection: — check it has required keys
        missing = [k for k in required_keys if f"{k}:" not in content]
        if missing:
            findings.append(Finding(
                fm=57,
                severity=Severity.WARN,
                path=report_path,
                message=f"relevance_selection report missing required keys: {', '.join(missing)}",
                mode_dependent=False,
                mode_default=Severity.WARN,
                extra={"missing_keys": missing},
            ))
    return findings


def _normalize_root(value) -> str:
    """Normalize an alias target / tree `root:` for same-target comparison.

    Strips one quote layer + surrounding whitespace and a single trailing `/`
    so `~/.agentic-systems/dibs/organization/` and `.../organization` compare
    equal. Deliberately a SHALLOW string compare (no filesystem resolution) —
    `<project-root>` placeholders and `~` are left verbatim so two identical
    source strings match without depending on the live environment.
    """
    if not isinstance(value, str):
        return ""
    return strip_one_quote_layer(value).rstrip("/")


def check_fm_68(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 68: alias-vs-tree-root namespace collision.

    An explicit `aliases:` entry whose key names an existing tree root in
    forests.yaml `trees:` is a registry-consistency violation ONLY when the
    alias re-points that scope to a DIFFERENT target than the tree's `root:` —
    a silent semantic fork. WARN at non-strict; FAIL_HARD at strict/canonization.

    A tree name auto-acts as an alias via its `root:`, so an explicit `aliases:`
    entry that duplicates a tree name AND points at the SAME target is just the
    tree's OWN auto-alias written out — harmless, NOT a collision. FM 68 must
    NOT fire on it (else a schema-valid forests.yaml could never satisfy FM 49
    + FM 63 + FM 68 simultaneously). FM 68 fires only on the genuine fork
    (overlapping key, divergent target).
    """
    findings: List[Finding] = []
    aliases = (forests_data or {}).get("aliases", {}) or {}
    trees = (forests_data or {}).get("trees", {}) or {}
    # Shared, quote-layer-aware tree-name view (FM 68's collision target).
    tree_keys = tree_name_view(forests_data)
    for alias_name, alias_target in aliases.items():
        # Normalize both sides: real forests.yaml alias
        # keys carry the `@` prefix + a trailing `/` and may be quoted; tree
        # names are bare. Compare shape-insensitively.
        candidate_tree = normalize_alias_key(alias_name)
        if candidate_tree not in tree_keys:
            continue
        # Overlap alone is schema-permitted. Only a DIVERGENT target (a
        # silent semantic fork vs the tree's own auto-alias) is the violation.
        tree_entry = next(
            (t for name, t in trees.items()
             if normalize_alias_key(name) == candidate_tree),
            None,
        )
        tree_root_str = _normalize_root((tree_entry or {}).get("root", ""))
        alias_target_str = _normalize_root(alias_target)
        # Same target (or no comparable tree root) → tree's own auto-alias; skip.
        if not tree_root_str or alias_target_str == tree_root_str:
            continue
        severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
        findings.append(Finding(
            fm=68,
            severity=severity,
            path=tree_root,
            message=(f"Alias {alias_name} overlaps tree-root name {candidate_tree} but "
                     f"re-points it to a different target ({alias_target}) than the tree "
                     f"root — silent semantic fork (registry-consistency violation)"),
            mode_dependent=True,
            mode_default=Severity.WARN,
        ))
    return findings
