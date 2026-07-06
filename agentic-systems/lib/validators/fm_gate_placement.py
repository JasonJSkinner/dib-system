"""Gate-placement validators — FM 37 + FM 58-60 + FM 64.

The heal tool imports and calls these checks for gate-block detection.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from .core import Finding, Mode, Severity, find_managed_block, walk_dib_tree


def check_fm_37(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 37: DIB-tree gate block missing/incomplete (sub-cases 37a/b/c).

    Single detection implementation; heal-tool imports + calls. Sub-cases:
    - 37a: file absent at registered tree root
    - 37b: file exists, markers absent
    - 37c: managed-block content incomplete (missing one of four load-bearing rules)
    """
    findings: List[Finding] = []
    for gate_file_name in ("CLAUDE.md", "AGENTS.md"):
        gate_file = tree_root / gate_file_name
        if not gate_file.exists():
            findings.append(Finding(
                fm=37,
                severity=Severity.WARN if mode != Mode.STRICT and mode != Mode.CANONIZATION else Severity.FAIL_HARD,
                path=gate_file,
                message=f"Tree-root gate file absent: {gate_file_name}",
                mode_dependent=True,
                mode_default=Severity.WARN,
                sub_case="37a",
            ))
            continue
        content = gate_file.read_text(encoding="utf-8")
        block_loc = find_managed_block(content)
        if block_loc is None:
            findings.append(Finding(
                fm=37,
                severity=Severity.WARN if mode != Mode.STRICT and mode != Mode.CANONIZATION else Severity.FAIL_HARD,
                path=gate_file,
                message=f"DIB-TREE-GATE markers absent in {gate_file_name}",
                mode_dependent=True,
                mode_default=Severity.WARN,
                sub_case="37b",
            ))
            continue
        block_content = content[block_loc[0]:block_loc[1]]
        # Check the four load-bearing rules
        missing_rules = []
        if not _block_has_protected_set_enumeration(block_content):
            missing_rules.append("protected-set enumeration")
        if not _block_has_mandatory_read_pointer(block_content):
            missing_rules.append("mandatory-pre-write-read pointer")
        if not _block_has_role_block_pointer(block_content):
            missing_rules.append("non-governing role-block pointer")
        if not _block_has_escalate_failsafe(block_content):
            missing_rules.append("escalate-via-chat failsafe")
        if missing_rules:
            findings.append(Finding(
                fm=37,
                severity=Severity.WARN if mode != Mode.STRICT and mode != Mode.CANONIZATION else Severity.FAIL_HARD,
                path=gate_file,
                message=f"Managed block content incomplete; missing rules: {', '.join(missing_rules)}",
                mode_dependent=True,
                mode_default=Severity.WARN,
                sub_case="37c",
                extra={"missing_rules": missing_rules},
            ))
    return findings


def check_fm_58(tree_root: Path, mode: Mode, registered_roots: set = None) -> List[Finding]:
    """FM 58: Redundant managed gate block in a non-root nested `.dib/`.

    WARN / hygiene only — not invalidity.
    """
    findings: List[Finding] = []
    registered_roots = registered_roots or set()
    try:
        tree_root_resolved = tree_root.resolve()
    except OSError:
        return findings
    for dib_dir in walk_dib_tree(tree_root, registered_roots=registered_roots):
        try:
            if dib_dir.resolve() == tree_root_resolved:
                continue
        except OSError:
            continue
        for gate_file_name in ("CLAUDE.md", "AGENTS.md"):
            gate_file = dib_dir / gate_file_name
            if not gate_file.exists():
                continue
            content = gate_file.read_text(encoding="utf-8")
            if find_managed_block(content) is not None:
                findings.append(Finding(
                    fm=58,
                    severity=Severity.WARN,
                    path=gate_file,
                    message=f"Redundant DIB-TREE-GATE block in non-root nested .dib/ (hygiene debt)",
                    mode_dependent=False,
                    mode_default=Severity.WARN,
                ))
    return findings


