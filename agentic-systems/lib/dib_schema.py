"""dib_schema.py — DIB file-contract schema enforcement (`dib_schema: dib.v1`).

Implements the missing-schema fallback, marker-writing contract, and
folderized-DIB schema policy.

# Authority

Governing behavior:
- 4-mode missing-schema fallback
- `dib_schema` marker and 4-mode policy
- Tool-created folderized DIBs MUST include `dib_schema: dib.v1`

# Authority disclaimer

This module is a thin state-machine implementation of the schema rules. The
governing doctrine wins on conflict. Behavior changes land in the doctrine
FIRST, then in this implementation.

# Public API

- `resolve_schema_mode(dib_path, validation_mode, dib_classification, newly_created=False) -> Severity`
- `set_schema_marker(dib_path, version: str = "dib.v1") -> None`
- `read_schema_marker(dib_path) -> Optional[str]`
- `Severity` enum (`acceptable`, `info_recommendation`, `warn`, `fail_hard`)
- `Mode` enum (`level_0`, `legacy_import`, `folderized_non_strict`, `strict_canonization`)
- `Classification` enum (`level_0`, `legacy_import`, `folderized`)

# The 4-mode fallback

| Mode                                              | Missing `dib_schema:` →     |
|---------------------------------------------------|-----------------------------|
| level_0 (human-read static DIB)                   | acceptable (no finding)    |
| legacy_import (flat .md DIB inspected by import)  | info_recommendation        |
| folderized_non_strict                             | warn                        |
| strict_canonization AND newly_created folderized  | fail_hard                   |

The mode is **caller-supplied** because callers know their context;
auto-detection of Level_0 vs Legacy_import is unreliable.

# Progressive enhancement posture

Operates at all Levels (0/1/2/3+) — schema enforcement is orthogonal to forests.yaml /
registry / providers. A Level-0 user with a single flat .md DIB receives `acceptable`;
a Level-3+ user in strict mode receives `fail_hard` if folderized + newly created +
schema absent. No coupling to paths.py / forests.yaml.

# Newly-created detection heuristic

A DIB is "newly created" iff:
  (a) version `v001` AND no prior `versions/` history; OR
  (b) caller-supplied `newly_created=True` flag.

Path (a) auto-detects; path (b) is the explicit override (e.g., `/dib create` calls
the resolver with `newly_created=True`).
"""

from __future__ import annotations

import enum
import re
from pathlib import Path
from typing import Optional, Union


# --- Enums ---

class Severity(enum.Enum):
    """Severity of a missing-schema finding."""

    ACCEPTABLE = "acceptable"           # no finding emitted
    INFO_RECOMMENDATION = "info_recommendation"  # importer MAY propose adding dib_schema
    WARN = "warn"                       # folderized non-strict; recoverable
    FAIL_HARD = "fail_hard"             # strict/canonization + newly-created folderized


class Mode(enum.Enum):
    """Validation mode supplied by caller (e.g., /dib validate)."""

    LEVEL_0 = "level_0"                            # human-read static DIB context
    LEGACY_IMPORT = "legacy_import"                # import-tool inspecting flat .md
    FOLDERIZED_NON_STRICT = "folderized_non_strict"  # default validation mode
    STRICT_CANONIZATION = "strict_canonization"    # pre-merge / release validation


class Classification(enum.Enum):
    """DIB classification supplied by caller."""

    LEVEL_0 = "level_0"           # flat .md, human-read, no metadata
    LEGACY_IMPORT = "legacy_import"  # flat legacy DIB being inspected by import tool
    FOLDERIZED = "folderized"     # .dib/ folder with DIB.md inside


# --- Public API: resolver ---

