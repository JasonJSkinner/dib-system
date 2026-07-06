"""Single source-of-truth path resolver for the agentic-systems infrastructure.

Implements the path-portability and mirrored-layout resolver: env-var →
user-config → compiled-in-default resolution chain, in a library module that
all executable tools import. No operational path constants live outside this
module.

Boundary contract:
  paths.py    — owns PHYSICAL path discovery (where files are on this machine)
  forests.yaml — owns SEMANTIC authority resolution (what authority structure means)

This module does NOT bake in alias semantics. It locates `forests.yaml` and
hands it to a downstream registry layer that owns alias / tree-root / scope-attached
/ provider-scheme semantics. The two layers MUST NOT be collapsed.

Public API:

    resolve_paths(profile=None, overrides=None) -> PathConfig
        Instantiable resolver. Returns a fresh PathConfig per call. Supports
        multi-root / multi-scope without callers re-architecting.

    DEFAULT_PATHS = resolve_paths()
        Default singleton for simple tools.

    PathConfig
        Dataclass holding every resolved path. Read-only after construction.

Variable set (OPEN — future additions extend the table in place, not by
sprawling constants across the codebase):

    AGENTIC_SYSTEMS_HOME       ~/.agentic-systems                  doctrine + gates + lib + canonical skill sources root
    AGENTIC_SYSTEMS_CONFIG     $AGENTIC_SYSTEMS_HOME/config.yaml   per-machine config override
    AGENTIC_SYSTEMS_SKILLS_SOURCE $AGENTIC_SYSTEMS_HOME/skills     canonical skill sources (pre-publish)
    CLAUDE_SKILLS_INSTALL      ~/.claude/skills                    provider install target (Claude)
    CODEX_SKILLS_INSTALL       ~/.codex/skills                     provider install target (Codex)
    GEMINI_SKILLS_INSTALL      ~/.gemini/skills                    provider install target (Gemini, slot reserved)
    DIB_TREES                  (config-listed)                     comma-separated absolute paths to known DIB tree roots

Bootstrap rule:
  AGENTIC_SYSTEMS_CONFIG is resolved BEFORE config is loaded:
    env value first, otherwise $AGENTIC_SYSTEMS_HOME/config.yaml (with home
    itself initially resolved env-or-default). After config loads,
    AGENTIC_SYSTEMS_HOME re-resolves env → config → default; remaining paths
    resolve env → config → home-derived default.
  This avoids the chicken-and-egg of "the config tells us where the home is,
  but we need the home to find the config."

Progressive-enhancement posture:
  This module functions WITHOUT forests.yaml present. If forests.yaml is
  absent, resolve_paths() still returns a valid PathConfig — only the
  forests_yaml field becomes a `ForestRegistryAbsent` sentinel, and callers
  decide how to handle absence: escalate if cross-tree refs actually present;
  use a degenerate single-tree view if none.

Authority: this module is a DEPLOYMENT ARTIFACT.
Regeneratable from canonical source; never authoritative on its own.
"""

from __future__ import annotations

import dataclasses
import os
import sys
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional, Union


# ─── Compiled-in defaults (the final fallback in the resolution chain) ───
#
# These are the DEFAULTS, not constants for general use. Callers MUST go through
# resolve_paths() / DEFAULT_PATHS so the env-var and config-file layers get
# their chance to override. Tests inspect these directly to verify the fallback
# behavior; production code should never read them directly.

_DEFAULT_HOME = "~/.agentic-systems"
_DEFAULT_CONFIG_BASENAME = "config.yaml"
_DEFAULT_SKILLS_SOURCE_REL = "skills"
_DEFAULT_FORESTS_YAML_BASENAME = "forests.yaml"
_DEFAULT_CLAUDE_SKILLS_INSTALL = "~/.claude/skills"
_DEFAULT_CODEX_SKILLS_INSTALL = "~/.codex/skills"
_DEFAULT_GEMINI_SKILLS_INSTALL = "~/.gemini/skills"  # slot reserved


# ─── Sentinel for absent forest registry ───

