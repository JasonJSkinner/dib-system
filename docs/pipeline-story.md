# The DIB Pipeline — From Design Intent to Shipped, Verified Work

This is the narrative that ties the suite together. The individual skill docs tell you *what each piece is*; this doc tells you *how a design flows through them* — from the first written statement of intent to a build you can accept with an honest, bounded claim about what was actually verified.

The pipeline exists to solve one problem: **agent-assisted work is fast but drifts.** Without a durable statement of what "good" means, implementer agents make locally reasonable choices that add up to a globally wrong system, and evaluation suites end up mirroring the implementation instead of testing the intent behind it. The pipeline is the set of edges that keeps intent load-bearing all the way to acceptance.

---

## The two arms

The work splits into an **authoring arm** and a **verification arm** that runs *parallel* to it — not as a final build step bolted on at the end.

```
  authoring arm  ────────────────────────────────────────────────►
   DIB   →   Phase Contract Brief   →   Phase Spec   →   Implementation
 (intent)     (phase contract)          (how)             (code)
     │                                                       ▲
     │ derives closure dimensions up front                   │
     ▼                                                        │
  Completeness Map ──(named input)──►  Auto-Evals ────────────┤
                                       Orthogonal Audit ──────┘
                                        verification arm ──────► Acceptance
```

The authoring arm makes the artifact increasingly concrete. The verification arm never authors it — it interrogates the finished implementation against the intent that governs it, from the outside in. Keeping the two arms independent is what makes a green result mean something: the agent that judges the work is not the agent that built it.

**Authority runs top-down.** When two governing documents disagree, a later, more concrete layer yields to an earlier, more abstract one — DIB overrides Phase Contract Brief overrides Spec. The load-bearing inversion: a lower layer that contradicts a higher one is **a candidate eval scenario, not a bug in the reading.** A spec that quietly departs from its DIB is exactly the kind of gap the verification arm exists to surface.

---

## Walking the pipeline

### 1. DIB — the statement of intent

A **Durable Intent Brief** is a human-authored, human-approved document that declares what a design is *for*, what *good* looks like, and the principles, tradeoffs, and behavioral contracts everything downstream reads as law. It says what must be true, not how to build it — which is what lets it survive architectural change while the code beneath it is rewritten.

A DIB serves four readers at once — a human who needs the canonical account of what the scope is for, implementer agents who need principles to reason from and contracts to satisfy, validator agents who compare the built system to it clause by clause, and evaluation systems that derive stress scenarios from the intent — so every load-bearing statement should be simultaneously human-legible, implementer-actionable, validator-traceable, and evaluator-testable. DIBs stack: a cross-cutting root DIB can govern narrower child DIBs, which can govern leaf DIBs; a child may specialize a parent's intent but never quietly violate it.

### 2. Completeness Map — making "done" explicit, up front

The moment a DIB declares a completion boundary ("what complete looks like"), its **completeness map** can be derived. This is not a step that waits for the build — it happens early, and it is twice-useful: it sharpens the target for the builder, and it becomes the named input the evals read later.

A completeness map is an **exhaustive implication map** — deliberately *not* a todo list — that walks a fixed schema: every consumer and what "complete" means from their angle, the orthogonal dimensions completion must hold across, the end-to-end shape of done, the evidence that proves each dimension closed, an explicit **anti-shortcut catalogue** of things that *look* done but are not, the scope boundary, and the open questions left for a later layer. Collapse it into a checklist and it reproduces the exact failure it exists to prevent.

### 3. Phase Contract Brief & Phase Spec — intent made concrete

Between the DIB and the code sit two translation layers. A **Phase Contract Brief** turns DIB intent into a review-grade contract for one phase of work — concrete enough to review before anyone writes code, still above implementation detail. A **Phase Spec** is the per-phase implementation spec: the most concrete layer, and the least authoritative. Each layer inherits the constraints above it and may specialize but not weaken them.

### 4. Implementation — the built artifact

Implementer agents build against the spec, reasoning from the DIB's principles where the spec is underspecified and honoring its contracts where it is specific. The output is the thing the verification arm will now interrogate — not the thing it trusts.

### 5. Scenarios, evals, and verification — from the outside in

The verification arm asks a different question than the build ever does: *does this implementation actually satisfy its contract* — not merely *do its own built-in tests still run green.* Two independent checks converge here:

- **Auto-Evals** turns the governing documents plus the built implementation into a compact, executable eval package that probes the **contract edges** — corner cases, real-corpus checks, stale/corrupt-state behavior, ambiguities. Its non-negotiable is separation: the agent that designs scenarios is not the agent that renders the verdict, and the verifier is handed the law, the target, and the artifacts — **not the designer's conclusions.** The completeness map from step 2 returns here as a **named input**, telling the generator *which* closure dimensions the scenarios must cover — so a suite that skips a hard dimension is visibly incomplete against a written contract rather than silently thin. Verdicts use an honest vocabulary built to name a gap rather than round it up to a pass; a suite that only checks files exist, or reruns the shipped tests under a new name, has certified nothing.

