# `implementation/` — the executing substrate + skill sources

`implementation/` is where the methodology **runs**. It holds the agentic-systems substrate — the shared, opt-in infrastructure a machine materializes to make DIB tooling stronger — and the source of the DIB lifecycle skill that authors, validates, and repairs DIBs. If `artifacts/` is the law and `synthesis/` is how it was worked out, this layer is the machinery that executes it.

This is one of three **authoring-chain** entrypoints (law → synthesis → implementation); `auto-evals-intro.md` is the fourth, covering the parallel verification arm. This repo ships the DIB-system substrate and `/dib` skill source; companion shared skills live in their own repository.

## Where it sits in the pipeline

```
DIB  →  Phase Contract Brief  →  Spec  →  Implementation
(intent)      (phase contract)     (how)      (code)

         … with Scenarios + Evals as a parallel verification arm
```

`implementation/` owns the **right edge** — the Implementation stage — but it is also the *engine* that drives DIB authoring: the `/dib` skill here is what an agent invokes to create, edit, validate, and repair DIBs. The companion shared-skills repo covers completeness maps, evals, deferrals, orthogonal audit, and root-cause analysis. These are **deployment artifacts** — generated to satisfy the law, regenerable from it, never the governing source themselves.

## What a reader finds

- **The agentic-systems substrate** — an opt-in, mirror-layout source tree that an installer materializes into a per-machine global home. It carries a scope registry for semantic resolution, a single path-resolver module for physical discovery, a canonical write-gate doctrine, DIB-tree templates, and registered tree roots for organization- and user-scope DIBs. Everything is **progressive enhancement**: a base DIB stays valid with none of it installed.
- **Skill source** — the provider-neutral DIB lifecycle skill, plus references and version metadata. Companion skills for completeness mapping, eval generation, deferrals, orthogonal audit, and root-cause analysis are intentionally split into the shared-skills repository.
- **An installer and publish flow** bridging the in-repo source to runtime targets, plus validators guarding the substrate's contracts.

## Representative examples (described)

- *The DIB skill* — creates, versions, validates, and repairs DIB folders, enforcing the write-gate and immutable-snapshot rules the specs define.
- *The companion completeness-map skill* — in the shared-skills repo, derives the closure-dimension sidecar from a DIB's completeness section and its governing law; that sidecar is what the verification arm then pins its scenarios to.

## How it connects to the other two layers

- **← artifacts/** — this substrate exists to serve the DIBs; when it disagrees with the law, the law wins and the substrate regenerates.
- **← synthesis/** — the skills and substrate are built directly against the per-phase specs and their decision records; a spec change is what licenses a substrate change.
- See `auto-evals-intro.md` — the companion eval/scenario skill is the verification arm that closes the loop, testing whether this executing layer actually satisfies the intent in `artifacts/`.

## Provider notes

The core above is provider-neutral. The substrate deliberately separates provider-neutral skill sources from provider-specific adapters, so the same DIB methodology runs under more than one agent provider (e.g. Claude, Codex) without forking the meaning of the underlying system. An adapter may optimize for a given provider, but it must not silently change what a DIB means.

---

*`implementation/` is where the law and its specs become running machinery. The substrate is optional infrastructure that makes DIBs stronger when present; `/dib` is the hand that authors and validates them — always downstream of, and regenerable from, the law it serves.*