class ForestRegistryAbsent:
    """Sentinel returned when no forests.yaml is locatable.

    If cross-tree references are actually present in the consuming DIB, the
    caller MUST escalate (NOT fall back to filesystem-implicit ordering). If
    no cross-tree refs exist, treat the forest as a degenerate single-tree
    forest; manifest absence is not a defect.
    """

    __slots__ = ("searched_paths",)

    def __init__(self, searched_paths: Iterable[Path] = ()) -> None:
        self.searched_paths = tuple(searched_paths)

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        if self.searched_paths:
            joined = ", ".join(str(p) for p in self.searched_paths)
            return f"ForestRegistryAbsent(searched_paths=[{joined}])"
        return "ForestRegistryAbsent()"


# ─── PathConfig dataclass ───

@dataclasses.dataclass(frozen=True)
class PathConfig:
    """Resolved path configuration for one (profile, overrides) tuple.

    Frozen / read-only after construction so downstream code cannot mutate
    discovered paths. Construct fresh via resolve_paths() if a new
    (profile, overrides) is needed.

    All Path fields are absolute and expanded (~ resolved, env vars resolved).
    The forests_yaml field is either a Path (registry present) or a
    ForestRegistryAbsent sentinel (registry not found).
    """

    home: Path
    config_path: Path
    config_loaded: bool
    config_data: Mapping[str, Any]
    skills_source: Path
    forests_yaml: Union[Path, ForestRegistryAbsent]
    gates_dir: Path
    doctrine_dir: Path
    templates_dir: Path
    dibs_dir: Path
    claude_skills_install: Path
    codex_skills_install: Path
    gemini_skills_install: Path
    dib_trees: tuple  # tuple[Path, ...] of known DIB tree roots
    profile: Optional[str]
    overrides_applied: Mapping[str, str]

    # ─── Convenience accessors (the common cases get named methods) ───

    def resolve_alias(self, alias_or_label: str) -> Union[Path, str]:
        """Resolve an `@<scope>/<rest>` alias to a filesystem path.

        SEMANTIC resolution belongs to forests.yaml, NOT to paths.py — see the
        boundary contract in the module docstring. This method is a CONVENIENCE
        WRAPPER that loads the registry via _load_forests_yaml() and delegates.

        At Levels 0-2 (no registry installed or alias not defined), an
        unresolved alias returns as the original opaque string; the caller
        decides whether to WARN / FAIL.

        Returns:
            Path: when alias resolves cleanly
            str: when alias is unresolved (the original input)
        """
        if not alias_or_label.startswith("@"):
            # Not an alias; pass through.
            return alias_or_label
        if isinstance(self.forests_yaml, ForestRegistryAbsent):
            # No registry → opaque label.
            return alias_or_label

        # We're here because a registry exists. Defer to the registry parser.
        # This module ships a minimal inline parser so paths.py is
        # self-contained; downstream tooling may use a richer YAML library.
        registry = _read_forests_yaml(self.forests_yaml)
        aliases = registry.get("aliases", {}) if registry else {}
        for prefix, target in aliases.items():
            if alias_or_label.startswith(prefix):
                rest = alias_or_label[len(prefix):]
                resolved = _expand_path(str(target).rstrip("/") + "/" + rest, self)
                return resolved
        # Alias prefix not declared — opaque label.
        return alias_or_label

    def effective_authority_chain(self, dib_path: Path) -> dict:
        """Compute the query-time effective authority overlay for a DIB.

        The effective authority context is a query-time view, not a persisted
        sidecar. This resolver returns only the scaffold; the algorithm walking
        T1 (implicit folder parent chain) → T2 (Governing DIBs: citations) →
        T3 (scope_attached: ambient) → T4 (failsafe sweep, deferred) is the
        /dib skill's scope.

        This method returns the data shape /dib fills:

            {
                "target": <dib_path>,
                "t1_implicit_lineage": [<list of ancestor .dib/ folders>],
                "t2_explicit_citations": [<list of cited DIBs from Governing DIBs: field>],
                "t3_ambient_scope_attached": [<list of scope_attached entries matching this scope>],
                "t4_failsafe_sweep": None,        # deferred
                "registry_present": <bool>,
                "level": <0..5>,
            }

        Stub implementation: returns the data structure with T1 computed from
        filesystem walk (works without registry), T2/T3 = empty unless
        registry present (then enumerated from forests.yaml), T4 = None.
        """
        result = {
            "target": Path(dib_path).expanduser().resolve(),
            "t1_implicit_lineage": _walk_implicit_lineage(dib_path),
            "t2_explicit_citations": [],   # filled by /dib skill walking DIB.md header
            "t3_ambient_scope_attached": [],
            "t4_failsafe_sweep": None,
            "registry_present": not isinstance(self.forests_yaml, ForestRegistryAbsent),
            "level": _detect_level(self),
        }
        if result["registry_present"]:
            registry = _read_forests_yaml(self.forests_yaml)
            if registry:
                # T3 scope_attached: filter entries whose applies_to matches this
                # scope. This resolver emits raw entries; the relevance provider
                # (Level 4) does selection.
                result["t3_ambient_scope_attached"] = registry.get("scope_attached", []) or []
        return result


