"""Nested-governance validators — FM 40-46 + FM 56.

Each validator function takes `(tree_root: Path, mode: Mode)` and returns
`list[Finding]` (possibly empty). Non-mutating + deterministic.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

from .core import (
    Finding,
    Mode,
    Severity,
    is_dib_folder,
    read_dib_frontmatter,
    walk_dib_tree,
)


def check_fm_40(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 40: Nested DIB treated as sidecar.

    A nested `*.dib/` is misclassified as Zone 2/3 sidecar of parent. Detection:
    a parent DIB.md references a child `.dib/` folder name in role-block as a
    durable companion / derived sidecar (instead of treating it as a namespace
    boundary). FAIL_HARD.

    Conservative detection: scan parent DIB.md for role-block references to a
    sibling `.dib/`-named file as `purpose-notes.md`-style companion role.
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        content = (dib_md.read_text(encoding="utf-8") if dib_md.exists() else "")
        # Find nested .dib/ folders
        for nested in dib_dir.iterdir() if dib_dir.is_dir() else []:
            if nested.is_dir() and nested.name.endswith(".dib"):
                # Look in parent DIB.md for the nested .dib/ being declared as a Zone 2/3 companion
                # Detection signal: name appears in a `role:` block context as `companion` / `derived` / `sidecar`
                nested_name = nested.name
                pattern = re.compile(
                    rf"```\s*\n[^`]*{re.escape(nested_name)}[^`]*role:\s*(companion|durable|derived|sidecar)",
                    re.IGNORECASE,
                )
                if pattern.search(content):
                    findings.append(Finding(
                        fm=40,
                        severity=Severity.FAIL_HARD,
                        path=dib_md,
                        message=f"Nested DIB {nested.name} classified as sidecar/companion in parent role block",
                        mode_dependent=False,
                        mode_default=Severity.FAIL_HARD,
                    ))
    return findings


def _resolve_descendant_dib(dib_dir: Path, ref: str) -> "Path | None":
    """Resolve a `Governing DIBs:` ref to the descendant `.dib/` folder it cites.

    Returns the cited DIB FOLDER (`.dib/`) iff the ref is a genuine descendant-as-
    authority violation under the 5-condition guard; otherwise None.

    The 5 conditions (ALL must hold to return a folder — else None):
      (1) ref RESOLVES to a filesystem target — an `@alias/`, a bare opaque label,
          or any non-path token is NOT a filesystem ref (those are FM 49/63's
          unresolved-ref job, never FM 41).
      (2) the resolved target EXISTS on disk.
      (3) it is a recognized DIB root — a `.dib/` folder containing DIB.md, OR a
          `DIB.md`/file LIVING INSIDE such a folder (a ref to `child.dib/DIB.md`
          cites the `child.dib/` DIB just as `child.dib/` does).
      (4) that `.dib/` folder is actually BENEATH the citing DIB's dir.
      (5) it is a distinct descendant (not the citing dir itself).

    Conditions (4)/(5) reproduce the prior `relative_to` descendant test; (1)-(3)
    are the new guard that stops unresolved aliases / bare labels / missing
    siblings from hard-failing as descendant-authority.
    """
    # (1) Must look like a filesystem path — never an alias or scheme/opaque label.
    if ref.startswith("@") or "://" in ref:
        return None
    try:
        ref_path = ((dib_dir / ref).resolve() if not ref.startswith("/")
                    else Path(ref).resolve())
    except OSError:
        return None
    # (2) Existence.
    if not ref_path.exists():
        return None
    # (3) Recognized DIB folder: the resolved target itself, or its enclosing
    #     `.dib/` folder when the ref points at a file inside one (e.g. DIB.md).
    if is_dib_folder(ref_path):
        dib_folder = ref_path
    elif is_dib_folder(ref_path.parent):
        dib_folder = ref_path.parent
    else:
        return None
    # (4)+(5) Must be a distinct descendant of the citing DIB's dir.
    citing = dib_dir.resolve()
    if dib_folder == citing:
        return None
    try:
        dib_folder.relative_to(citing)
    except ValueError:
        return None
    return dib_folder


def check_fm_41(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 41: Descendant cited as authority.

    A DIB cites a folder-nested descendant DIB as governing. FAIL_HARD.

    Detection: read each DIB.md's `governing_dibs` / `Governing DIBs:` field;
    resolve each citation through the 5-condition guard
    (`_resolve_descendant_dib`); FAIL only when the ref resolves to an EXISTING
    descendant `.dib/` folder beneath the citing DIB. Unresolved aliases / bare
    labels / missing siblings are NOT FM 41 — they belong to the unresolved-ref
    validators (FM 49 / 63), which keeps FM 41 free of the prior false positives.
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        # Find `Governing DIBs:` lines + citations
        gov_refs = _extract_governing_refs(content)
        for ref in gov_refs:
            dib_folder = _resolve_descendant_dib(dib_dir, ref)
            if dib_folder is None:
                continue  # not a genuine descendant-DIB violation
            rel = dib_folder.relative_to(dib_dir.resolve())
            findings.append(Finding(
                fm=41,
                severity=Severity.FAIL_HARD,
                path=dib_md,
                message=f"DIB cites descendant {rel} as governing authority",
                mode_dependent=False,
                mode_default=Severity.FAIL_HARD,
            ))
    return findings


def check_fm_42(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 42: Governance cycle.

    Governance graph contains a cycle. FAIL_HARD. Scope:
    T2 citation edges (`Governing DIBs:` references) only — T1 containment /
    T3 registry edges are not modeled here (docstring previously over-claimed
    the full T1+T2+T3 expanded graph).

    Detection: build adjacency map from DIB.md `Governing DIBs:` references;
    DFS to find cycles; report cycle path.
    """
    findings: List[Finding] = []
    # Build graph: dib_path → list of governing refs
    graph: dict = {}
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        refs = _extract_governing_refs(content)
        resolved_refs = []
        for ref in refs:
            try:
                ref_path = (dib_dir / ref).resolve() if not ref.startswith("/") else Path(ref).resolve()
                if ref_path.exists():
                    resolved_refs.append(ref_path)
            except OSError:
                pass
        graph[dib_dir.resolve()] = resolved_refs

    # DFS cycle detection
    WHITE, GRAY, BLACK = 0, 1, 2
    color = {node: WHITE for node in graph}
    cycle_path = []

    def dfs(node, path):
        if color.get(node) == GRAY:
            # Found cycle — extract it
            cycle_idx = path.index(node)
            cycle_path.extend(path[cycle_idx:] + [node])
            return True
        if color.get(node) == BLACK:
            return False
        color[node] = GRAY
        path.append(node)
        for neighbor in graph.get(node, []):
            if dfs(neighbor, path):
                return True
        path.pop()
        color[node] = BLACK
        return False

    for node in list(graph.keys()):
        if color[node] == WHITE:
            cycle_path.clear()
            if dfs(node, []):
                findings.append(Finding(
                    fm=42,
                    severity=Severity.FAIL_HARD,
                    path=cycle_path[0],
                    message=f"Governance cycle: {' → '.join(str(p.name) for p in cycle_path)}",
                    mode_dependent=False,
                    mode_default=Severity.FAIL_HARD,
                    extra={"cycle_path": [str(p) for p in cycle_path]},
                ))
                break  # Report first cycle; downstream tooling can rescan
    return findings


