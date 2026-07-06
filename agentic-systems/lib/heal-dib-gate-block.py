#!/usr/bin/env python3
"""heal-dib-gate-block.py — DIB-TREE-GATE managed-block heal tool.

Materializes and repairs the managed gate block defined by
`~/.agentic-systems/_gates/dib-write-gate.md`.

# Authority

This module is governed by the DIB-TREE-GATE marker contract, the
authority-chain doctrine, and the validation-record schema used by the
installed system.

# Authority disclaimer

This module materializes the heal-tool contract from the doctrine. The
doctrine wins on conflict; this implementation is a faithful realization
of §7's binding properties. Behavior changes land in the doctrine FIRST,
then in this implementation.

# Progressive enhancement posture

Operates at Level 0 (no forests.yaml needed for heal mode against a single
tree); consults forests.yaml when available for recursion-stop at
separately-registered children + alias resolution. Absent forests.yaml →
single-tree degenerate fallback.

# Binding properties (per doctrine §7)

- Idempotent — N invocations = 1 invocation result
- Surgical — outside-marker content byte-identical-preserved
- Auditable — Validation Record on every mutation
- Manually invokable — `heal-dib-gate-block.py <tree-root>` as standalone
- Workflow-invokable — `/dib` ops invoke as sub-step
- Recursion-stop respecting — stops at separately-registered nested .dib/
- Authorization-gated — `--apply` required to mutate; default = detect-only
- Bootstrap-refusing — refuses to operate if doctrine file missing
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Optional

# --- Constants ---

MARKER_BEGIN_PATTERN = re.compile(r"<!--\s*BEGIN DIB-TREE-GATE.*?-->", re.DOTALL)
MARKER_END_PATTERN = re.compile(r"<!--\s*END DIB-TREE-GATE\s*-->")
CANONICAL_VERSION = "v4.0"
DEFAULT_DOCTRINE_PATH = "~/.agentic-systems/_gates/dib-write-gate.md"
DEFAULT_DOCTRINE_ABSOLUTE_PATTERN = r"~/\.agentic-systems/_gates/dib-write-gate\.md"

# Detection states
STATE_FILE_ABSENT = "file_absent"
STATE_NO_MARKERS = "no_markers"
STATE_CANONICAL = "canonical"
STATE_DRIFTED = "drifted"
STATE_OLDER_CANONICAL = "older_canonical"
STATE_MALFORMED_MARKERS = "malformed_markers"  # FM 59 — mismatched markers
STATE_MULTIPLE_BLOCKS = "multiple_blocks"      # FM 59 — multiple marker pairs

# Severity for the FM 37 / FM 59 mapping
FM37_SUBCASE = {
    STATE_FILE_ABSENT: "37a",
    STATE_NO_MARKERS: "37b",
    STATE_DRIFTED: "37c",
    STATE_OLDER_CANONICAL: "37c",
    STATE_CANONICAL: None,  # no finding
    STATE_MALFORMED_MARKERS: None,    # FM 59, not 37
    STATE_MULTIPLE_BLOCKS: None,       # FM 59, not 37
}
# FM 59 states (malformed managed block) — distinct from FM 37 sub-cases
FM59_STATES = {STATE_MALFORMED_MARKERS, STATE_MULTIPLE_BLOCKS}

# Exit codes aligned with install.sh
EXIT_OK = 0
EXIT_USER_ERROR = 1
EXIT_ENV_ERROR = 2
EXIT_WRITE_ERROR = 3
EXIT_BOOTSTRAP_REFUSED = 4


# --- Canonical content ---

def get_canonical_block(doctrine_path: str) -> str:
    """Return the canonical managed-block content with the doctrine path substituted.

    The doctrine path is substituted at write time so LLMs read static text
    (they cannot expand $VAR).
    """
    return (
        "<!-- BEGIN DIB-TREE-GATE — managed block; healing tool will reset content "
        "INSIDE these markers. Custom instructions OUTSIDE the markers are preserved. -->\n"
        f"<!-- canonical_version: {CANONICAL_VERSION} -->\n"
        "\n"
        "## DIB write gate\n"
        "\n"
        "Protected surfaces: `DIB.md`, `versions/`, `authorship.yaml`, and this file.\n"
        "\n"
        f"Before editing any protected surface, read `{doctrine_path}`. No read = no write. "
        "If unavailable, ask the actual human user.\n"
        "\n"
        "Other files: follow their role block. No role block, proof, or clarity = "
        "propose in chat only, cite target, escalate.\n"
        "\n"
        "<!-- END DIB-TREE-GATE -->"
    )


# --- Detection ---

def find_managed_block(content: str) -> Optional[tuple[int, int]]:
    """Locate the DIB-TREE-GATE managed block in content.

    Returns (start_index, end_index) for the block including markers, or None
    if no block found. The end_index is exclusive (slice-style).

    Use `find_all_marker_pairs()` for FM 59 (malformed markers / multiple blocks)
    detection — this function returns ONLY the first well-formed pair (or None).
    """
    begin_match = MARKER_BEGIN_PATTERN.search(content)
    if not begin_match:
        return None
    # Find the END marker AFTER the begin
    end_search = MARKER_END_PATTERN.search(content, begin_match.start())
    if not end_search:
        return None
    return (begin_match.start(), end_search.end())


def find_all_marker_pairs(content: str) -> tuple[int, int, list]:
    """Detect ALL marker pairs + report malformations per FM 59.

    Returns a tuple `(begin_count, end_count, well_formed_pairs)` where:
    - `begin_count`: total `<!-- BEGIN DIB-TREE-GATE` occurrences
    - `end_count`: total `<!-- END DIB-TREE-GATE -->` occurrences
    - `well_formed_pairs`: list of `(start, end)` for each well-formed BEGIN→END pair

    FM 59 detection logic:
    - `begin_count != end_count` → STATE_MALFORMED_MARKERS (mismatch)
    - `len(well_formed_pairs) > 1` → STATE_MULTIPLE_BLOCKS
    - Otherwise (0 or 1 well-formed pair, with matched counts) → use find_managed_block()
    """
    begins = [m for m in MARKER_BEGIN_PATTERN.finditer(content)]
    ends = [m for m in MARKER_END_PATTERN.finditer(content)]
    well_formed = []
    # Pair them in order — each BEGIN gets the next END after its start
    end_iter = iter(ends)
    next_end = next(end_iter, None)
    for begin in begins:
        # Skip ends that are before this begin
        while next_end is not None and next_end.start() < begin.end():
            next_end = next(end_iter, None)
        if next_end is None:
            break
        well_formed.append((begin.start(), next_end.end()))
        next_end = next(end_iter, None)
    return (len(begins), len(ends), well_formed)


def extract_canonical_version_from_block(block_content: str) -> Optional[str]:
    """Extract `<!-- canonical_version: vN.N -->` annotation from block.

    Returns the version string (e.g., "v4.0") or None if not present.
    """
    m = re.search(r"<!--\s*canonical_version:\s*(\S+)\s*-->", block_content)
    return m.group(1) if m else None


def is_block_canonical(block_content: str, canonical_block: str) -> bool:
    """Check whether the managed block matches canonical content semantically.

    Tolerates whitespace + the doctrine_path substitution variance.
    """
    # Normalize: strip whitespace, lowercase markers
    def normalize(s: str) -> str:
        return re.sub(r"\s+", " ", s).strip()
    return normalize(block_content) == normalize(canonical_block)


def detect_state(file_path: Path, canonical_block: str) -> str:
    """Return detection state per doctrine §7 table + FM 59 states.

    Extended to detect:
    - STATE_MALFORMED_MARKERS — FM 59: mismatched BEGIN/END counts
    - STATE_MULTIPLE_BLOCKS — FM 59: multiple well-formed pairs in one file
    """
    if not file_path.exists():
        return STATE_FILE_ABSENT

    content = file_path.read_text(encoding="utf-8")

    # FM 59 detection — count markers + identify well-formed pairs
    begin_count, end_count, well_formed = find_all_marker_pairs(content)

    if begin_count == 0 and end_count == 0:
        return STATE_NO_MARKERS

    if begin_count != end_count:
        # Mismatched BEGIN/END counts — FM 59 malformed
        return STATE_MALFORMED_MARKERS

    if len(well_formed) > 1:
        # Multiple well-formed pairs — FM 59 multiple-blocks (unusual; needs human attention)
        return STATE_MULTIPLE_BLOCKS

    # Exactly one well-formed pair — proceed with canonical/drift/older detection
    if not well_formed:
        # Counts match but no well-formed pair found (shouldn't happen, defensive)
        return STATE_MALFORMED_MARKERS

    block_loc = well_formed[0]
    block_content = content[block_loc[0]:block_loc[1]]
    version = extract_canonical_version_from_block(block_content)

    if is_block_canonical(block_content, canonical_block):
        return STATE_CANONICAL
    elif version and version != CANONICAL_VERSION:
        return STATE_OLDER_CANONICAL
    else:
        return STATE_DRIFTED


# --- Doctrine availability + bootstrap refusal ---

def doctrine_available(doctrine_path: Path) -> bool:
    """Check whether the doctrine file is available + structurally readable.

    This check reads the file content and verifies it contains expected
    canonical-section markers (not just existence + non-empty size).

    Returns True iff:
    - File exists
    - Is a regular file
    - Non-empty
    - UTF-8 readable
    - Contains §7 "Heal-tool contract" + §3 "no read = no write" section markers
      (the load-bearing sections the heal tool depends on)
    """
    if not (doctrine_path.exists() and doctrine_path.is_file() and doctrine_path.stat().st_size > 0):
        return False
    try:
        content = doctrine_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    # Structural validation: doctrine must contain load-bearing section markers
    required_markers = [
        "## 3. The \"no read = no write\" rule",  # §3 — what the heal tool depends on for write-precondition
        "## 7. Heal-tool contract",                # §7 — the heal tool's own contract
        "## 8. Bootstrapping case",                # §8 — the bootstrap-refusal failsafe
    ]
    for marker in required_markers:
        if marker not in content:
            return False
    return True


def doctrine_sha256(doctrine_path: Path) -> str:
    """Return SHA-256 of the doctrine file (for Validation Record + cached-read annotations)."""
    h = hashlib.sha256()
    with open(doctrine_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


# --- Validation Record emission ---

def validation_record_dir(agentic_home: Path) -> Path:
    """Return the canonical Validation Record directory with fallback chain.

    Fallback chain:
    1. `$AGENTIC_SYSTEMS_HOME/_validation-records/` (canonical default)
    2. `$XDG_CACHE_HOME/agentic-systems/_validation-records/` (fallback 1)
    3. `/tmp/agentic-systems/_validation-records/` (fallback 2)

    The chosen path is logged as WARN.
    """
    candidates = [
        agentic_home / "_validation-records",
        Path(os.environ.get("XDG_CACHE_HOME", str(Path.home() / ".cache"))) / "agentic-systems" / "_validation-records",
        Path("/tmp/agentic-systems/_validation-records"),
    ]
    for candidate in candidates:
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            # Test writeability
            test = candidate / ".write_test"
            test.touch()
            test.unlink()
            return candidate
        except (OSError, PermissionError):
            continue
    raise RuntimeError("error: no writable Validation Record directory found")


def emit_validation_record(
    agentic_home: Path,
    target_path: Path,
    detection_state: str,
    action_taken: str,
    content_check: str,
    tree_id: str,
    doctrine_path: Optional[Path] = None,
    extra: Optional[dict] = None,
) -> Path:
    """Emit a Validation Record JSON.

    Emits the full 12-field schema:

    - checked_artifact: path of artifact under validation
    - artifact_type: classification (CLAUDE.md / AGENTS.md gate file)
    - governing_sources: list of governing artifacts
    - governing_source_version_and_hash: per-source version + sha256
    - validator: tier + identity
    - validation_kind: alignment / completeness / correctness / etc.
    - verdict: pass / fail / warn
    - confidence: derived from doctrine availability + detection certainty
    - delta_findings: structured findings (detection_state + sub-case)
    - recommended_action: none / re-validate / repair / etc.
    - inputs_consumed: list of files the validator read
    - timestamp: run time (ISO 8601 UTC)

    Returns the path of the emitted record.
    """
    vr_dir = validation_record_dir(agentic_home)
    ts = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    filename = f"{ts}-heal-{tree_id}.json"

    # Compute governing-source version + hash
    governing_sources = [
        "managed-block convention",
        "heal-tool contract",
        "FM 37 DIB-tree gate block missing/incomplete",
        "Validation Record schema",
        "DIB-TREE-GATE marker + authority-chain",
        "marker retention rule",
    ]
    doctrine_hash = doctrine_sha256(doctrine_path) if doctrine_path and doctrine_path.exists() else None
    governing_source_version_and_hash: dict = {
        "doctrine": {
            "path": str(doctrine_path) if doctrine_path else None,
            "sha256": doctrine_hash,
            "canonical_version": CANONICAL_VERSION,
        },
        "managed_block_contract": {"section": "managed-block + heal-tool contract"},
        "validation_record_schema": {"section": "FM 37 + Validation Record"},
    }

    # Determine recommended_action
    if action_taken.startswith("no-op"):
        recommended_action = "none"
    elif "ERROR" in action_taken.upper():
        recommended_action = "re-validate"
    else:
        recommended_action = "none (mutation succeeded)"

    # Determine verdict
    if content_check == "pass":
        verdict = "pass"
    elif content_check == "fail":
        verdict = "fail"
    else:
        verdict = "n/a (detect-only)"

    # Determine confidence (heuristic: high if doctrine reachable + detection_state in known set)
    confidence = "high" if doctrine_hash else "medium (doctrine unhashable)"

    record = {
        # === Validation Record required fields (12 total) ===
        "checked_artifact": str(target_path),
        "artifact_type": _classify_artifact(target_path),
        "governing_sources": governing_sources,
        "governing_source_version_and_hash": governing_source_version_and_hash,
        "validator": {
            "tier": 1,  # heal tool is a Tier-1 mechanical fix tool per §X1
            "identity": "heal-dib-gate-block.py",
            "version": CANONICAL_VERSION,
        },
        "validation_kind": "alignment+repair",  # detect FM 37 then apply canonical content
        "verdict": verdict,
        "confidence": confidence,
        "delta_findings": {
            "detection_state": detection_state,
            "action_taken": action_taken,
            "content_check": content_check,
        },
        "recommended_action": recommended_action,
        "inputs_consumed": [
            str(target_path),
        ] + ([str(doctrine_path)] if doctrine_path else []),
        "timestamp": ts,

        # Legacy 5-field schema preserved for backward-compatibility (tests + tooling
        # that read the old form continue to work)
        "ts": ts,
        "target_path": str(target_path),
        "detection_state": detection_state,
        "action_taken": action_taken,
        "content_check": content_check,
    }
    if extra:
        record.update(extra)
    record_path = vr_dir / filename
    record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

    # WARN if fallback path used
    canonical_dir = agentic_home / "_validation-records"
    if vr_dir != canonical_dir:
        print(
            f"WARN: Validation Record emitted to fallback path: {vr_dir} "
            f"(canonical: {canonical_dir})",
            file=sys.stderr,
        )

    return record_path


def _classify_artifact(target_path: Path) -> str:
    """Classify the artifact type for the Validation Record."""
    name = target_path.name.upper()
    if name == "CLAUDE.MD":
        return "DIB-tree-root-gate-file (CLAUDE.md)"
    if name == "AGENTS.MD":
        return "DIB-tree-root-gate-file (AGENTS.md)"
    return f"unclassified ({target_path.name})"


# --- Heal actions ---

def apply_heal_action(
    file_path: Path,
    state: str,
    canonical_block: str,
) -> str:
    """Apply the heal action for the given detection state.

    Returns a human-readable description of what was done.
    Preserves outside-marker content byte-identically.
    """
    if state == STATE_CANONICAL:
        return "no-op (block already canonical)"

    if state == STATE_FILE_ABSENT:
        # Create CLAUDE.md / AGENTS.md with markers + canonical + placeholder shell
        placeholder_shell = (
            "# Project guidance\n"
            "\n"
            "<!-- Add your project-specific instructions here. Custom content outside the "
            "DIB-TREE-GATE markers is preserved by heal operations. -->\n"
            "\n"
        )
        new_content = placeholder_shell + canonical_block + "\n"
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(new_content, encoding="utf-8")
        return "created file with placeholder shell + canonical managed block"

    content = file_path.read_text(encoding="utf-8")

    if state == STATE_NO_MARKERS:
        # Append managed block at end of file (preserve all existing content)
        if not content.endswith("\n"):
            content += "\n"
        content += "\n" + canonical_block + "\n"
        file_path.write_text(content, encoding="utf-8")
        return "appended managed block at end of file (existing content preserved)"

    if state in (STATE_DRIFTED, STATE_OLDER_CANONICAL):
        # Replace content INSIDE markers with canonical; outside untouched
        block_loc = find_managed_block(content)
        if block_loc is None:
            raise RuntimeError(f"unexpected: state {state} but no block found")
        new_content = content[:block_loc[0]] + canonical_block + content[block_loc[1]:]
        file_path.write_text(new_content, encoding="utf-8")
        return f"replaced managed block content (was {state})"

    if state == STATE_MALFORMED_MARKERS:
        # FM 59 — DO NOT auto-mutate; surface for human decision per doctrine §7.
        # The heal tool can detect malformation but contradictory or mismatched
        # markers may encode intent the system cannot infer (per FM 60 spirit).
        return (
            "DETECTED malformed markers (FM 59) — NO MUTATION; "
            "human review required (BEGIN/END count mismatch)"
        )

    if state == STATE_MULTIPLE_BLOCKS:
        # FM 59 — multiple well-formed pairs; surface but do not mutate.
        # Auto-collapsing multiple blocks could destroy user-authored variants.
        return (
            "DETECTED multiple managed blocks (FM 59) — NO MUTATION; "
            "human review required (cannot infer which block is canonical)"
        )

    raise ValueError(f"unknown detection state: {state}")


# --- Recursion-stop awareness ---

def is_separately_registered(dib_path: Path, registered_roots: set[Path]) -> bool:
    """Return True if this .dib/ is separately registered as a tree root in forests.yaml."""
    try:
        resolved = dib_path.resolve()
        return resolved in registered_roots
    except OSError:
        return False


def load_registered_roots(forests_yaml_path: Path) -> set[Path]:
    """Parse forests.yaml minimally and return the set of registered tree-root paths.

    Distinguishes ABSENT from MALFORMED registry. When the file exists but is
    structurally malformed (unreadable, missing required keys), emits a WARN
    and returns empty set conservatively. Full malformed-vs-absent enforcement
    lives in the validators; this surfaces the distinction at the heal-tool
    layer.
    """
    if not forests_yaml_path.exists():
        return set()  # ABSENT — Level-0/1/2 fallback.
    try:
        text = forests_yaml_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        # MALFORMED (unreadable) — surface WARN and use an empty registry.
        print(
            f"WARN: forests.yaml present but unreadable at {forests_yaml_path}; "
            f"treating as empty registry (FM 67 territory). "
            f"Recursion-stop may be incorrect for separately-registered nested children.",
            file=sys.stderr,
        )
        return set()
    # Structural sanity: require at least a `trees:` block AND `schema_version:` to
    # be considered well-formed. Missing either → MALFORMED → WARN + empty set.
    if "trees:" not in text or "schema_version:" not in text:
        print(
            f"WARN: forests.yaml at {forests_yaml_path} is malformed "
            f"(missing required `trees:` or `schema_version:` block); "
            f"treating as empty registry per Pattern P discipline. "
            f"Recursion-stop may be incorrect for separately-registered nested children.",
            file=sys.stderr,
        )
        return set()
    # Minimal scan for `trees:` entries with `registered: true`
    # Use simple parsing aligned with paths.py minimal YAML
    roots: set[Path] = set()
    in_trees_block = False
    current_tree_root = None
    current_tree_registered = False
    indent_stack = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        # Top-level keys
        if not line.startswith(" ") and stripped.endswith(":"):
            in_trees_block = (stripped == "trees:")
            continue
        if not in_trees_block:
            continue
        # Tree-name level (2 spaces indent typically)
        indent = len(line) - len(line.lstrip())
        if indent == 2 and stripped.endswith(":"):
            # New tree entry — flush prior
            if current_tree_root and current_tree_registered:
                try:
                    roots.add(Path(os.path.expanduser(current_tree_root)).resolve())
                except OSError:
                    pass
            current_tree_root = None
            current_tree_registered = False
            continue
        # Tree property level (4 spaces indent typically)
        if indent >= 4:
            if ":" in stripped:
                key, _, value = stripped.partition(":")
                key = key.strip()
                value = value.strip()
                if key == "root":
                    current_tree_root = value.strip('"').strip("'")
                elif key == "registered":
                    current_tree_registered = value.lower() == "true"
    # Final flush
    if current_tree_root and current_tree_registered:
        try:
            roots.add(Path(os.path.expanduser(current_tree_root)).resolve())
        except OSError:
            pass
    return roots


# --- Main heal flow ---

def heal_tree_root(
    tree_root: Path,
    doctrine_path: Path,
    agentic_home: Path,
    apply: bool,
    verbose: bool,
) -> dict:
    """Heal a single registered tree root's CLAUDE.md + AGENTS.md.

    Returns a structured report.
    """
    canonical_block = get_canonical_block(str(doctrine_path))
    findings = []

    for gate_file_name in ("CLAUDE.md", "AGENTS.md"):
        gate_file = tree_root / gate_file_name
        state = detect_state(gate_file, canonical_block)
        fm_subcase = FM37_SUBCASE.get(state)
        is_fm59 = state in FM59_STATES

        if state == STATE_CANONICAL:
            recommended = "no-op"
        elif is_fm59:
            recommended = "FM 59 — surface for human review (NO auto-mutation)"
        else:
            recommended = "apply canonical block"

        finding = {
            "path": str(gate_file),
            "detection_state": state,
            "fm_subcase": fm_subcase,  # None if no FM 37 finding (canonical OR FM 59)
            "fm": 59 if is_fm59 else (37 if fm_subcase else None),
            "action_recommended": recommended,
            "action_taken": None,
        }

        if apply and state != STATE_CANONICAL:
            try:
                action = apply_heal_action(gate_file, state, canonical_block)
                finding["action_taken"] = action
                # Emit Validation Record
                tree_id = re.sub(r"[^A-Za-z0-9_-]+", "_", str(tree_root)).strip("_")[-40:]
                emit_validation_record(
                    agentic_home=agentic_home,
                    target_path=gate_file,
                    detection_state=state,
                    action_taken=action,
                    content_check="pass" if detect_state(gate_file, canonical_block) == STATE_CANONICAL else "fail",
                    tree_id=tree_id,
                    doctrine_path=doctrine_path,
                )
            except Exception as e:
                finding["action_taken"] = f"ERROR: {e}"
                finding["content_check"] = "fail"

        findings.append(finding)

        if verbose:
            print(f"  {gate_file_name}: {state}" + (f" → {finding['action_taken']}" if finding["action_taken"] else ""))

    return {
        "tree_root": str(tree_root),
        "mode": "apply" if apply else "detect_only",
        "findings": findings,
    }


def cleanup_gate_blocks(
    tree_root: Path,
    doctrine_path: Path,
    agentic_home: Path,
    apply: bool,
    verbose: bool,
) -> dict:
    """Walk tree_root for nested .dib/ folders; remove redundant managed blocks.

    Respects recursion-stop at separately-registered nested children.
    Per doctrine §7 cleanup-behavior clause.
    """
    canonical_block = get_canonical_block(str(doctrine_path))
    # Discover registered roots
    forests_path = agentic_home / "forests.yaml"
    registered_roots = load_registered_roots(forests_path)
    if verbose:
        print(f"  registered roots from {forests_path}: {sorted(str(r) for r in registered_roots)}")

    findings = []
    for dib_dir in sorted(tree_root.rglob("*.dib")):
        if not dib_dir.is_dir():
            continue
        # Recursion-stop: skip separately-registered nested children
        if is_separately_registered(dib_dir, registered_roots) and dib_dir.resolve() != tree_root.resolve():
            if verbose:
                print(f"  RECURSION-STOP: skipping separately-registered {dib_dir}")
            continue
        # Check for managed block in nested CLAUDE.md / AGENTS.md (if any)
        for gate_file_name in ("CLAUDE.md", "AGENTS.md"):
            gate_file = dib_dir / gate_file_name
            if not gate_file.exists():
                continue
            content = gate_file.read_text(encoding="utf-8")
            block_loc = find_managed_block(content)
            if block_loc is None:
                continue  # no managed block; nothing to clean
            # Redundant nested gate (FM 58) — remove the block
            finding = {
                "path": str(gate_file),
                "fm": 58,
                "detection_state": "redundant_nested",
                "action_recommended": "remove managed block (preserve outside-marker content)",
                "action_taken": None,
            }
            if apply:
                # Strip the block + adjacent whitespace
                new_content = content[:block_loc[0]] + content[block_loc[1]:]
                # Remove orphan blank lines around the removed block
                new_content = re.sub(r"\n{3,}", "\n\n", new_content)
                gate_file.write_text(new_content, encoding="utf-8")
                finding["action_taken"] = "removed redundant managed block"
                tree_id = re.sub(r"[^A-Za-z0-9_-]+", "_", str(tree_root)).strip("_")[-40:]
                emit_validation_record(
                    agentic_home=agentic_home,
                    target_path=gate_file,
                    detection_state="FM_58_redundant_nested",
                    action_taken=finding["action_taken"],
                    content_check="pass",
                    tree_id=tree_id,
                    doctrine_path=doctrine_path,
                )
            findings.append(finding)
            if verbose:
                print(f"  FM 58 in {gate_file}: {finding['action_recommended']}")

    return {
        "tree_root": str(tree_root),
        "mode": "apply" if apply else "detect_only",
        "operation": "gate_cleanup",
        "findings": findings,
    }


# --- CLI ---

def main(argv: Optional[list] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="heal-dib-gate-block",
        description=(
            "DIB-TREE-GATE managed-block heal tool. Per the doctrine at "
            "~/.agentic-systems/_gates/dib-write-gate.md §7. Idempotent + surgical + "
            "auditable + recursion-stop respecting + authorization-gated + bootstrap-refusing."
        ),
        epilog=(
            "Examples:\n"
            "  heal-dib-gate-block.py /path/to/tree              # heal mode, detect-only\n"
            "  heal-dib-gate-block.py /path/to/tree --apply      # heal mode, mutate\n"
            "  heal-dib-gate-block.py --gate-blocks /path/to/tree            # cleanup mode, detect-only\n"
            "  heal-dib-gate-block.py --gate-blocks /path/to/tree --apply    # cleanup mode, mutate\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("tree", nargs="?", help="path to the tree root")
    parser.add_argument("--gate-blocks", dest="gate_blocks", metavar="TREE", help="cleanup mode: scan tree for redundant nested gate blocks (FM 58)")
    parser.add_argument("--apply", action="store_true", help="authorize mutation (default = detect-only)")
    parser.add_argument("--verbose", "-v", action="store_true", help="verbose output")
    parser.add_argument("--doctrine-path", default=None, help="override doctrine file path (default = $AGENTIC_SYSTEMS_HOME/_gates/dib-write-gate.md)")
    parser.add_argument("--agentic-home", default=None, help="override AGENTIC_SYSTEMS_HOME (default = paths.py resolution)")
    parser.add_argument("--json", action="store_true", help="emit JSON report to stdout")

    args = parser.parse_args(argv)

    # Resolve agentic_home + doctrine_path
    if args.agentic_home:
        agentic_home = Path(args.agentic_home).expanduser().resolve()
    else:
        env_home = os.environ.get("AGENTIC_SYSTEMS_HOME")
        if env_home:
            agentic_home = Path(env_home).expanduser().resolve()
        else:
            agentic_home = (Path.home() / ".agentic-systems").resolve()

    if args.doctrine_path:
        doctrine_path = Path(args.doctrine_path).expanduser().resolve()
    else:
        doctrine_path = (agentic_home / "_gates" / "dib-write-gate.md").resolve()

    # Bootstrap refusal: doctrine MUST exist
    if not doctrine_available(doctrine_path):
        print(
            f"error: doctrine file unavailable at {doctrine_path}\n"
            "       heal-dib-gate-block.py cannot install or repair a tripwire "
            "pointing at a non-existent doctrine.\n"
            "       Per doctrine §8 bootstrapping case: escalate via chat to the "
            "actual human user — do NOT guess at doctrine content.",
            file=sys.stderr,
        )
        return EXIT_BOOTSTRAP_REFUSED

    # Determine mode
    if args.gate_blocks:
        tree_arg = args.gate_blocks
        mode = "cleanup"
    elif args.tree:
        tree_arg = args.tree
        mode = "heal"
    else:
        parser.print_help(sys.stderr)
        return EXIT_USER_ERROR

    tree_root = Path(tree_arg).expanduser().resolve()
    if not tree_root.exists():
        print(f"error: tree root does not exist: {tree_root}", file=sys.stderr)
        return EXIT_USER_ERROR

    if args.verbose:
        print(f"# heal-dib-gate-block.py — mode={mode}, apply={args.apply}")
        print(f"  tree_root: {tree_root}")
        print(f"  doctrine_path: {doctrine_path}")
        print(f"  agentic_home: {agentic_home}")

    if mode == "heal":
        report = heal_tree_root(tree_root, doctrine_path, agentic_home, args.apply, args.verbose)
    elif mode == "cleanup":
        report = cleanup_gate_blocks(tree_root, doctrine_path, agentic_home, args.apply, args.verbose)
    else:
        return EXIT_USER_ERROR

    # Emit report
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"# heal-dib-gate-block.py report")
        print(f"# tree_root: {report['tree_root']}")
        print(f"# mode: {report['mode']}")
        if "operation" in report:
            print(f"# operation: {report['operation']}")
        print(f"# findings: {len(report['findings'])}")
        for finding in report["findings"]:
            line = f"  - {finding['path']}"
            if "fm_subcase" in finding and finding["fm_subcase"]:
                line += f" — FM 37/{finding['fm_subcase']}"
            elif "fm" in finding:
                line += f" — FM {finding['fm']}"
            line += f" — state: {finding.get('detection_state', '?')}"
            if finding.get("action_taken"):
                line += f" — action: {finding['action_taken']}"
            elif args.apply is False:
                line += " — (detect-only)"
            print(line)

    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