# ─── Public resolver API ───

def resolve_paths(
    profile: Optional[str] = None,
    overrides: Optional[Mapping[str, str]] = None,
) -> PathConfig:
    """Resolve all paths via env → config → compiled default chain.

    Bootstrap rule:
        1. Resolve AGENTIC_SYSTEMS_CONFIG (env value, else $HOME-derived default).
        2. Load that config file if it exists.
        3. Resolve AGENTIC_SYSTEMS_HOME with env → config → default chain.
        4. Resolve remaining paths with env → config → home-derived default chain.

    Per-path overrides (passed as `overrides` dict) take precedence over all
    three layers — the highest-priority layer, used for tests and one-off
    operations that need to pin a path independent of env / config / default.

    Args:
        profile: Optional config profile name (selects a named sub-section in
            config.yaml; reserved for future multi-profile config files).
        overrides: Optional per-variable explicit overrides, e.g.
            {"AGENTIC_SYSTEMS_HOME": "/tmp/dib-impl-run/agentic-systems-home"}.

    Returns:
        A fresh, frozen PathConfig.
    """
    overrides = dict(overrides or {})
    overrides_applied: dict = {}

    # ─── Bootstrap step 1: locate AGENTIC_SYSTEMS_CONFIG ───
    # We need the home directory's tentative location to compute the config
    # path default. Use the env value or compiled default — config has not
    # yet been loaded.
    tentative_home_str = (
        overrides.get("AGENTIC_SYSTEMS_HOME")
        or os.environ.get("AGENTIC_SYSTEMS_HOME")
        or _DEFAULT_HOME
    )
    tentative_home = _expand_path(tentative_home_str)

    config_path_str = (
        overrides.get("AGENTIC_SYSTEMS_CONFIG")
        or os.environ.get("AGENTIC_SYSTEMS_CONFIG")
        or str(tentative_home / _DEFAULT_CONFIG_BASENAME)
    )
    config_path = _expand_path(config_path_str)
    if "AGENTIC_SYSTEMS_CONFIG" in overrides:
        overrides_applied["AGENTIC_SYSTEMS_CONFIG"] = config_path_str

    # ─── Bootstrap step 2: load config if it exists ───
    config_loaded = False
    config_data: dict = {}
    if config_path.exists() and config_path.is_file():
        try:
            config_data = _load_yaml(config_path)
            config_loaded = True
        except Exception as exc:
            # Malformed config is a defect (analogous to malformed manifest
            # per forests-yaml-schema-v4.md §6 distinction). Surface loudly.
            print(
                f"warning: failed to parse {config_path}: {exc}",
                file=sys.stderr,
            )
            config_data = {}

    # If a profile is named, select that sub-section.
    if profile is not None:
        config_data = config_data.get("profiles", {}).get(profile, {}) or {}

    # ─── Bootstrap step 3: final AGENTIC_SYSTEMS_HOME resolution ───
    home_str = _resolve(
        var="AGENTIC_SYSTEMS_HOME",
        overrides=overrides,
        config_data=config_data,
        default=_DEFAULT_HOME,
        overrides_applied=overrides_applied,
    )
    home = _expand_path(home_str)

    # ─── Step 4: remaining paths with home-derived defaults ───
    skills_source_str = _resolve(
        var="AGENTIC_SYSTEMS_SKILLS_SOURCE",
        overrides=overrides,
        config_data=config_data,
        default=str(home / _DEFAULT_SKILLS_SOURCE_REL),
        overrides_applied=overrides_applied,
    )
    skills_source = _expand_path(skills_source_str)

    claude_skills_install_str = _resolve(
        var="CLAUDE_SKILLS_INSTALL",
        overrides=overrides,
        config_data=config_data,
        default=_DEFAULT_CLAUDE_SKILLS_INSTALL,
        overrides_applied=overrides_applied,
    )
    claude_skills_install = _expand_path(claude_skills_install_str)

    codex_skills_install_str = _resolve(
        var="CODEX_SKILLS_INSTALL",
        overrides=overrides,
        config_data=config_data,
        default=_DEFAULT_CODEX_SKILLS_INSTALL,
        overrides_applied=overrides_applied,
    )
    codex_skills_install = _expand_path(codex_skills_install_str)

    gemini_skills_install_str = _resolve(
        var="GEMINI_SKILLS_INSTALL",
        overrides=overrides,
        config_data=config_data,
        default=_DEFAULT_GEMINI_SKILLS_INSTALL,
        overrides_applied=overrides_applied,
    )
    gemini_skills_install = _expand_path(gemini_skills_install_str)

    # DIB_TREES: comma-separated absolute paths.
    dib_trees_raw = _resolve(
        var="DIB_TREES",
        overrides=overrides,
        config_data=config_data,
        default="",
        overrides_applied=overrides_applied,
    )
    dib_trees: tuple = tuple(
        _expand_path(p.strip())
        for p in (dib_trees_raw or "").split(",")
        if p.strip()
    )

    # ─── Locate forests.yaml ───
    # Search order: $AGENTIC_SYSTEMS_HOME/forests.yaml first; downstream
    # callers may also look at <project-root>/forests.yaml, but that requires
    # project-context awareness this module deliberately does not have.
    candidate = home / _DEFAULT_FORESTS_YAML_BASENAME
    forests_yaml: Union[Path, ForestRegistryAbsent]
    if candidate.exists() and candidate.is_file():
        forests_yaml = candidate
    else:
        forests_yaml = ForestRegistryAbsent(searched_paths=(candidate,))

    return PathConfig(
        home=home,
        config_path=config_path,
        config_loaded=config_loaded,
        config_data=config_data,
        skills_source=skills_source,
        forests_yaml=forests_yaml,
        gates_dir=home / "_gates",
        doctrine_dir=home / "doctrine",
        templates_dir=home / "templates",
        dibs_dir=home / "dibs",
        claude_skills_install=claude_skills_install,
        codex_skills_install=codex_skills_install,
        gemini_skills_install=gemini_skills_install,
        dib_trees=dib_trees,
        profile=profile,
        overrides_applied=dict(overrides_applied),
    )


