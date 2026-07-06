"""Validators core — Finding dataclass + Severity + Mode + helpers.

# Authority

Governing behavior:
- Per-FM validator surface, including FM 37/39 and FM 40+
- Required validation touchpoints
- Progressive enhancement across Levels 0-3+

# Public surface

- `Finding` dataclass — per-FM validator output
- `Severity` enum — FAIL_HARD / WARN / INFO / PASS
- `Mode` enum — level_0 / level_1_2 / level_3plus / strict / canonization / legacy_import
- `read_dib_frontmatter()` — minimal YAML envelope reader
- `walk_dib_tree()` — depth-first walker respecting recursion-stop

# Determinism contract

All validators MUST produce the same output for the same input. No timestamps,
no random hashing, no LRU caches that drift output. /auto-evals depends on this.

# Non-mutation contract

Validators read; they do NOT mutate. Mutation is `/dib repair` / `gate-cleanup` /
heal-tool territory.
"""

from __future__ import annotations

import enum
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union


# --- Severity enum ---

class Severity(enum.Enum):
    """Severity of a per-FM finding."""

    FAIL_HARD = "fail_hard"  # blocking violation
    WARN = "warn"            # hygiene / recoverable / mode-dependent escalation
    INFO = "info"            # informational / advisory
    PASS = "pass"            # no finding (validator returned cleanly)


# --- Mode enum ---

class Mode(enum.Enum):
    """Validation mode — per-FM severity escalation key.

    Caller-supplied (`--strict` flag overrides; absent flag with forests.yaml →
    level_3plus; absent without registry → level_0; explicit strict marker in
    DIB → strict_canonization).

    Strict + canonization are distinct modes; most FMs escalate identically,
    while FM 47 is canonization-only.
    """

    LEVEL_0 = "level_0"                # human-read; no registry
    LEVEL_1_2 = "level_1_2"            # opaque-label tolerance per §16.6
    LEVEL_3PLUS = "level_3plus"        # default validation mode
    STRICT = "strict"                  # pre-merge validation
    CANONIZATION = "canonization"      # release-tag creation
    LEGACY_IMPORT = "legacy_import"    # import-tool inspecting flat DIB


# --- Finding dataclass ---

@dataclass(frozen=True)
class Finding:
    """Per-FM validator finding — structured output.

    Attributes:
        fm: FM number (40-68; 39 for cached-read recognizer).
        severity: resolved Severity for this finding (mode-aware).
        path: absolute path to the artifact that triggered the FM.
        message: human-readable description (terse; one sentence ideally).
        mode_dependent: whether this FM has mode-dependent severity escalation.
        mode_default: the default severity (non-strict-mode baseline).
        sub_case: optional sub-case identifier (e.g., "37a", "37b", "37c" for FM 37).
        extra: optional mapping of additional context (e.g., {"cycle_path": [...]} for FM 42).
    """

    fm: int
    severity: Severity
    path: Path
    message: str
    mode_dependent: bool = False
    mode_default: Severity = Severity.WARN
    sub_case: Optional[str] = None
    extra: dict = field(default_factory=dict)


# --- Helpers ---

def read_dib_frontmatter(dib_md_path: Path) -> dict:
    """Read YAML frontmatter envelope from a DIB.md file.

    Returns a dict of field→value pairs. Empty dict if no envelope or file missing.

    Minimal YAML parser matching paths.py's no-PyYAML-dependency fallback.
    Handles: `key: value` lines + quoted/unquoted scalars. Does NOT handle
    nested structures, lists, or multi-line values.
    """
    if not dib_md_path.exists():
        return {}
    content = dib_md_path.read_text(encoding="utf-8")
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
    if not m:
        return {}
    envelope = m.group(1)
    result = {}
    for line in envelope.splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        key = key.strip()
        value = value.strip()
        # Strip quotes
        if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        if key:
            result[key] = value
    return result


