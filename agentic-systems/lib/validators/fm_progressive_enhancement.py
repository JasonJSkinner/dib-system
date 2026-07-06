"""Progressive-enhancement validators — FM 48 / 49 / 62 / 63 + FM 67.

Progressive enhancement intent is locked: these validators preserve lower
levels and only escalate when resolution is required.

These FMs are WARN-default at Levels 0-2; FAIL only in strict/canonization
where resolution is required.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import List, Optional

from .core import (
    Finding,
    Mode,
    Severity,
    build_alias_view,
    load_forests_yaml,
    normalize_alias_key,
    safe_read,
    walk_dib_tree,
)


def check_fm_48(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 48: Scope-attached governing DIB referenced, no registry installed.

    A DIB references an ambient / scope-attached governing DIB but no forests.yaml
    registry is installed. WARN — opaque label, not invalidity.
    """
    findings: List[Finding] = []
    if forests_data is not None and forests_data.get("trees"):
        return findings  # Registry installed — FM 48 N/A
    # Registry absent: scan DIBs for @scope/ references
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        if re.search(r"@[\w-]+/", content):
            findings.append(Finding(
                fm=48,
                severity=Severity.WARN,
                path=dib_md,
                message="Scope-attached governing DIB reference (@scope/...) but no forests.yaml installed (Level 0)",
                mode_dependent=False,
                mode_default=Severity.WARN,
            ))
    return findings


def _clean_ref(ref: str) -> str:
    """Strip whitespace and surrounding quotes from a raw reference."""
    ref = ref.strip()
    if len(ref) >= 2 and ref[0] in "\"'" and ref[-1] == ref[0]:
        ref = ref[1:-1].strip()
    # A whole-list inline quote (`"@global/A, @project/B"`) splits into tokens
    # with a STRAY single-edge quote (`"@global/A`, `@project/B"`). Quote
    # chars are never valid inside a DIB ref, so stripping edge quotes is safe and
    # idempotent; internal apostrophes in paths are preserved (only edges stripped).
    ref = ref.strip("\"'")
    return ref


# Sentinel tokens meaning "no governing DIB" — never treated as a real reference.
# `-` is included defensively: it is the phantom token the pre-remediation FM 49
# extractor produced from a markdown bullet.
_NONE_REF_TOKENS = {"none", "[]", "n/a", "-"}


def _extract_governing_refs(content: str) -> List[str]:
    """Extract `Governing DIBs:` references — inline AND markdown block-list forms.

    Canonical formats accepted:

      Inline:      ``Governing DIBs: @global/Foo, @project/Bar``
      Block-list:  ``Governing DIBs:`` then one ``  - <ref>`` line per reference
      None:        ``Governing DIBs: none``

    Parsing is LINE-BASED on purpose. The pre-remediation extractor used
    ``re.finditer(r"^Governing\\s+DIBs?\\s*:\\s*(.+)$", content, re.MULTILINE)``;
    because ``\\s`` matches newlines, the ``\\s*`` after the colon swallowed a
    block-list field's line break and ``(.+)`` captured the first ``- `` bullet
    line — splitting the bare ``-`` into a phantom governing reference and
    missing every list item after the first.
    """
    refs: List[str] = []
    lines = content.splitlines()
    n = len(lines)
    i = 0
    while i < n:
        m = re.match(r"^\s*Governing\s+DIBs?\s*:\s*(.*)$", lines[i])
        if not m:
            i += 1
            continue
        inline = re.split(r"\s+#", m.group(1).strip())[0].strip()
        if inline:
            # Inline form — comma / whitespace separated on the same line.
            for token in re.split(r"[,\s]+", inline):
                ref = _clean_ref(token)
                if ref and ref.lower() not in _NONE_REF_TOKENS:
                    refs.append(ref)
            i += 1
            continue
        # Bare ``Governing DIBs:`` — read the contiguous markdown block-list.
        j = i + 1
        while j < n:
            bm = re.match(r"^\s*-\s+(.+)$", lines[j])
            if bm:
                ref = _clean_ref(re.split(r"\s+#", bm.group(1))[0])
                if ref and ref.lower() not in _NONE_REF_TOKENS:
                    refs.append(ref)
                j += 1
                continue
            # NIT-1: a blank line or a full-line ``#`` comment BETWEEN bullets must
            # NOT truncate the list (docstring: parse EVERY list item). Skip it and
            # keep scanning; terminate ONLY on a real non-blank, non-comment,
            # non-bullet content line (e.g. resuming prose).
            stripped = lines[j].strip()
            if not stripped or stripped.startswith("#"):
                j += 1
                continue
            break
        i = j
    return refs