# ─── Internal helpers ───

def _resolve(
    var: str,
    overrides: Mapping[str, str],
    config_data: Mapping[str, Any],
    default: str,
    overrides_applied: dict,
) -> str:
    """Apply the resolution chain for a single variable.

    Priority: overrides > env > config > default.

    The override layer is HIGHEST priority — above env — because it is used
    for tests + explicit caller intent. The env-var layer is the documented
    first layer for user-facing use; overrides exist on top for test isolation.
    """
    if var in overrides:
        value = overrides[var]
        overrides_applied[var] = value
        return value
    env_val = os.environ.get(var)
    if env_val:
        return env_val
    # config.yaml uses lowercase keys per YAML convention; map env-var name.
    config_key = var.lower()
    cfg_val = config_data.get(config_key) if isinstance(config_data, Mapping) else None
    if cfg_val:
        return str(cfg_val)
    return default


def _expand_path(value: Union[str, Path], path_config: Optional[PathConfig] = None) -> Path:
    """Expand ~ and env vars in a path string, returning a resolved Path.

    If a PathConfig is provided, also expands <project-root> placeholders to
    the empty string; project-root awareness is downstream tooling's
    responsibility. paths.py owns physical discovery, not project context.
    """
    if isinstance(value, Path):
        return value
    s = os.path.expandvars(str(value))
    s = os.path.expanduser(s)
    # Placeholder handling; see /dib for the proper project-root resolver layer.
    s = s.replace("<project-root>", os.environ.get("PROJECT_ROOT", "."))
    return Path(s).resolve() if Path(s).is_absolute() else Path(s).expanduser()


