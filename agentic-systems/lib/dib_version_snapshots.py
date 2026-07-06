"""DIB version snapshot helper.

Utilities for the `DIB.md` / `versions/vNNN.md` invariant: snapshots are
complete files, zero-padded, monotonic, and never overwritten.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional


VERSION_RE = re.compile(r"^Version:\s*(v\d{3})\s*$", re.MULTILINE)
FRONTMATTER_VERSION_RE = re.compile(r"^(version:\s*)['\"]?(v\d{3})['\"]?\s*$", re.MULTILINE)
SNAPSHOT_NAME_RE = re.compile(r"^v(\d{3})\.md$")


class SnapshotError(RuntimeError):
    """Raised when a version snapshot operation would violate invariants."""


def read_dib_version(dib_md_path: Path) -> str:
    """Return the current DIB version (`vNNN`) from `DIB.md`."""

    text = dib_md_path.read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    if match:
        return match.group(1)
    fm_match = FRONTMATTER_VERSION_RE.search(_frontmatter_slice(text))
    if fm_match:
        return fm_match.group(2)
    raise SnapshotError(f"missing Version: vNNN line in {dib_md_path}")


def bump_version(version: str) -> str:
    """Return the next zero-padded local DIB version."""

    if not re.fullmatch(r"v\d{3}", version):
        raise SnapshotError(f"invalid DIB version: {version}")
    return f"v{int(version[1:]) + 1:03d}"


def bump_version_text(text: str) -> tuple[str, str]:
    """Bump the first DIB version field in text and return `(text, new_version)`."""

    match = VERSION_RE.search(text)
    if match:
        new_version = bump_version(match.group(1))
        return text[: match.start(1)] + new_version + text[match.end(1) :], new_version

    frontmatter = _frontmatter_slice(text)
    fm_match = FRONTMATTER_VERSION_RE.search(frontmatter)
    if fm_match:
        new_version = bump_version(fm_match.group(2))
        start = fm_match.start(2)
        end = fm_match.end(2)
        return text[:start] + new_version + text[end:], new_version

    raise SnapshotError("missing DIB version field")


def versions_dir(dib_dir: Path) -> Path:
    return dib_dir / "versions"


def snapshot_path(dib_dir: Path, version: str) -> Path:
    if not re.fullmatch(r"v\d{3}", version):
        raise SnapshotError(f"invalid snapshot version: {version}")
    return versions_dir(dib_dir) / f"{version}.md"


def latest_snapshot_version(dib_dir: Path) -> Optional[str]:
    existing = []
    vdir = versions_dir(dib_dir)
    if not vdir.is_dir():
        return None
    for path in vdir.iterdir():
        match = SNAPSHOT_NAME_RE.match(path.name)
        if match and path.is_file():
            existing.append(int(match.group(1)))
    if not existing:
        return None
    return f"v{max(existing):03d}"


def ensure_current_snapshot(dib_dir: Path) -> Path:
    """Ensure current `DIB.md` bytes are represented by `versions/vNNN.md`.

    If the snapshot is absent, write it. If it exists with different bytes,
    refuse rather than overwrite immutable history.
    """

    dib_md = dib_dir / "DIB.md"
    version = read_dib_version(dib_md)
    target = snapshot_path(dib_dir, version)
    current = dib_md.read_bytes()
    if target.exists():
        if target.read_bytes() != current:
            raise SnapshotError(f"snapshot collision: {target} differs from current DIB.md")
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(current)
    return target


def write_current_snapshot(dib_dir: Path) -> Path:
    """Write a snapshot for the current `DIB.md`, refusing any existing target."""

    dib_md = dib_dir / "DIB.md"
    version = read_dib_version(dib_md)
    target = snapshot_path(dib_dir, version)
    if target.exists():
        raise SnapshotError(f"snapshot already exists: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(dib_md.read_bytes())
    return target


def apply_versioned_edit(dib_dir: Path, edited_text: str) -> tuple[str, Path]:
    """Sanctioned one-call edit flow (gap-03 binding design).

    Ensures the pre-edit `DIB.md` is snapshotted (write-missing-or-refuse),
    stamps `edited_text` with the next monotonic version (latest + 1),
    writes `DIB.md`, then writes the immutable final snapshot. Refuses on
    any collision rather than overwrite history. Returns
    ``(new_version, snapshot_path)``.
    """

    dib_md = dib_dir / "DIB.md"
    ensure_current_snapshot(dib_dir)
    current = read_dib_version(dib_md)
    latest = latest_snapshot_version(dib_dir)
    if latest != current:
        raise SnapshotError(
            f"Version line {current} does not match latest snapshot {latest} "
            f"in {dib_dir}; human repair required before editing"
        )
    new_version = bump_version(current)
    target = snapshot_path(dib_dir, new_version)
    if target.exists():
        raise SnapshotError(f"snapshot already exists: {target}")
    new_text, _ = _set_version_text(edited_text, new_version)
    dib_md.write_text(new_text, encoding="utf-8")
    return new_version, write_current_snapshot(dib_dir)


def _set_version_text(text: str, version: str) -> tuple[str, str]:
    """Set the first DIB version field in text to an explicit version."""

    match = VERSION_RE.search(text)
    if match:
        return text[: match.start(1)] + version + text[match.end(1) :], version
    fm_match = FRONTMATTER_VERSION_RE.search(_frontmatter_slice(text))
    if fm_match:
        return text[: fm_match.start(2)] + version + text[fm_match.end(2) :], version
    raise SnapshotError("missing DIB version field")


def _frontmatter_slice(text: str) -> str:
    if not text.startswith("---\n"):
        return ""
    end = text.find("\n---\n", 4)
    if end == -1:
        return ""
    return text[:end]