def check_fm_49(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 49: Human-authored governing reference unresolved.

    A `Governing DIBs:` ref cannot be resolved by the installed resolver.
    WARN at Levels 0-2 (opaque label valid); FAIL in strict/canonization.

    Registry behavior:
      - a registered tree name auto-aliases via its root, so `trees:` keys
        join the resolvable-alias set (a `@<tree-name>/...` ref resolves cleanly).
      - `Governing DIBs:` is parsed in both the inline and the markdown
        block-list forms via `_extract_governing_refs` (no phantom `-`).
    """
    findings: List[Finding] = []
    # Consume the ONE shared normalized alias view (explicit `aliases:` keys ∪
    # registered tree names, all quote-layer-aware). Tree-name auto-aliasing is
    # folded into `build_alias_view`.
    alias_keys = build_alias_view(forests_data)
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        for ref in _extract_governing_refs(content):
            if ref.startswith("@"):
                # Alias reference — compare shape-insensitively (F1): real
                # forests.yaml alias keys carry the `@` prefix and trailing `/`.
                prefix = ref.split("/")[0]
                if normalize_alias_key(prefix) not in alias_keys:
                    severity = (Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION)
                                else Severity.WARN)
                    findings.append(Finding(
                        fm=49,
                        severity=severity,
                        path=dib_md,
                        message=f"Governing reference {ref!r} unresolved by registry alias",
                        mode_dependent=True,
                        mode_default=Severity.WARN,
                    ))
            else:
                # Relative-path or absolute ref
                try:
                    ref_path = ((dib_dir / ref).resolve() if not ref.startswith("/")
                                else Path(ref).resolve())
                    if not ref_path.exists():
                        severity = (Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION)
                                    else Severity.WARN)
                        findings.append(Finding(
                            fm=49,
                            severity=severity,
                            path=dib_md,
                            message=f"Governing reference {ref!r} unresolved (path not found)",
                            mode_dependent=True,
                            mode_default=Severity.WARN,
                        ))
                except OSError:
                    pass
    return findings


def check_fm_62(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 62: Unknown deferral URI scheme.

    A deferral / governing ref uses a URI scheme not in `forests.yaml` `providers:`.
    WARN unless strict / canonization mode requires resolved status.
    """
    findings: List[Finding] = []
    providers = (forests_data or {}).get("providers", {})
    # Known built-in schemes
    known = set(providers.keys()) | {"manual", "github", "deferrals", "https", "http"}
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        for m in re.finditer(r"\b([a-z][a-z0-9_-]*)://", content):
            scheme = m.group(1)
            if scheme not in known:
                severity = (Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION)
                            else Severity.WARN)
                findings.append(Finding(
                    fm=62,
                    severity=severity,
                    path=dib_md,
                    message=f"Unknown deferral URI scheme: {scheme}://",
                    mode_dependent=True,
                    mode_default=Severity.WARN,
                ))
    return findings


def check_fm_63(tree_root: Path, mode: Mode, forests_data: dict = None) -> List[Finding]:
    """FM 63: Forest alias resolver warning.

    An `@<scope>/...` alias cannot be resolved (no `aliases:` entry, or no
    registry installed). WARN at Levels 0-2 (opaque label valid); FAIL in strict.

    A registered tree name auto-aliases via its root, so `trees:` keys join
    the resolvable-alias set.
    """
    findings: List[Finding] = []
    # Consume the ONE shared normalized alias view (same source of truth as
    # FM 49 / FM 68): explicit `aliases:` keys ∪ registered tree names, all
    # quote-layer-aware, with tree-name auto-aliasing folded in.
    alias_keys = build_alias_view(forests_data)
    for dib_dir in walk_dib_tree(tree_root):
        dib_md = dib_dir / "DIB.md"
        if not dib_md.exists():
            continue
        content = dib_md.read_text(encoding="utf-8")
        for m in re.finditer(r"@([\w-]+)/[^\s,]*", content):
            # Compare shape-insensitively (F1): real forests.yaml alias keys
            # carry both the `@` prefix and a trailing `/`.
            prefix = "@" + m.group(1)
            if normalize_alias_key(prefix) not in alias_keys:
                severity = (Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION)
                            else Severity.WARN)
                findings.append(Finding(
                    fm=63,
                    severity=severity,
                    path=dib_md,
                    message=f"Forest alias {prefix} unresolved",
                    mode_dependent=True,
                    mode_default=Severity.WARN,
                ))
    return findings


# FM 67 schema-version awareness.
_SCHEMA_VERSION_CURRENT = "forests.v4"
_SCHEMA_VERSIONS_DEPRECATED = frozenset({"forests.v3"})