def find_managed_block(content: str) -> Optional[tuple[int, int]]:
    """Locate a DIB-TREE-GATE managed block in content.

    Returns (start, end) for the block including markers, or None.
    Matches the heal-tool's logic (kept in sync but in-process for validators).
    """
    begin_re = re.compile(r"<!--\s*BEGIN DIB-TREE-GATE.*?-->", re.DOTALL)
    end_re = re.compile(r"<!--\s*END DIB-TREE-GATE\s*-->")
    begin_match = begin_re.search(content)
    if not begin_match:
        return None
    end_match = end_re.search(content, begin_match.start())
    if not end_match:
        return None
    return (begin_match.start(), end_match.end())


def walk_dib_tree(tree_root: Path, registered_roots: Optional[set[Path]] = None) -> list[Path]:
    """Walk a tree, returning all `.dib/` folders, respecting recursion-stop.

    Args:
        tree_root: root path to walk.
        registered_roots: set of separately-registered tree roots.
            If a `.dib/` is in this set and != tree_root, it's skipped (recursion-stop).

    Returns:
        List of .dib/ Path objects (depth-first; excludes separately-registered children).
    """
    registered_roots = registered_roots or set()
    result = []
    if not tree_root.exists():
        return result
    tree_root_resolved = tree_root.resolve()
    # `rglob("*.dib")` does not yield the starting directory itself. When
    # `tree_root` IS a standalone `.dib/` folder (the FM 66 standalone-DIB
    # INFO pattern — a user registering a single DIB as a tree root), include it
    # explicitly so its in-DIB checks are not silently skipped.
    if is_dib_folder(tree_root):
        result.append(tree_root)
    for dib_dir in sorted(tree_root.rglob("*.dib")):
        if not dib_dir.is_dir():
            continue
        try:
            resolved = dib_dir.resolve()
        except OSError:
            continue
        # Skip separately-registered nested children (but include the tree_root itself if registered)
        if resolved in registered_roots and resolved != tree_root_resolved:
            continue
        result.append(dib_dir)
    return result


def is_dib_folder(path: Path) -> bool:
    """True if `path` is a folderized DIB (`.dib/` folder containing DIB.md)."""
    return path.is_dir() and path.name.endswith(".dib") and (path / "DIB.md").exists()


def strip_one_quote_layer(value: str) -> str:
    """Strip exactly ONE matched surrounding quote pair from `value` (idempotent-safe).

    A YAML scalar key parsed shallowly (`load_forests_yaml`'s `aliases:` /
    `providers:` branches use `partition(":")` and keep the key verbatim) can
    arrive QUOTED — e.g. the shipped `forests.yaml` declares `"@organization/":`,
    so the stored alias key is the literal 14-char string `"@organization/"`
    (quotes included). `normalize_alias_key` then strips `@`/`/` from the OUTSIDE
    of those quotes and never reaches the inner token, so a quoted alias key and
    an unquoted DIB-body alias prefix build two different normalized views.

    This strips one balanced `"..."` or `'...'` layer (only when both edges are
    the SAME quote char and length ≥ 2) so the inner token is exposed before
    `@`/`/` normalization. Stripping ONE layer (not `.strip("\"'")`) preserves an
    intentional interior quote and is safe on already-unquoted input.

    This provides a shared quoted-alias reconciliation view.
    """
    value = value.strip()
    if len(value) >= 2 and value[0] in "\"'" and value[-1] == value[0]:
        return value[1:-1].strip()
    return value


def normalize_alias_key(key: str) -> str:
    """Normalize an alias key / alias-prefix / tree-name for shape-insensitive compare.

    Real `forests.yaml` alias keys carry both the `@` prefix and a trailing `/`
    (e.g. `@global/`) and MAY be quoted in
    the source YAML (`"@organization/":`). Alias prefixes derived from DIB-body
    refs (`@global/Engineering`.split("/")[0] -> `@global`) and bare tree-root
    names (`global`) carry neither quote layer nor `@`/`/`. Stripping one quote
    layer FIRST, then both `@`/`/` ends, makes comparisons across all these
    shapes free of false positives / false negatives.

    This supports shared quoted-key normalization.
    """
    return strip_one_quote_layer(key).lstrip("@").rstrip("/")