def _load_yaml(path: Path) -> dict:
    """Load a YAML file. Uses PyYAML if available; falls back to minimal parse.

    A minimal parser fallback keeps paths.py usable on systems without PyYAML
    installed during install.sh bootstrap. The minimal parser handles the
    subset of YAML the forests.yaml schema uses: nested maps, string scalars,
    lists, comments. Production deployments should install PyYAML for richer
    YAML support.
    """
    try:
        import yaml  # type: ignore[import-not-found]
        with path.open() as f:
            return yaml.safe_load(f) or {}
    except ImportError:
        # Minimal fallback parser. Handles the forests.yaml schema subset.
        return _minimal_yaml_parse(path.read_text())


def _minimal_yaml_parse(text: str) -> dict:
    """A deliberately small YAML parser sufficient for forests.yaml + config.yaml.

    Handles:
      - Comments (# to end of line)
      - Top-level + nested mappings (key: value)
      - List items at any indent (- value or - key: value)
      - String / int / bool / null scalars
      - Mapping nesting via indentation (2 spaces)

    Does NOT handle: anchors / refs, multi-line strings, block scalars (| / >),
    inline maps/lists, complex tags. For these, install PyYAML.

    The fallback exists ONLY to let paths.py operate during install.sh's
    bootstrap phase. Once PyYAML is available, _load_yaml() uses it instead.
    """
    # Strip comments + blank lines, track indentation.
    lines = []
    for raw_line in text.splitlines():
        # Remove inline comments but preserve # inside quoted strings (best-effort).
        in_quote = None
        cleaned_chars = []
        for ch in raw_line:
            if in_quote:
                cleaned_chars.append(ch)
                if ch == in_quote:
                    in_quote = None
            elif ch in ('"', "'"):
                in_quote = ch
                cleaned_chars.append(ch)
            elif ch == "#":
                break
            else:
                cleaned_chars.append(ch)
        cleaned = "".join(cleaned_chars).rstrip()
        if not cleaned.strip():
            continue
        lines.append(cleaned)

    return _parse_yaml_block(lines, indent=0)[0]


def _parse_yaml_block(lines: list, indent: int) -> tuple:
    """Recursively parse a YAML block at a given indent depth.

    Returns (parsed_value, next_line_index).
    """
    result: Any = None
    i = 0
    while i < len(lines):
        line = lines[i]
        cur_indent = len(line) - len(line.lstrip(" "))
        if cur_indent < indent:
            return result if result is not None else {}, i
        stripped = line.strip()

        # List item at this indent?
        if stripped.startswith("- "):
            if result is None:
                result = []
            if not isinstance(result, list):
                # Inconsistent block — treat as terminator.
                return result, i
            item_text = stripped[2:].strip()
            if ":" in item_text and not _looks_like_value(item_text):
                # List of mappings — start a sub-mapping.
                key, _, value = item_text.partition(":")
                key = key.strip().strip('"').strip("'")
                value = value.strip()
                sub_map: dict = {}
                if value:
                    sub_map[key] = _scalar(value)
                else:
                    # Multi-line mapping starting at next indent.
                    sub_val, consumed = _parse_yaml_block(lines[i+1:], indent=cur_indent + 2)
                    sub_map[key] = sub_val
                    i += consumed
                # Continue collecting additional keys at the same indent (still inside this list item).
                j = i + 1
                while j < len(lines):
                    next_line = lines[j]
                    next_indent = len(next_line) - len(next_line.lstrip(" "))
                    next_stripped = next_line.strip()
                    if next_indent <= cur_indent:
                        break
                    if next_stripped.startswith("- "):
                        break
                    if ":" in next_stripped:
                        k, _, v = next_stripped.partition(":")
                        k = k.strip().strip('"').strip("'")
                        v = v.strip()
                        if v:
                            sub_map[k] = _scalar(v)
                        else:
                            inner_val, inner_consumed = _parse_yaml_block(lines[j+1:], indent=next_indent + 2)
                            sub_map[k] = inner_val
                            j += inner_consumed
                    j += 1
                result.append(sub_map)
                i = j - 1
            else:
                # Scalar list item.
                result.append(_scalar(item_text))
            i += 1
            continue

        # Key: value mapping at this indent?
        if ":" in stripped:
            if result is None:
                result = {}
            if not isinstance(result, dict):
                return result, i
            key, _, value = stripped.partition(":")
            key = key.strip().strip('"').strip("'")
            value = value.strip()
            if value:
                if value.startswith("[") and value.endswith("]"):
                    # Inline list.
                    inner = value[1:-1].strip()
                    if not inner:
                        result[key] = []
                    else:
                        result[key] = [_scalar(p.strip()) for p in inner.split(",")]
                elif value.startswith("{") and value.endswith("}"):
                    # Inline mapping (best-effort).
                    inner = value[1:-1].strip()
                    result[key] = _parse_inline_mapping(inner)
                else:
                    result[key] = _scalar(value)
            else:
                # Multi-line — recurse at deeper indent.
                sub_val, consumed = _parse_yaml_block(lines[i+1:], indent=cur_indent + 2)
                result[key] = sub_val
                i += consumed
            i += 1
            continue

        i += 1

    return result if result is not None else {}, i