- **Orthogonal Audit Review** is a principle, not machinery: examine the artifact from several genuinely *orthogonal stances* — cognitive parallax, not just wider coverage — and keep only findings whose cited evidence you re-verify. A claim that reads as sound under one stance and falsifiable under another is exactly where a defect hides; agreement among lanes that all ask the same question is an echo, not confirmation.

Auto-Evals interrogates behavior; orthogonal audit interrogates the reasoning and corpus around it — the same build from different angles, neither a substitute for the other.

### 6. Acceptance — the honest, bounded claim

A clean verification pass licenses a **behavioral** claim scoped to what was tested — *the contract, as tested, is satisfied by observed behavior* — and nothing larger. **Written ≠ wired:** a green suite proves the tested contract surface behaves, never that the design is complete. "Every tested scenario passed" is a behavioral claim; "the DIB is complete" is a completion-accounting claim, and the second is not inferable from the first.

That boundary is enforced by a hard **completion-claim gate**: do not infer that a governing DIB is complete from the completion of its child work or its passing evals unless a DIB-level closure map exists and every obligation is reconciled. Every completion report that touches a governing DIB carries a **Residual Obligations** block that sorts each obligation into one of four buckets — satisfied in this pass / intentionally out of scope / deferred to future / known parent- or sibling-owned. When the gate can't clear, the honest fallback is the narrower **"all scoped work complete,"** not the tempting compression "the work passed, therefore the system is complete."

---

## Deferrals — the cross-cutting capture

Any stage can decide to postpone something. **Deferrals** is the thin ticket system that catches it: one Markdown file per project, a stable id per item, and enough transferable context that the follow-up survives a new session or a forked line of work. The completeness map references deferrals for items it marks as covered-by-a-tracked-follow-up; the verification arm hands its postponed findings there rather than dropping them. It is how the pipeline keeps "revisit later" from becoming "lost."

---

## The skill ecosystem, mapped to the flow

| Stage | Skill | Role |
|---|---|---|
| Authoring intent | **DIB** | Declares what the design is for; the root of authority. Ships in this repo. |
| Authoring intent | **Completeness Map** | Makes the completion boundary explicit; the named input to evals. Ships in the companion shared-skills repo. |
| Verifying against intent | **Auto-Evals** | Judges the build from the outside in, behavior against contract. Ships in the companion shared-skills repo. |
| Repair after verification | **Root Cause** | Turns failures into verified reusable issue families before repair. Ships in the companion shared-skills repo. |
| Verifying against intent | **Orthogonal Audit Review** | Reviews the artifact from orthogonal stances; parallax + verify. Ships in the companion shared-skills repo. |
| Cross-cutting | **Deferrals** | Captures postponed work with a stable, transferable id. Ships in the companion shared-skills repo. |

The ecosystem splits cleanly into **authoring intent**, **verifying against intent**, **repair after verification**, and **cross-cutting capture**. Each skill is adoptable on its own — take one and the rest simply do not fire — but they compound when the work is a governed build you also want to verify.

---

## This suite's own build, as the worked example

This release is itself a product of the pipeline. A three-tier intent hierarchy drove it: a cross-cutting **root DIB** governing what must stay separate and consistent across the whole system, a **DIB-system DIB** for the durable-intent layer itself, and a **shared-systems-and-skills DIB** for the companion shared-skill layer. Those DIBs — not a task list — were the law the build reasoned from; the split repos are the shipped, verified result.

The acceptance beat is the honest one the pipeline forces. Applied to its own release, the completion gate produced **"all scoped work complete"** — not "the system is complete" — precisely because that upgrade is the over-claim the gate exists to stop. The pipeline held its own line.

---

## Where to go next

This narrative is the map; the entrypoints below are the territory. The design corpus is *described* by this release, not shipped whole — reference it conceptually and follow the pointers rather than assuming every internal artifact is present.

- **The reusable companion skills, in full** — see the companion shared-skills repository for the provider-neutral doctrine documents that support completeness mapping, eval generation, deferrals, orthogonal audit, and root-cause analysis.
- **Auto-Evals, end to end** — the companion [`/auto-evals` intro](./auto-evals-intro.md), including the exact claim a green verdict can and cannot support.
- **The corpus entrypoints** — the sibling `implementation-README.md`, `artifacts-README.md`, and `synthesis-README.md` describe, respectively, the built skills, the design briefs and companion specs, and the decision record behind them.

---

*The pipeline is provider-neutral: every stage above is legible to any capable agent platform, and nothing in the flow depends on a particular vendor. It carries intent from a human's first written statement of "good" all the way to a build you can accept — with a claim that is bounded, evidenced, and honest about its own edges.*