def check_fm_59(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 59: Malformed managed gate block.

    WARN, or FAIL by strictness / protected-surface safety. Markers
    mismatched (e.g., BEGIN without END, or END without BEGIN) → FAIL.
    """
    findings: List[Finding] = []
    targets = list((tree_root / "CLAUDE.md", tree_root / "AGENTS.md"))
    for dib_dir in walk_dib_tree(tree_root):
        for name in ("CLAUDE.md", "AGENTS.md"):
            targets.append(dib_dir / name)
    for gate_file in targets:
        if not gate_file.exists():
            continue
        content = gate_file.read_text(encoding="utf-8")
        begin_count = len(re.findall(r"<!--\s*BEGIN DIB-TREE-GATE", content))
        end_count = len(re.findall(r"<!--\s*END DIB-TREE-GATE\s*-->", content))
        if begin_count != end_count:
            # FAIL if strict; otherwise WARN
            severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
            findings.append(Finding(
                fm=59,
                severity=severity,
                path=gate_file,
                message=f"Malformed DIB-TREE-GATE markers: {begin_count} BEGIN / {end_count} END",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
        elif begin_count > 1:
            # Multiple managed blocks in one file — also malformed
            findings.append(Finding(
                fm=59,
                severity=Severity.WARN,
                path=gate_file,
                message=f"Multiple DIB-TREE-GATE blocks in one file ({begin_count}); should be at most one",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    return findings


def check_fm_60(tree_root: Path, mode: Mode, registered_roots: set = None) -> List[Finding]:
    """FM 60: Contradictory local gate block.

    A nested `.dib/`'s local managed gate block contradicts the nearest
    registered-tree-root gate. FAIL in strict / canonization; surface for repair.
    """
    findings: List[Finding] = []
    registered_roots = registered_roots or set()
    # Get the tree-root canonical block (if present)
    root_content_block = None
    for name in ("CLAUDE.md", "AGENTS.md"):
        f = tree_root / name
        if f.exists():
            content = f.read_text(encoding="utf-8")
            loc = find_managed_block(content)
            if loc is not None:
                root_content_block = content[loc[0]:loc[1]]
                break
    if root_content_block is None:
        return findings

    try:
        tree_root_resolved = tree_root.resolve()
    except OSError:
        return findings

    # Compare each nested non-root .dib/'s block against the root block
    for dib_dir in walk_dib_tree(tree_root, registered_roots=registered_roots):
        try:
            if dib_dir.resolve() == tree_root_resolved:
                continue
        except OSError:
            continue
        for name in ("CLAUDE.md", "AGENTS.md"):
            f = dib_dir / name
            if not f.exists():
                continue
            content = f.read_text(encoding="utf-8")
            loc = find_managed_block(content)
            if loc is None:
                continue
            nested_block = content[loc[0]:loc[1]]
            if _blocks_contradict(root_content_block, nested_block):
                severity = Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION) else Severity.WARN
                findings.append(Finding(
                    fm=60,
                    severity=severity,
                    path=f,
                    message="Local gate block contradicts the registered-tree-root gate — surface for repair",
                    mode_dependent=True,
                    mode_default=Severity.WARN,
                ))
    return findings


def check_fm_64(tree_root: Path, mode: Mode, registered_roots: set = None) -> List[Finding]:
    """FM 64: Managed gate block at raw filesystem depth (not registered tree root).

    INFO / WARN — hygiene. Triggered when a `.dib/`-collection folder has a
    managed gate block but is not in `forests.yaml` `trees:` with
    `registered: true`.
    """
    findings: List[Finding] = []
    registered_roots = registered_roots or set()
    try:
        tree_root_resolved = tree_root.resolve()
    except OSError:
        return findings
    if tree_root_resolved not in registered_roots and registered_roots:
        # Tree root is not in the registry — its gate is "raw depth"
        for name in ("CLAUDE.md", "AGENTS.md"):
            f = tree_root / name
            if not f.exists():
                continue
            content = f.read_text(encoding="utf-8")
            if find_managed_block(content) is not None:
                findings.append(Finding(
                    fm=64,
                    severity=Severity.INFO,
                    path=f,
                    message=f"Managed gate block at non-registered tree root (raw filesystem depth)",
                    mode_dependent=True,
                    mode_default=Severity.INFO,
                ))
    return findings


# --- helpers ---

def _block_has_protected_set_enumeration(block: str) -> bool:
    return ("DIB.md" in block) and ("versions/" in block) and ("authorship.yaml" in block)


def _block_has_mandatory_read_pointer(block: str) -> bool:
    return "dib-write-gate.md" in block and "No read = no write" in block


def _block_has_role_block_pointer(block: str) -> bool:
    return re.search(r"role\s+block", block, re.IGNORECASE) is not None


def _block_has_escalate_failsafe(block: str) -> bool:
    return re.search(r"propose in chat|ask the actual human user|escalate", block, re.IGNORECASE) is not None


def _blocks_contradict(root_block: str, nested_block: str) -> bool:
    """Heuristic contradiction: if the nested block mentions a different doctrine
    path OR a different protected-set than the root block, treat as contradiction."""
    root_doctrine = re.search(r"~/.agentic-systems/_gates/dib-write-gate\.md|/[^\s`]+/dib-write-gate\.md", root_block)
    nested_doctrine = re.search(r"~/.agentic-systems/_gates/dib-write-gate\.md|/[^\s`]+/dib-write-gate\.md", nested_block)
    if root_doctrine and nested_doctrine and root_doctrine.group() != nested_doctrine.group():
        return True
    # Different protected-set
    root_protected = "DIB.md" in root_block and "authorship.yaml" in root_block
    nested_protected = "DIB.md" in nested_block and "authorship.yaml" in nested_block
    if root_protected != nested_protected:
        return True
    return False
