# `artifacts/` — the design law (DIBs + companion specs)

`artifacts/` holds the **governing law** of the DIB system: the Durable Intent Briefs (DIBs) that say *what good looks like*, and the companion specs that turn that intent into binding architecture contracts. Everything downstream — every synthesized spec, every line of substrate — answers to what is written here.

This is one of three **authoring-chain** entrypoints (law → synthesis → implementation); `auto-evals-intro.md` is the fourth, covering the parallel verification arm. The release **describes** this corpus and ships representative law rather than every internal revision — you can understand the layer's role without the full version history present.

## Where it sits in the pipeline

```
DIB  →  Phase Contract Brief  →  Spec  →  Implementation
(intent)      (phase contract)     (how)      (code)

         … with Scenarios + Evals as a parallel verification arm
```

`artifacts/` owns the **left edge** — the DIB (pure intent) plus the companion-spec architecture contract that sits just beneath it. It does not describe tooling choreography or file layouts; that is the synthesis layer's job. Its authority is highest: when a lower layer contradicts a DIB, the lower layer is the defect, not the DIB.

## What a reader finds

- **Root and child DIBs.** A cross-cutting root DIB establishes the shared intent and authority architecture; child DIBs — one for the DIB system itself, one for the shared-skill layer — specialize it without silently weakening root constraints. Each DIB is a living-current document paired with immutable version snapshots.
- **Companion specs.** A small family of architecture-contract documents binding the "what" beneath the DIBs: cross-layer architecture and authority contracts, DIB folder versioning and lineage, source-publish discipline, and validation, staleness, and touchpoints. They override lower specs and defer to DIBs.

## Representative examples (described)

- *A root DIB* naming the non-negotiables — a single design concept must not have competing sources of truth; high-authority systems must be harder to change than ordinary workflow helpers; optional infrastructure must strengthen a system when present rather than obligate it when absent (progressive enhancement, not progressive obligation).
- *A cross-layer architecture companion spec* fixing the authority contracts between the intent, contract, and generated layers — including the rule that a generated/derived layer is disposable, so the canonical source must stand alone if that layer is gone.

## How it connects to the other two layers

- **→ synthesis/** — the DIBs and companion specs here are the *input authority* the synthesis layer's per-phase specs and decision records elaborate and reason from. Provenance in synthesis always points back up to this law.
- **→ implementation/** — the substrate and skills that execute the methodology are **deployment artifacts** generated to satisfy this law; if code disagrees with a DIB, the DIB wins and the code regenerates.
- See `auto-evals-intro.md` for the verification arm that tests whether an implementation actually satisfies the intent written here.

---

*`artifacts/` is where intent becomes law. It defines what good looks like and what must stay separate; the layers below it inherit that authority and may specialize it, but never quietly override it.*
