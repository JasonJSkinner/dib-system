# Release Notes - v0.1.0

**Release:** DIB System  
**Date:** 2026-07-06

This is the initial public release of the DIB System repository: the installable
substrate and `/dib` skill for design-intent-driven agent work.

## What Ships

| Component | What it is |
|---|---|
| DIB methodology docs | The pipeline story, DIB skill reference, verification intro, and corpus-orientation docs under `docs/`. |
| `/dib` skill source | Canonical provider-neutral skill source plus references and version metadata under `agentic-systems/skills/dib/`. |
| Optional substrate | Mirror-layout `agentic-systems/` source for local DIB registry defaults, write-gate doctrine, templates, validators, and helper libraries. |
| Installer and publisher | `install.sh` plus `publish-skill.py` for materializing the substrate and publishing provider-specific `/dib` skill artifacts. |
| Trust disclosure | `SECURITY.md`, describing what executes, what writes, and what the gate does and does not enforce. |

## Split-Repo Scope

This repository is self-contained for `/dib` and the optional substrate. The
companion shared-skills repository carries the reusable skills for completeness
mapping, eval generation, deferrals, orthogonal audit, and root-cause analysis.
The two repositories can be adopted independently.

## License and Usage

Licensed under the PolyForm Noncommercial License 1.0.0. This project is
**source-available / public-source**, not OSI-approved "open source."
Noncommercial use is permitted under the license; commercial use requires a
separate written commercial license. See `LICENSE.md`.

## Patent Caveat

Public disclosure may affect future patent rights, especially outside the U.S.
This publication is a reputation and adoption choice, not a patent-preservation
strategy. Final license and patent language should be reviewed by IP counsel.

## Honest Scope

- This release ships the installable DIB-system repo, not the companion
  shared-skills repo.
- The design corpus behind the methodology is described, not fully bundled.
- The install proof is a recorded dry-run, not a live install on your machine.
- Enforcement is documentation-layer plus post-hoc validation, not a real-time
  tool-call blocker. Read `SECURITY.md` before installing.