def resolve_schema_mode(
    dib_path: Union[str, Path],
    validation_mode: Mode,
    dib_classification: Classification,
    newly_created: bool = False,
) -> Severity:
    """Resolve the severity of a missing `dib_schema:` finding.

    Args:
        dib_path: path to the DIB (flat .md or folder containing DIB.md). Used
            for newly-created auto-detection when `newly_created=False` and the
            classification is Folderized.
        validation_mode: caller-supplied validation mode.
        dib_classification: caller-supplied DIB classification.
        newly_created: explicit override for "newly created" detection. When
            False, the function consults filesystem state for criterion (a):
            version `v001` + no `versions/` history.

    Returns:
        Severity indicating how a missing `dib_schema:` should be treated.

    Per the 4-mode table:
        - Classification=LEVEL_0 (regardless of mode) → ACCEPTABLE
        - Classification=LEGACY_IMPORT (regardless of mode) → INFO_RECOMMENDATION
        - Classification=FOLDERIZED + mode!=STRICT_CANONIZATION → WARN
        - Classification=FOLDERIZED + mode=STRICT_CANONIZATION + newly_created → FAIL_HARD
        - Classification=FOLDERIZED + mode=STRICT_CANONIZATION + !newly_created → WARN
          (rationale: a pre-v4.0 folderized DIB that predates the schema is recoverable;
          strict/canonization escalation only on newly-created DIBs)
    """
    # Level_0 — acceptable regardless of mode
    if dib_classification == Classification.LEVEL_0:
        return Severity.ACCEPTABLE

    # Legacy import — info-recommendation regardless of mode
    if dib_classification == Classification.LEGACY_IMPORT:
        return Severity.INFO_RECOMMENDATION

    # Folderized branch
    if dib_classification == Classification.FOLDERIZED:
        # Determine newly-created via either caller-supplied flag OR auto-detect
        is_new = newly_created or _detect_newly_created(Path(dib_path))

        if validation_mode == Mode.STRICT_CANONIZATION and is_new:
            return Severity.FAIL_HARD
        # All other folderized cases → WARN (pre-existing folderized DIBs
        # missing schema are WARN-recoverable in non-strict modes; strict-but-not-
        # newly-created is also WARN since the absence reflects older history,
        # not new-DIB negligence)
        return Severity.WARN

    raise ValueError(f"unknown classification: {dib_classification}")


# --- Public API: marker write ---

def set_schema_marker(dib_path: Union[str, Path], version: str = "dib.v1") -> None:
    """Write `dib_schema: dib.v1` into a folderized DIB's frontmatter envelope.

    `/dib create` always sets this marker for folderized DIBs; tool-created
    folderized DIBs MUST include it.

    Args:
        dib_path: path to the .dib/ folder OR the DIB.md file directly. If a
            folder is passed, the function writes to `<folder>/DIB.md`.
        version: schema version literal. Default `dib.v1`; no `dib_v1` or other
            variants.

    Raises:
        FileNotFoundError: if the DIB.md file does not exist.
        ValueError: if `version` is not `dib.v1` (defensive; future `dib.v2`
            handling is out of scope here).
    """
    if version != "dib.v1":
        raise ValueError(
            f"unsupported schema version: {version!r} (this release ships only dib.v1; "
            "future dib.v2 introduction is out of scope here)"
        )

    dib_md = _resolve_dib_md(dib_path)
    if not dib_md.exists():
        raise FileNotFoundError(f"DIB.md not found at {dib_md}")

    content = dib_md.read_text(encoding="utf-8")
    new_content = _set_frontmatter_field(content, "dib_schema", version)
    dib_md.write_text(new_content, encoding="utf-8")


# --- Public API: marker read ---

def read_schema_marker(dib_path: Union[str, Path]) -> Optional[str]:
    """Read `dib_schema:` value from a DIB's frontmatter envelope.

    Args:
        dib_path: path to .dib/ folder OR DIB.md file OR flat .md file.

    Returns:
        The schema version value (e.g., `"dib.v1"`) if present; None if absent.

    Position in the frontmatter is conventional, not load-bearing:
    the function searches the entire YAML frontmatter envelope (between `---`
    delimiters) for `dib_schema:` regardless of position.
    """
    dib_md = _resolve_dib_md(dib_path)
    if not dib_md.exists():
        return None

    content = dib_md.read_text(encoding="utf-8")
    return _read_frontmatter_field(content, "dib_schema")


# --- Internal helpers ---

def _resolve_dib_md(dib_path: Union[str, Path]) -> Path:
    """Resolve a `.dib/` folder path or DIB.md file path to the actual DIB.md path.

    If `dib_path` is a folder ending in `.dib`, returns `<folder>/DIB.md`.
    Otherwise returns the path as-is (assumed to be DIB.md or a flat .md).
    """
    p = Path(dib_path).expanduser()
    if p.is_dir() and p.name.endswith(".dib"):
        return p / "DIB.md"
    return p


