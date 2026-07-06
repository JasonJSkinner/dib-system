# `synthesis/` — how decisions were synthesized (specs + decision records)

`synthesis/` is the **reasoning layer** between intent and execution. It holds the per-phase specs that translate the design law into concrete, buildable contracts, and the decision records that capture *why* each contested choice landed the way it did. If `artifacts/` is the law, `synthesis/` is the legislative history plus the implementing detail.

This is one of three **authoring-chain** entrypoints (law → synthesis → implementation); `auto-evals-intro.md` is the fourth, covering the parallel verification arm. The release **describes** this corpus and ships representative specs and decisions rather than every snapshot, handoff, and review produced along the way.

## Where it sits in the pipeline

```
DIB  →  Phase Contract Brief  →  Spec  →  Implementation
(intent)      (phase contract)     (how)      (code)

         … with Scenarios + Evals as a parallel verification arm
```

`synthesis/` owns the **middle** — the Spec stage — and also carries a cross-cutting provenance trail that spans the whole chain. A spec here is concrete but the least authoritative layer: it must yield to the companion specs and DIBs above it.

## What a reader finds

- **Per-phase specs.** A numbered family elaborating the companion-spec contracts into buildable detail — cross-layer architecture, folder and versioning mechanics, source-publish, validation and staleness, and the DIB completeness layer (closure-vs-correctness). Each is versioned, with a patch history tying every change back to a decision.
- **Decision records.** The durable trail of synthesized decisions — top-down authority and upward-edit gating, durable-vs-derived companions, cross-tree precedence, progressive-enhancement adapter boundaries, and more. Each states the decision, the alternatives considered, and its disposition.
- **Design-state snapshots and reviews** that capture the system's shape at a point in time and the reconciliations that got it there.

## Representative examples (described)

- *A completeness-layer spec* pinning the closure-vs-correctness discipline — that "does every intended consumer get what they need through the intended surface" is a distinct question from "is the code correct," and must be inspected independently rather than assumed to fall out of correctness review.
- *A decision record on top-down authority* establishing that intent flows down and edits to higher layers are gated — the rule the entire authority hierarchy rests on.

## How it connects to the other two layers

- **← artifacts/** — every spec and decision here derives from, and cites, the DIBs and companion specs. When a decision record and a DIB disagree, the DIB governs and the record is the one that must change.
- **→ implementation/** — the specs here are the direct contract the executing substrate and skills are built against; the completeness-layer spec, for example, defines the sidecar the completeness-map skill produces.
- See `auto-evals-intro.md` — the verification arm consumes these specs as the resolved "how" when it checks an implementation against intent.

---

*`synthesis/` is where intent becomes buildable and every hard call is written down. The specs bind the "how"; the decision records preserve the "why" so a later reader can see the reasoning, not just the result.*