def _extract_schema_version(text: str) -> Optional[str]:
    """Return the top-level `schema_version:` value from raw forests.yaml text.

    Returns the value string, or ``None`` if the field is absent. Only a genuine
    top-level (column-0, uncommented) ``schema_version:`` key counts — a mention
    inside a comment block does NOT register the field as present.
    """
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        m = re.match(r"^schema_version\s*:\s*(.*)$", line)
        if not m:
            continue
        value = re.split(r"\s+#", m.group(1).strip())[0].strip()
        if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
            value = value[1:-1].strip()
        return value or None
    return None


def check_fm_67(tree_root: Path, mode: Mode, forests_yaml_path: Path = None) -> List[Finding]:
    """FM 67: ForestRegistryMalformed — graceful 3-way severity.

    Distinguishes genuine malformation (FAIL_HARD) from a sound-but-legacy
    registry that merely lacks the `schema_version:` stamp (WARN + heal-nudge),
    and adds schema-version value-awareness. A legacy registry gets a clear,
    automatable path forward, never a bare hard fail.

      - unreadable, OR no `trees:` block      -> FAIL_HARD (genuine malformation)
      - valid `trees:`, no `schema_version:`  -> WARN + heal-nudge (legacy registry)
      - `schema_version:` present:
          * forests.v4 (current)              -> pass
          * known-deprecated (forests.v3)     -> WARN + compat-read + migrate
          * unrecognized value                -> WARN (level_3plus);
                                                 FAIL_HARD (strict / canonization)
    """
    findings: List[Finding] = []
    if forests_yaml_path is None:
        # No registry path supplied — nothing for FM 67 to inspect.
        return findings
    if not forests_yaml_path.exists():
        return findings  # Absent → ForestRegistryAbsent, not FM 67

    data = load_forests_yaml(forests_yaml_path)
    text = safe_read(forests_yaml_path)

    # (1a) Unreadable → genuine malformation.
    if data.get("_malformed") is True or text is None:
        findings.append(Finding(
            fm=67,
            severity=Severity.FAIL_HARD,
            path=forests_yaml_path,
            message="forests.yaml is structurally malformed (unreadable as registry)",
            mode_dependent=False,
            mode_default=Severity.FAIL_HARD,
        ))
        return findings

    # (1b) No top-level `trees:` block → not a registry at all.
    if not re.search(r"^trees\s*:", text, re.MULTILINE):
        findings.append(Finding(
            fm=67,
            severity=Severity.FAIL_HARD,
            path=forests_yaml_path,
            message="forests.yaml missing required `trees:` block (malformed registry)",
            mode_dependent=False,
            mode_default=Severity.FAIL_HARD,
        ))
        return findings

    # `trees:` present → the registry is structurally sound. Every remaining
    # finding is at most WARN — a sound registry is never hard-failed over a
    # version-stamp issue (backward-compat ownership).
    schema_version = _extract_schema_version(text)

    # (2) Sound registry, no schema_version stamp → legacy / pre-versioning.
    if schema_version is None:
        findings.append(Finding(
            fm=67,
            severity=Severity.WARN,
            path=forests_yaml_path,
            message=("forests.yaml has a valid `trees:` block but no `schema_version:` "
                     f"stamp — legacy (pre-versioning) registry; heal it by adding "
                     f"`schema_version: {_SCHEMA_VERSION_CURRENT}` at the top of the file"),
            mode_dependent=False,
            mode_default=Severity.WARN,
        ))
        return findings

    # (3) schema_version present → value-awareness.
    if schema_version == _SCHEMA_VERSION_CURRENT:
        return findings  # known-current → pass

    if schema_version in _SCHEMA_VERSIONS_DEPRECATED:
        findings.append(Finding(
            fm=67,
            severity=Severity.WARN,
            path=forests_yaml_path,
            message=(f"forests.yaml declares deprecated schema_version {schema_version!r} "
                     f"— readable via backward-compat; migrate to "
                     f"`schema_version: {_SCHEMA_VERSION_CURRENT}`"),
            mode_dependent=False,
            mode_default=Severity.WARN,
        ))
        return findings

    # Unrecognized value → WARN at level_3plus; FAIL_HARD in strict / canonization
    # (family-consistent with FM 49 / 50 / 63 / 68 mode escalation).
    severity = (Severity.FAIL_HARD if mode in (Mode.STRICT, Mode.CANONIZATION)
                else Severity.WARN)
    findings.append(Finding(
        fm=67,
        severity=severity,
        path=forests_yaml_path,
        message=(f"forests.yaml declares unrecognized schema_version {schema_version!r} "
                 f"(current: {_SCHEMA_VERSION_CURRENT})"),
        mode_dependent=True,
        mode_default=Severity.WARN,
    ))
    return findings
