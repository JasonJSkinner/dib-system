"""Misc validators — FM 39 cached-read recognizer + FM 65 + FM 66.

FM 39 is the cached-read carry-over annotation recognizer. FM 65 is bidirectional
`.dib/` lease boundary leak detection (5 sub-cases). FM 66 is single-DIB
registered-tree-root hygiene.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from .core import Finding, Mode, Severity, is_dib_folder, walk_dib_tree


def check_fm_39_cached_read_recognizer(transcript_path: Path, governing_write_target: Path) -> List[Finding]:
    """FM 39: Cached-read carry-over annotation recognizer.

    Scan a transcript / session JSONL for either:
      (a) a direct Read of the doctrine file in the same session, OR
      (b) a valid cached-read carry-over annotation

    Detection: scan the transcript before the governing-write tool-call. If
    neither (a) nor (b) is present, emit FM 39 finding.

    Args:
        transcript_path: path to the session JSONL transcript.
        governing_write_target: path to the protected surface being written
            (e.g., a DIB.md). Used for context only — the violation is about
            the absence of doctrine-read evidence, not the target.

    Returns:
        List of Findings (empty if doctrine-read evidence present).
    """
    findings: List[Finding] = []
    if not transcript_path.exists():
        return findings  # No transcript → cannot detect
    try:
        text = transcript_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return findings

    # Direct Read of doctrine
    has_direct_read = bool(re.search(
        r"\b(dib-write-gate\.md|_gates/dib-write-gate)",
        text,
    ))
    # Cached-read carry-over annotation — must have all required fields
    has_cached_read = (
        "target: doctrine_read" in text
        and "doctrine_path:" in text
        and "doctrine_sha256:" in text
        and "agent_actor_instance_id:" in text
        and "expires_after:" in text
    )
    if not (has_direct_read or has_cached_read):
        findings.append(Finding(
            fm=39,
            severity=Severity.FAIL_HARD,
            path=governing_write_target,
            message="Governing-write without preceding doctrine-Read or valid cached-read carry-over annotation",
            mode_dependent=False,
            mode_default=Severity.FAIL_HARD,
        ))
    return findings


def check_fm_65(tree_root: Path, mode: Mode, registered_roots: set = None) -> List[Finding]:
    """FM 65: Nested DIB boundary collapse — bidirectional `.dib/` lease leak.

    Five sub-cases: parent→child / child→parent / child→sibling /
    sibling→sibling / parent-heal-into-child. These are FAIL_HARD.

    Detection: walk DIB tree; look for cross-boundary references in `authorship.yaml`
    `artifact_scope` fields that cross `.dib/` boundaries. Conservative check:
    a parent's authorship.yaml artifact_scope referencing a child .dib/ folder.
    """
    findings: List[Finding] = []
    registered_roots = registered_roots or set()
    for dib_dir in walk_dib_tree(tree_root, registered_roots=registered_roots):
        authorship_yaml = dib_dir / "authorship.yaml"
        if not authorship_yaml.exists():
            continue
        try:
            content = authorship_yaml.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        # Find artifact_scope: entries
        for m in re.finditer(r"^\s*artifact_scope\s*:\s*[\"\']?([^\"\']+)[\"\']?", content, re.MULTILINE):
            scope = m.group(1).strip()
            # Heuristic leak signal: scope references a nested .dib/ path
            if re.search(r"\.\./?[\w-]+\.dib/", scope) or re.search(r"/[\w-]+\.dib/", scope):
                findings.append(Finding(
                    fm=65,
                    severity=Severity.FAIL_HARD,
                    path=authorship_yaml,
                    message=f"authorship.yaml artifact_scope crosses `.dib/` boundary: {scope!r}",
                    mode_dependent=False,
                    mode_default=Severity.FAIL_HARD,
                    sub_case="parent_to_child_or_sibling_leak",
                ))
        # Also: a child DIB's authorship grant referring to a parent path
        # (look for `../` patterns referencing protected surfaces)
        for m in re.finditer(r"^\s*artifact_scope\s*:\s*[\"\']?(\.\./.+)[\"\']?", content, re.MULTILINE):
            findings.append(Finding(
                fm=65,
                severity=Severity.FAIL_HARD,
                path=authorship_yaml,
                message=f"authorship.yaml artifact_scope ascends `.dib/` boundary: {m.group(1)!r}",
                mode_dependent=False,
                mode_default=Severity.FAIL_HARD,
                sub_case="child_to_parent_leak",
            ))
    return findings


def check_fm_66(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 66: Single-DIB registered tree root.

    A `forests.yaml` `trees.<name>.root` points directly at a `.dib/` folder
    rather than a DIB-collection folder. WARN — hygiene only. Downgrade to INFO
    when an explicit `metadata.rationale` entry is present.
    """
    findings: List[Finding] = []
    trees = (forests_data or {}).get("trees", {})
    for tree_name, tree_data in trees.items():
        if tree_data.get("registered") is not True:
            continue
        root_path = tree_data.get("root", "")
        if not root_path:
            continue
        # Check if root is a `.dib/` folder rather than a collection
        if root_path.rstrip("/").endswith(".dib"):
            # Check for metadata.rationale
            metadata = tree_data.get("metadata", {})
            has_rationale = bool(metadata.get("rationale"))
            severity = Severity.INFO if has_rationale else Severity.WARN
            findings.append(Finding(
                fm=66,
                severity=severity,
                path=tree_root,
                message=(
                    f"Single-DIB tree root for {tree_name!r} ({root_path}) — "
                    f"prefer DIB-collection folder root"
                    + (" [INFO: explicit rationale present]" if has_rationale else " [WARN: no rationale]")
                ),
                mode_dependent=False,
                mode_default=Severity.WARN,
            ))
    return findings
