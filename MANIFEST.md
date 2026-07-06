# Release Manifest

## Release Identity

| Field | Value |
|---|---|
| Release | DIB System |
| Version | 0.1.0 |
| Date | 2026-07-06 |
| License | PolyForm Noncommercial 1.0.0 - source-available (see `LICENSE.md`) |
| Scope | Installable DIB-system substrate, `/dib` skill source, provider publisher, validation helpers, and methodology docs. |

This manifest inventories this repository only. The companion shared-skills
repository is a separate release surface.

## Shipped Surfaces

| Path | Status | Purpose |
|---|---|---|
| `README.md` | shipped | Repo front door and install orientation. |
| `LICENSE.md` | shipped | Source-available license terms and commercial-use reservation. |
| `SECURITY.md` | shipped | Install-time trust and behavior disclosure. |
| `RELEASE-NOTES.md` | shipped | v0.1.0 release notes. |
| `KNOWN-LIMITATIONS.md` | shipped | Known release boundaries. |
| `MANIFEST.md` | shipped | This inventory. |
| `INSTALL-PROOF.md` | shipped | Recorded installer dry-run result. |
| `install.sh` | shipped | Installer for the substrate and `/dib` provider skill. |
| `publish-skill.py` | shipped | Provider renderer for generated `SKILL.md` artifacts. |
| `docs/artifacts-README.md` | shipped | Orientation to the design-law layer. |
| `docs/auto-evals-intro.md` | shipped | Verification-arm and claim-semantics intro. |
| `docs/dib-skill.md` | shipped | Public DIB skill doctrine reference. |
| `docs/implementation-README.md` | shipped | Orientation to the executing substrate and skill-source layer. |
| `docs/pipeline-story.md` | shipped | Narrative DIB pipeline map. |
| `docs/synthesis-README.md` | shipped | Orientation to the spec and decision-synthesis layer. |

## Substrate Source Inventory

| Path | Status | Purpose |
|---|---|---|
| `agentic-systems/README.md` | shipped | Mirror-layout substrate orientation. |
| `agentic-systems/REFRESH.md` | shipped | Recovery and refresh sidecar for the substrate source. |
| `agentic-systems/AGENTS.md` | shipped | Codex-facing edit gate for installed substrate files. |
| `agentic-systems/CLAUDE.md` | shipped | Claude-facing edit gate for installed substrate files. |
| `agentic-systems/config.yaml.template` | shipped | Optional local path-override template. |
| `agentic-systems/forests.yaml` | shipped | Default DIB-tree registry scaffold. |
| `agentic-systems/_gates/dib-write-gate.md` | shipped | DIB write-gate doctrine. |
| `agentic-systems/_gates/install-gate.sh` | shipped | Gate-install helper wrapper. |
| `agentic-systems/templates/dib-frontmatter-envelope.yaml` | shipped | DIB frontmatter template. |
| `agentic-systems/skills/dib/SKILL.md` | shipped | Canonical `/dib` skill source. |
| `agentic-systems/skills/dib/REFRESH.md` | shipped | `/dib` recovery and refresh sidecar. |
| `agentic-systems/skills/dib/VERSION.json` | shipped | `/dib` version metadata and content hash. |
| `agentic-systems/skills/dib/references/gate-cleanup.md` | shipped | DIB gate-cleanup reference. |
| `agentic-systems/skills/dib/references/op-contracts.md` | shipped | DIB lifecycle operation contracts. |
| `agentic-systems/skills/dib/references/pattern-library.md` | shipped | DIB pattern library. |
| `agentic-systems/lib/paths.py` | shipped | Path resolver and self-check. |
| `agentic-systems/lib/provider_blocks.py` | shipped | Provider-block renderer support. |
| `agentic-systems/lib/dib_schema.py` | shipped | DIB schema enforcement helpers. |
| `agentic-systems/lib/dib_version_snapshots.py` | shipped | DIB version-snapshot writer. |
| `agentic-systems/lib/heal-dib-gate-block.py` | shipped | DIB-tree gate-block detector and repair helper. |
| `agentic-systems/lib/validators/__init__.py` | shipped | Validator package entrypoint. |
| `agentic-systems/lib/validators/__main__.py` | shipped | Validator command module. |
| `agentic-systems/lib/validators/core.py` | shipped | Shared validator primitives. |
| `agentic-systems/lib/validators/fm_authority_resolution.py` | shipped | Authority-resolution validator. |
| `agentic-systems/lib/validators/fm_deferrals.py` | shipped | Deferral-related validator. |
| `agentic-systems/lib/validators/fm_dib_schema.py` | shipped | DIB schema validator. |
| `agentic-systems/lib/validators/fm_gate_placement.py` | shipped | Gate-placement validator. |
| `agentic-systems/lib/validators/fm_misc.py` | shipped | Miscellaneous validator checks. |
| `agentic-systems/lib/validators/fm_nested_governance.py` | shipped | Nested-governance validator. |
| `agentic-systems/lib/validators/fm_progressive_enhancement.py` | shipped | Progressive-enhancement validator. |
| `agentic-systems/lib/validators/fm_publisher.py` | shipped | Published-skill artifact validator. |
| `agentic-systems/lib/validators/fm_refresh.py` | shipped | Refresh-sidecar validator. |
| `agentic-systems/lib/validators/fm_version_snapshots.py` | shipped | Version-snapshot validator. |

## Not Shipped Here

- The companion shared-skills suite. Install it from the shared-skills repository
  when you want `auto-evals`, `completeness-map`, `deferrals`,
  `orthogonal-audit-review`, or `root-cause`.
- The full design corpus and historical decision trail. This repo describes
  that corpus through the docs, but it does not bundle every source artifact.
- Provider runtime directories. The installer writes to provider skill
  directories only when the user opts those targets in.

## Integrity Notes

- Release files are source-available, not OSI-approved "open source."
- Internal relative Markdown links are expected to resolve within this repo.
- Installer behavior is previewed in `INSTALL-PROOF.md`; run `./install.sh
  --dry-run` in your own environment before installing.