def _parse_inline_mapping(text: str) -> dict:
    """Parse a `key: value, key: value` inline mapping (best-effort)."""
    out: dict = {}
    # Split on top-level commas only.
    parts = []
    depth = 0
    buf = []
    for ch in text:
        if ch == "{":
            depth += 1
            buf.append(ch)
        elif ch == "}":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    for p in parts:
        if ":" in p:
            k, _, v = p.partition(":")
            out[k.strip().strip('"').strip("'")] = _scalar(v.strip())
    return out


def _scalar(s: str) -> Any:
    """Parse a YAML scalar into Python type."""
    s = s.strip()
    if s.startswith('"') and s.endswith('"'):
        return s[1:-1]
    if s.startswith("'") and s.endswith("'"):
        return s[1:-1]
    if s == "true":
        return True
    if s == "false":
        return False
    if s in ("null", "~", ""):
        return None
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _looks_like_value(text: str) -> bool:
    """Heuristic: does `text` look like `key: value` where value is non-empty?"""
    if ":" not in text:
        return False
    _, _, after = text.partition(":")
    return bool(after.strip())


def _read_forests_yaml(path: Union[Path, ForestRegistryAbsent]) -> dict:
    """Read the forests.yaml registry into a dict.

    Returns {} if path is absent / unparseable. Callers handle escalation logic
    themselves; this helper does not editorialize.
    """
    if isinstance(path, ForestRegistryAbsent):
        return {}
    try:
        return _load_yaml(path)
    except Exception as exc:
        print(f"warning: failed to parse forests.yaml at {path}: {exc}", file=sys.stderr)
        return {}


def _walk_implicit_lineage(dib_path: Union[str, Path]) -> list:
    """Walk filesystem upward to enumerate ancestor `.dib/` folders (T1 chain).

    T1 implicit folder parent is the nearest enclosing `.dib/`. The chain is
    the sequence of `.dib/` ancestors. The walk stops at the first non-`.dib/`
    ancestor; the upward walk respects the same boundary by convention:
    enumerate all `.dib/` ancestors up to filesystem root.
    """
    chain = []
    p = Path(dib_path).expanduser().resolve()
    cur = p.parent if p.is_file() else p
    while cur != cur.parent:
        if cur.name.endswith(".dib") or cur.suffix == ".dib":
            chain.append(cur)
        cur = cur.parent
    return chain


def _detect_level(pc: PathConfig) -> int:
    """Detect the progressive-enhancement level currently in effect.

    Levels:
      0 — single DIB; nothing else
      1 — nested DIB tree (filesystem position only)
      2 — explicit governing references (opaque labels OK)
      3 — forest/scope registry present
      4 — relevance provider installed
      5 — strict validation / enforcement

    This is a CAPABILITY detection — what's available — not what a particular
    DIB is doing. The /dib skill + validators do the per-DIB level assessment.
    """
    if isinstance(pc.forests_yaml, ForestRegistryAbsent):
        # No registry → can serve Level 0-2; cannot serve Level 3+.
        return 2
    registry = _read_forests_yaml(pc.forests_yaml)
    if not registry:
        return 2
    providers = registry.get("providers", {}) or {}
    relevance = providers.get("relevance") if isinstance(providers, Mapping) else None
    if relevance and isinstance(relevance, Mapping):
        provider_kind = relevance.get("provider")
        if provider_kind and provider_kind != "none":
            return 4   # provider installed
        return 3       # slot exists but provider: none
    return 3           # registry present, no relevance slot