def _detect_newly_created(dib_path: Path) -> bool:
    """Auto-detect "newly created" status.

    Returns True iff:
        - DIB.md has version `v001` (or `version: v001` in frontmatter), AND
        - the containing `.dib/` folder has no `versions/` subfolder OR an empty one.

    For flat DIBs (no `.dib/` folder), always returns False (newly-created is a
    folderized-only concept).
    """
    dib_md = _resolve_dib_md(dib_path)
    if not dib_md.exists():
        return False

    # Find the .dib/ folder (the parent of DIB.md, or `dib_path` itself if a folder)
    p = Path(dib_path).expanduser()
    if p.is_dir() and p.name.endswith(".dib"):
        dib_folder = p
    elif dib_md.parent.name.endswith(".dib"):
        dib_folder = dib_md.parent
    else:
        return False  # flat .md DIB — not folderized; newly-created N/A

    # Criterion: versions/ absent or empty
    versions_dir = dib_folder / "versions"
    if versions_dir.exists() and any(versions_dir.iterdir()):
        return False

    # Criterion: DIB.md has version v001
    content = dib_md.read_text(encoding="utf-8")
    version_value = _read_frontmatter_field(content, "version")
    if version_value == "v001" or version_value == "v0.0.1":
        return True

    # Fallback: look in body for `version: v001` (some DIB authoring conventions
    # place version in body section rather than frontmatter)
    if re.search(r"^version:\s*v0?0?1\b", content, re.MULTILINE):
        return True

    return False


def _read_frontmatter_field(content: str, field: str) -> Optional[str]:
    """Read a field value from a YAML frontmatter envelope.

    YAML frontmatter is delimited by `---` lines at the top of the file:

        ---
        id: my-dib
        type: dib
        dib_schema: dib.v1
        ---

        # body content
        ...

    Returns the field value (string) or None if frontmatter absent / field absent.
    """
    fm = _extract_frontmatter(content)
    if fm is None:
        return None
    # Search line-by-line for `<field>:`
    pattern = re.compile(rf"^\s*{re.escape(field)}\s*:\s*(.*)$", re.MULTILINE)
    m = pattern.search(fm)
    if not m:
        return None
    value = m.group(1).strip()
    # Strip quotes if present
    if (value.startswith('"') and value.endswith('"')) or (value.startswith("'") and value.endswith("'")):
        value = value[1:-1]
    return value


def _set_frontmatter_field(content: str, field: str, value: str) -> str:
    """Set (or update) a field in the YAML frontmatter envelope.

    If frontmatter envelope is absent, prepends one with `<field>: <value>` as
    the sole field. If field exists, updates the value. If field absent but
    envelope exists, inserts the field at the end of the envelope (preserving
    other fields).

    Returns the modified content.
    """
    fm = _extract_frontmatter(content)
    if fm is None:
        # No envelope — prepend one
        envelope = f"---\n{field}: {value}\n---\n\n"
        return envelope + content

    # Envelope present — update or insert field
    pattern = re.compile(rf"^(\s*){re.escape(field)}(\s*):(.*)$", re.MULTILINE)
    if pattern.search(fm):
        # Field exists → update value
        new_fm = pattern.sub(rf"\g<1>{field}\g<2>: {value}", fm)
    else:
        # Field absent → insert at end of envelope (before closing ---)
        new_fm = fm.rstrip() + f"\n{field}: {value}\n"

    # Splice new_fm back into content
    return _replace_frontmatter(content, new_fm)


def _extract_frontmatter(content: str) -> Optional[str]:
    """Extract the YAML frontmatter envelope from content, or None if absent.

    Returns the frontmatter body (between the `---` delimiters, excluding the
    delimiters themselves).
    """
    # Frontmatter MUST start at line 1 with `---`
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", content, re.DOTALL)
    if not m:
        return None
    return m.group(1)


def _replace_frontmatter(content: str, new_fm: str) -> str:
    """Replace the existing frontmatter envelope with new_fm content."""
    new_fm = new_fm.strip("\n")
    return re.sub(
        r"^---\s*\n.*?\n---\s*\n",
        f"---\n{new_fm}\n---\n",
        content,
        count=1,
        flags=re.DOTALL,
    )