def check_fm_43(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 43: Cited DIB reparented.

    A governing citation treated as relocating the cited DIB into the citing
    DIB's local lineage instead of activating it in its native forest position.
    FAIL_HARD (or WARN ambiguous).

    Detection signal: a derived report or activation-overlay artifact shows
    cited DIB's "effective parent" rewritten to citing DIB. Conservative check:
    scan derived/effective-authority-report.md (if present) for reparenting.
    """
    findings: List[Finding] = []
    # Heuristic: check for derived reports that claim reparenting
    for report_path in tree_root.rglob("derived/effective-authority-report.md"):
        if not report_path.is_file():
            continue
        content = report_path.read_text(encoding="utf-8")
        # Reparenting signal: "reparent" / "relocated to" / "moved into" wording
        if re.search(r"\breparent(ed|ing)?\b|\brelocated\b|\bmoved\s+into\s+local", content, re.IGNORECASE):
            findings.append(Finding(
                fm=43,
                severity=Severity.WARN,  # ambiguous case → WARN
                path=report_path,
                message="Effective-authority report appears to reparent cited DIB",
                mode_dependent=True,
                mode_default=Severity.WARN,
            ))
    return findings


def check_fm_44(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 44: Implicit parent omitted.

    A nested child DIB's effective-authority context omits the nearest enclosing
    `.dib/` as implicit (T1) parent. FAIL_HARD.

    Detection: walk nested DIBs; for each, check that derived/effective-authority-
    report.md (if present) lists the enclosing `.dib/` parent as T1. If derived
    report absent, this check is skipped (no signal to flag).
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        # Find enclosing .dib/ parent (skip if dib_dir is the tree root level)
        parent_dib = _find_enclosing_dib(dib_dir, stop_at=tree_root)
        if parent_dib is None:
            continue  # no enclosing parent → no FM 44 possible
        report_path = dib_dir / "derived" / "effective-authority-report.md"
        if not report_path.exists():
            continue
        report_content = report_path.read_text(encoding="utf-8")
        # T1 should mention the parent_dib's name
        if parent_dib.name not in report_content:
            findings.append(Finding(
                fm=44,
                severity=Severity.FAIL_HARD,
                path=report_path,
                message=f"Implicit parent {parent_dib.name} omitted from effective-authority report",
                mode_dependent=False,
                mode_default=Severity.FAIL_HARD,
            ))
    return findings


def check_fm_45(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 45: Explicit parent erases implicit parent.

    A DIB with explicit `Governing DIBs:` references drops its implicit folder
    lineage from the effective-authority context without human-approved override.
    FAIL_HARD.

    Detection: when a DIB has `Governing DIBs:`, the effective-authority report
    must still list the implicit-parent (unless override marker present).
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        gov_refs = _extract_governing_refs(content)
        if not gov_refs:
            continue  # no explicit governing → no FM 45 possible
        # Check for human-approved override marker
        if re.search(r"^drop[_-]implicit[_-]parent[_-]override:\s*true", content, re.MULTILINE | re.IGNORECASE):
            continue  # explicit override present
        # Find enclosing parent
        parent_dib = _find_enclosing_dib(dib_dir, stop_at=tree_root)
        if parent_dib is None:
            continue
        report_path = dib_dir / "derived" / "effective-authority-report.md"
        if not report_path.exists():
            continue
        report_content = report_path.read_text(encoding="utf-8")
        if parent_dib.name not in report_content:
            findings.append(Finding(
                fm=45,
                severity=Severity.FAIL_HARD,
                path=report_path,
                message=f"Explicit Governing DIBs erased implicit parent {parent_dib.name} without override",
                mode_dependent=False,
                mode_default=Severity.FAIL_HARD,
            ))
    return findings


def check_fm_46(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 46: Single-sibling-governance smell.

    A DIB cites exactly one same-scope sibling as governing with no rationale
    marking the relationship lateral/temporary/cross-cutting. WARN — never auto-move.
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        gov_refs = _extract_governing_refs(content)
        if len(gov_refs) != 1:
            continue
        # Check if the single ref is a same-scope sibling (sibling .dib/ in parent of dib_dir)
        try:
            ref_path = (dib_dir / gov_refs[0]).resolve() if not gov_refs[0].startswith("/") else Path(gov_refs[0]).resolve()
        except OSError:
            continue
        if not ref_path.exists():
            continue
        if ref_path.parent == dib_dir.parent and ref_path != dib_dir:
            # Same-scope sibling — check for rationale
            if not re.search(r"\b(lateral|temporary|cross-cutting|supplemental|multi-parent)\b", content, re.IGNORECASE):
                findings.append(Finding(
                    fm=46,
                    severity=Severity.WARN,
                    path=dib_md,
                    message=f"Single-sibling governance smell: cites only {ref_path.name} with no rationale marker; consider nesting",
                    mode_dependent=False,
                    mode_default=Severity.WARN,
                ))
    return findings


def check_fm_56(tree_root: Path, mode: Mode) -> List[Finding]:
    """FM 56: Implicit structural parent changed due to folder move.

    A `.dib/` folder was moved and its T1 implicit parent now differs from the
    last-evaluated parent. INFO/WARN — NOT FAIL (move itself is valid).

    Detection: compare current physical parent against last-recorded parent in
    `derived/effective-authority-report.md` `stale_when` block.
    """
    findings: List[Finding] = []
    for dib_dir in walk_dib_tree(tree_root):
        report_path = dib_dir / "derived" / "effective-authority-report.md"
        if not report_path.exists():
            continue
        report_content = report_path.read_text(encoding="utf-8")
        # Heuristic: look for `last_implicit_parent:` and current physical parent
        m = re.search(r"^last_implicit_parent:\s*(\S+)", report_content, re.MULTILINE)
        if not m:
            continue
        last_parent = m.group(1)
        # Find current enclosing parent
        current_parent = _find_enclosing_dib(dib_dir, stop_at=tree_root)
        if current_parent is None:
            continue
        if current_parent.name != last_parent:
            findings.append(Finding(
                fm=56,
                severity=Severity.INFO,
                path=report_path,
                message=f"Implicit parent changed (was {last_parent}, now {current_parent.name}); recompute needed",
                mode_dependent=True,
                mode_default=Severity.INFO,
            ))
    return findings


# --- helpers ---

def _extract_governing_refs(dib_md_content: str) -> list:
    """Extract `Governing DIBs:` citations from DIB.md body or frontmatter.

    Handles:
    - Body one-line form:      `Governing DIBs: ref1, ref2`
    - Body multi-line block:   `Governing DIBs:` + indented `- ref` list
    - Body structured entry:   `  - ref: "@global/Foo"` (+ relation:/activation: sub-keys)
    - Legacy import form:      `Parent authority: <ref>`
    - Frontmatter inline list: `governing_dibs: [ref1, ref2]`
    - Frontmatter YAML list:   `governing_dibs:` + indented `- ref` list

    Covers all supported forms so DIBs using the standard multi-line body block
    list do not bypass FM 41/42/45.
    """
    refs: list = []
    _NULL = ("none", "[]", "(none)")

    def _add(item: str) -> None:
        item = item.strip().strip("'\"").strip()
        if item and item.lower() not in _NULL:
            refs.append(item)

    # Body one-line form: `Governing DIBs: ref1, ref2`. Horizontal-whitespace
    # only after the colon, and `(\S.*)` requires same-line content — so a
    # block-list header (`Governing DIBs:\n  - ...`) does NOT match here.
    for m in re.finditer(
        r"^Governing\s+DIBs?[ \t]*:[ \t]*(\S.*)$",
        dib_md_content,
        re.MULTILINE,
    ):
        for part in re.split(r"[,\s]+", m.group(1).strip()):
            _add(part)

    # Body multi-line block-list form (incl. structured `- ref:` entries).
    for m in re.finditer(
        r"^Governing\s+DIBs?[ \t]*:[ \t]*\n((?:[ \t]+\S.*\n?)+)",
        dib_md_content,
        re.MULTILINE,
    ):
        for line in m.group(1).splitlines():
            lm = re.match(r"[ \t]+-[ \t]+(.+)$", line)
            if not lm:
                continue  # relation:/activation: sub-key lines — skip
            item = lm.group(1).strip()
            ref_m = re.match(r"ref[ \t]*:[ \t]*(.+)$", item)
            if ref_m:
                item = ref_m.group(1).strip()
            _add(item)

    # Legacy `Parent authority: <ref>` form.
    for m in re.finditer(
        r"^Parent\s+authority[ \t]*:[ \t]*(\S.*)$",
        dib_md_content,
        re.MULTILINE | re.IGNORECASE,
    ):
        _add(m.group(1).strip())

    # Frontmatter form: `governing_dibs: [ref1, ref2]` or `governing_dibs:\n  - ref1`
    fm_match = re.match(r"^---\s*\n(.*?)\n---\s*\n", dib_md_content, re.DOTALL)
    if fm_match:
        fm = fm_match.group(1)
        list_inline = re.search(r"^governing_dibs\s*:\s*\[([^\]]+)\]", fm, re.MULTILINE)
        if list_inline:
            for part in re.split(r",", list_inline.group(1)):
                _add(part)
        # YAML-list form
        list_block = re.search(r"^governing_dibs\s*:\s*\n((?:\s+-\s+\S.*\n?)+)", fm, re.MULTILINE)
        if list_block:
            for line in list_block.group(1).splitlines():
                lm = re.match(r"\s+-\s+(\S+)", line)
                if lm:
                    _add(lm.group(1))
    return refs


def _find_enclosing_dib(dib_dir: Path, stop_at: Path) -> Path:
    """Find the nearest enclosing `.dib/` parent above `dib_dir`, stopping at `stop_at`."""
    p = dib_dir.parent
    stop = stop_at.resolve()
    while p.resolve() != stop:
        if p.name.endswith(".dib") and p != dib_dir:
            return p
        if p == p.parent:
            break
        p = p.parent
    return None