# ─── CLI emit-env (called by install.sh to import resolved paths into Bash) ───

def _emit_env(pc: PathConfig) -> str:
    """Emit a shell-source-compatible env-var dump of the resolved PathConfig.

    Used by install.sh to learn resolved targets without re-implementing the
    resolution chain in Bash. Invocation:

        eval "$(python3 lib/paths.py --emit-env)"

    The output is intentionally Bash-compatible; values are quoted absolute
    paths.
    """
    lines = [
        f'AGENTIC_SYSTEMS_HOME="{pc.home}"',
        f'AGENTIC_SYSTEMS_CONFIG="{pc.config_path}"',
        f'AGENTIC_SYSTEMS_SKILLS_SOURCE="{pc.skills_source}"',
        f'CLAUDE_SKILLS_INSTALL="{pc.claude_skills_install}"',
        f'CODEX_SKILLS_INSTALL="{pc.codex_skills_install}"',
        f'GEMINI_SKILLS_INSTALL="{pc.gemini_skills_install}"',
        f'AGENTIC_SYSTEMS_GATES_DIR="{pc.gates_dir}"',
        f'AGENTIC_SYSTEMS_DOCTRINE_DIR="{pc.doctrine_dir}"',
        f'AGENTIC_SYSTEMS_TEMPLATES_DIR="{pc.templates_dir}"',
        f'AGENTIC_SYSTEMS_DIBS_DIR="{pc.dibs_dir}"',
    ]
    if pc.dib_trees:
        joined = ",".join(str(p) for p in pc.dib_trees)
        lines.append(f'DIB_TREES="{joined}"')
    if isinstance(pc.forests_yaml, Path):
        lines.append(f'AGENTIC_SYSTEMS_FORESTS_YAML="{pc.forests_yaml}"')
    else:
        lines.append('AGENTIC_SYSTEMS_FORESTS_YAML=""  # absent; escalation may apply')
    lines.append(f'# resolved by lib/paths.py')
    return "\n".join(lines)


def _cli(argv: list) -> int:
    """Minimal CLI entrypoint. Supports:

        python3 paths.py --emit-env       # emit resolved env-var lines
        python3 paths.py --show           # human-readable summary
        python3 paths.py --self-check     # sanity-check the resolver

    Used by install.sh and developer-facing introspection.
    """
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[1]
    overrides = {}
    # Parse --override KEY=VALUE pairs.
    for tok in argv[2:]:
        if tok.startswith("--override="):
            kv = tok[len("--override="):]
            if "=" in kv:
                k, _, v = kv.partition("=")
                overrides[k] = v

    pc = resolve_paths(overrides=overrides)

    if cmd == "--emit-env":
        print(_emit_env(pc))
        return 0
    if cmd == "--show":
        for f in dataclasses.fields(pc):
            value = getattr(pc, f.name)
            print(f"{f.name}: {value}")
        return 0
    if cmd == "--self-check":
        # Verify that resolve_paths() returns a PathConfig and the resolution
        # chain works. Exit 0 = pass, 1 = fail.
        assert isinstance(pc, PathConfig)
        assert isinstance(pc.home, Path)
        assert pc.home.is_absolute() or str(pc.home).startswith("~"), \
            f"home should be absolute or ~-prefixed, got {pc.home}"
        # Resolution chain — override > env > config > default.
        test_pc = resolve_paths(overrides={"AGENTIC_SYSTEMS_HOME": "/tmp/test-home"})
        assert str(test_pc.home).endswith("test-home"), \
            f"override didn't take precedence: got {test_pc.home}"
        print("paths.py self-check: PASS")
        return 0
    print(f"unknown command: {cmd}", file=sys.stderr)
    return 2


# ─── Default singleton ───
#
# Tools that need multi-root or test isolation MUST call resolve_paths()
# directly with their own overrides/profile, NOT mutate DEFAULT_PATHS (which
# is frozen anyway).

DEFAULT_PATHS = resolve_paths()


if __name__ == "__main__":
    sys.exit(_cli(sys.argv))
