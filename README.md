# The DIB System

The DIB system is a provider-neutral way to keep design intent load-bearing through agent-assisted work. A **Durable Intent Brief** says what a design is for, what "good" means, and which principles and behavioral contracts downstream work must honor. The substrate in this repo gives that brief a practical lifecycle: installable `/dib` skill doctrine, local validation helpers, write-gate guidance, templates, and a small state/home layout for machines that want stronger DIB workflows.

Agent work tends to drift when the implementation layer becomes the only thing agents can see. The DIB system pushes the durable intent up front, then makes every later artifact answer to it: specs derive from it, builds implement it, validators check it, and verification work uses it as the governing law rather than treating the codebase's own tests as the full standard.

This repository ships the **`.agentic-systems` substrate** and the `/dib` skill — the shared foundation the wider ecosystem is built on. Other repos build on this substrate; the companion **shared-skills** repo (provider-neutral skills for completeness mapping, eval generation, deferrals, orthogonal audit, and root-cause analysis) is one of them, and more will follow. This repo is self-contained: `/dib` and the optional substrate install and run on their own, with no companion repo required.

## What Ships Here

| Surface | Purpose |
|---|---|
| `agentic-systems/` | The **`.agentic-systems` substrate** — the foundational layer reused across the ecosystem's repos and plugins. Mirror-layout source for the substrate home: `/dib` skill source, validators, write-gate doctrine, templates, path resolver, and DIB-tree registry defaults. |
| `install.sh` | Idempotent installer for the substrate and `/dib` provider skill. Run it with `--dry-run` first. |
| `publish-skill.py` | Provider renderer the installer uses to publish the `/dib` `SKILL.md` for each opted-in provider. Bundled here so this repo installs standalone — it has no dependency on any other repo. |
| `docs/dib-skill.md` | Public doctrine reference for the DIB skill. |
| `docs/pipeline-story.md` | Narrative map from design intent to shipped, verified work. |
| `docs/artifacts-README.md` | Orientation to the design-law layer. |
| `docs/synthesis-README.md` | Orientation to the spec and decision-synthesis layer. |
| `docs/implementation-README.md` | Orientation to the executing substrate and skill-source layer. |
| `docs/auto-evals-intro.md` | Intro to the verification + repair arm of the pipeline — how `/auto-evals` generates evals and hands failures to `/root-cause`. (Both skills ship in the companion **shared-skills** repo.) |

## Install

Inspect before writing anything:

```bash
./install.sh --dry-run
```

The installer prints every action it would take and does not modify your substrate home, skill directories, or DIB trees. (It resolves paths through a short-lived temp file in your system temp directory, removed on exit.) Read `SECURITY.md` before a real install; it states what code runs, which categories of files are written, how provider skill directories are opted in, and what the write-gate does and does not enforce.

Typical install:

```bash
./install.sh
```

Useful flags:

| Flag | Meaning |
|---|---|
| `--dry-run` | Preview all actions; write nothing. |
| `--home=<path>` | Preview or install to a specific substrate home. |
| `--skip-skills` | Materialize the substrate home without publishing provider skills. |
| `--skills-only` | Publish only the `/dib` provider skill, without materializing the substrate home or healing DIB-tree gates. |
| `--create-provider=<name>` | Opt in a provider skill directory that does not already exist (`claude`, `codex`, or `gemini`). |
| `--skip-heal` | Skip DIB-tree gate healing. |

Provider skill installation is opt-in by existence: the installer writes to a provider's skills directory only if that directory already exists or you explicitly pass `--create-provider=<name>`.

## Release Files

| Document | What it covers |
|---|---|
| `LICENSE.md` | Source-available PolyForm Noncommercial 1.0.0 terms and commercial-use reservation. |
| `SECURITY.md` | Trust and install-time behavior disclosure. Read this before installing. |
| `RELEASE-NOTES.md` | What ships in v0.1.0 and the honest release scope. |
| `KNOWN-LIMITATIONS.md` | What this repo does not cover yet. |
| `MANIFEST.md` | Inventory of this repo's shipped public surface. |
| `INSTALL-PROOF.md` | Recorded installer dry-run result. |

## License

This project is **source-available / public-source** under the PolyForm Noncommercial License 1.0.0, **not** OSI-approved "open source." Noncommercial use is permitted under the license. Commercial use requires a separate written commercial license. See `LICENSE.md`.