def build_alias_view(forests_data: dict) -> set:
    """Build the ONE shared normalized resolvable-alias view from forests data.

    Returns the union of normalized `aliases:` keys AND registered tree names —
    the single source of truth for "is this `@scope/` prefix resolvable?". Both
    explicit alias keys and tree names are normalized via `normalize_alias_key`
    (quote-layer-aware), so a quoted alias key (`"@organization/"`), an unquoted
    alias key (`@global/`), a tree name (`organization`), and a DIB-body alias
    prefix (`@organization`) all collapse to one comparable token.

    A registered tree name auto-aliases via its `root:` and is folded in here so
    FM 49 / FM 63 share exactly this view instead of each rebuilding their own.

    This shared quoted-alias view replaces separate ad-hoc views.
    """
    forests = forests_data or {}
    aliases = forests.get("aliases", {}) or {}
    trees = forests.get("trees", {}) or {}
    return ({normalize_alias_key(k) for k in aliases}
            | {normalize_alias_key(k) for k in trees})


def tree_name_view(forests_data: dict) -> set:
    """Build the normalized registered-tree-name view (FM 68's collision target).

    Separate from `build_alias_view` because FM 68 must compare each EXPLICIT
    alias key against tree NAMES only (an alias overlapping a tree name is the
    collision it flags) — folding the alias keys back in would make every alias
    trivially "collide" with itself. Quote-layer-aware via `normalize_alias_key`.

    Shared tree-name view.
    """
    trees = (forests_data or {}).get("trees", {}) or {}
    return {normalize_alias_key(t) for t in trees}


def safe_read(path: Path) -> Optional[str]:
    """Read file text safely; return None if unreadable."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def load_forests_yaml(forests_yaml_path: Path) -> dict:
    """Minimal forests.yaml parser — returns dict with `trees` / `aliases` / `providers` keys.

    Returns empty dict if file absent or malformed. Distinguishes absent
    (returns {}) from malformed (returns {"_malformed": True} + partial data).
    """
    if not forests_yaml_path.exists():
        return {}
    text = safe_read(forests_yaml_path)
    if text is None:
        return {"_malformed": True}

    # Top-level keys we care about
    result = {"trees": {}, "aliases": {}, "providers": {}}
    current_top = None
    current_tree = None
    in_block = False

    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Top-level (no indent + ends with :)
        if not line.startswith(" ") and not line.startswith("\t") and stripped.endswith(":"):
            current_top = stripped[:-1]
            current_tree = None
            in_block = (current_top in result)
            continue
        if not in_block:
            continue
        indent = len(line) - len(line.lstrip())
        if current_top == "trees":
            if indent == 2 and stripped.endswith(":"):
                current_tree = stripped[:-1]
                result["trees"][current_tree] = {}
                continue
            if indent >= 4 and ":" in stripped and current_tree:
                key, _, value = stripped.partition(":")
                key = key.strip()
                value = value.strip()
                if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
                    value = value[1:-1]
                # Coerce booleans
                if value.lower() == "true":
                    value = True
                elif value.lower() == "false":
                    value = False
                # Handle nested metadata
                if key == "metadata" and not value:
                    result["trees"][current_tree]["metadata"] = {}
                else:
                    if "metadata" in result["trees"][current_tree] and indent >= 6:
                        result["trees"][current_tree]["metadata"][key] = value
                    else:
                        result["trees"][current_tree][key] = value
        elif current_top == "aliases":
            if indent == 2 and ":" in stripped:
                key, _, value = stripped.partition(":")
                result["aliases"][key.strip()] = value.strip()
        elif current_top == "providers":
            if indent == 2 and ":" in stripped:
                key, _, value = stripped.partition(":")
                result["providers"][key.strip()] = value.strip()
    return result


def registered_root_paths(forests_data: dict) -> set[Path]:
    """Extract the set of registered tree-root absolute Paths from parsed forests data."""
    roots: set[Path] = set()
    for name, tree in forests_data.get("trees", {}).items():
        if tree.get("registered") is True:
            root_str = tree.get("root", "")
            if root_str:
                try:
                    roots.add(Path(root_str).expanduser().resolve())
                except OSError:
                    pass
    return roots
