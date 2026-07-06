# `agentic-systems/` — mirror-layout source for `~/.agentic-systems/`

This directory is the in-repo source for what `install.sh` materializes at `$AGENTIC_SYSTEMS_HOME` (default `~/.agentic-systems/`). The mirror-layout pattern means:

- A reader looking at this directory tree sees what their machine will look like after `install.sh` runs.
- New paths added here become new paths under `~/.agentic-systems/` after install.
- There is no "test vs prod" dichotomy. The repo IS the install source.

## Layout

```text
agentic-systems/
├── README.md               # this file
├── forests.yaml            # forest/scope registry
├── config.yaml.template    # per-machine config override template
├── lib/
│   └── paths.py            # single resolver source-of-truth
├── _gates/
│   └── dib-write-gate.md   # doctrine path
├── doctrine/               # canonical doctrine documents
├── templates/              # DIB-tree templates
├── skills/                 # canonical skill sources
└── dibs/
    ├── organization/       # registered tree root: organization-scope DIBs
    └── user/               # registered tree root: user-scope DIBs
```

## Governing Behavior

- Forest manifests define registry location, schema, variants, constitutional events, absent-manifest fallback, and Level-3 optional-infrastructure framing.
- Cross-tree references use a declared syntax, resolution process, and alias-resolution responsibility boundary.
- Progressive enhancement follows a Level 0-5 ladder. This substrate materializes Level 3 infrastructure; downstream consumers must remain valid at Levels 0-2 without any of it installed.
- `paths.py` does physical discovery; `forests.yaml` does semantic resolution.
- `_gates/dib-write-gate.md` is the canonical doctrine path and defines the comment-marker convention.
- This substrate must be opt-in for downstream consumers; absence degrades capability, not validity.

## Install Boundary

`install.sh` is the bridge that materializes this source tree to runtime targets such as `~/.agentic-systems/` and provider skill directories. Override paths with installer flags or environment variables when testing or staging an install.

## Authority

This directory contains **deployment artifacts**: generated, regenerable from canonical sources, and not the governing source. If something here disagrees with the governing doctrine, the doctrine wins and this directory regenerates.

## Progressive-enhancement posture

This entire substrate is **opt-in**. A DIB that operates at Level 0 (single `DIB.md`, no manifest, no resolver, no validators) is fully valid without anything in this directory existing. The substrate's job is to make downstream tools *stronger when present*, not to make base DIBs harder to use.
