# `/auto-evals` — Public Intro

`/auto-evals` turns a set of governing design documents into a **compact, executable eval package that tests an implementation from the outside in.** It asks one question: *does this implementation actually satisfy its contract* — not merely *do its own built-in tests still run green.*

This intro is the minimal end-to-end example for the release. It states what `/auto-evals` is, how it consumes a completeness map, and — most importantly — **the exact claim a green verdict can and cannot support.** Read it before trusting any eval result as evidence of completion.

---

## 1. What it is, and its role in the lifecycle

The DIB system authors an artifact through a chain of increasingly concrete documents:

```
DIB  →  Phase Contract Brief  →  Spec  →  Implementation
(intent)      (phase contract)     (how)      (code)
```

`/auto-evals` is one half of the **verification arm** that runs *parallel* to that chain. It does not author the artifact; it interrogates the finished implementation against the intent that governs it. Given the governing documents plus the built implementation, it generates scenarios that probe the **contract edges** — the corner cases, the real-corpus checks, the stale/corrupt-state behavior, the ambiguities — and reports where the implementation aligns with, drifts from, or silently fails to realize the intent.

### Authority hierarchy

When governing documents disagree, a later layer yields to an earlier one:

| Layer | Role | Authority |
|---|---|---|
| **DIB** — Durable Intent Brief | Defines what good looks like. | **Highest** |
| **Phase Contract Brief** | Translates DIB intent into a review-grade phase contract. | Overrides specs; defers to DIBs. |
| **Spec** | Per-phase implementation spec. Concrete but the least authoritative. | **Lowest** |

The load-bearing inversion: **a lower layer that contradicts a higher one is itself a candidate eval scenario, not a bug in the reading.** A spec that quietly departs from its DIB is exactly the kind of gap `/auto-evals` exists to surface.

### Core doctrine

- **Designer / critique / verifier separation, with independent verification by default.** The agent that designs scenarios is not the agent that renders the verdict. Self-verification is a fallback only. Give the verifier the law, the target, and the artifacts — **not your conclusions.** ("Minimize answer leakage into the verifier.")
- **Holdout-style coverage.** Some scenarios are kept protected from implementation-time tuning; changing a holdout is treated as evaluator-maintainer work, not routine implementation drift.
- **Classify every scenario up front** as one of: **strict contract gate / evidence probe / corpus scan / ergonomics warning** — so a hard gate and a soft warning are never conflated.
- **Protect distinctness.** *"Do not rename or lightly wrap the shipped tests and call that a new eval suite."* If the suite is green only because the hard scenarios were excluded, the eval failed — not the implementation.
- **Freeze the external law and the eval package.** Repair work must not quietly rewrite a failing scenario, holdout, or verifier to make the failure disappear.
- **Lightweight by default** — local, free/open-source, modular tooling; no heavyweight frameworks or paid services unless asked.
- **Structured repair handoff.** After verification, failures are clustered into probable root-cause *families* and handed off as a full packet (failing scenarios, evidence paths, symptom set, suspected shared layer, and an authority-layer diagnosis — which of DIB / Phase Contract Brief / Spec was violated) — not a shallow failure summary.

**Default success bar:** the generated suite is materially distinct from the implementation-authored tests, is executable, and **either** catches at least one meaningful gap, ambiguity, or weak spot **or** convincingly expands coverage in at least one major contract area.

---

## 2. How it consumes a completeness map — the interlock

`/auto-evals` does not decide on its own *which* dimensions of "complete" an artifact must satisfy. That enumeration comes from its sibling skill, `/completeness-map`.

A **completeness map** is an *exhaustive implication map* (deliberately **not** a todo list) derived from a DIB's "What Complete Looks Like" section plus its governing law. It walks a fixed schema — every consumer of the artifact and what "complete" means from their angle; the orthogonal dimensions completion must hold across; the end-to-end shape; the evidence that proves each dimension closed; an explicit **anti-shortcut catalogue** of things that *look* done but are not; the scope boundary; and any open questions left for a later layer.

The interlock is a clean producer→consumer edge:

```
/completeness-map new <governing-DIB>
        │  produces the explicit closure-dimension enumeration
        ▼
   completeness map  ──(named input)──►  /auto-evals
        │                                    │  the map tells the generator
        │                                    │  WHICH closure dimensions
        │                                    │  the scenarios must cover
        ▼                                    ▼
 downstream consumers run `check` on         eval scenarios pinned to the
 the map first, to confirm no drift          map's closure dimensions
 before relying on it
```

Two properties make the edge trustworthy:

1. **The map is a named input, not a private assumption.** `/auto-evals` reads the completeness map as the authoritative list of dimensions it must cover, so an eval suite that skips a hard dimension is visibly incomplete against a written contract rather than silently thin.
2. **Drift is checked before consumption.** A completeness map can be re-derived and diffed against the stored one — including string-level drift (dates, paths, filenames, version strings), not only whether a section is present. A consumer runs that read-only drift check *before* trusting a map, so a stale map is caught before it corrupts the eval.

In short: `/completeness-map` says *what completion means*; `/auto-evals` proves *whether the behavior meets it.* Neither replaces the other.

---

## 3. Minimal end-to-end example (reason-through)

`/auto-evals` is a multi-agent generation-and-verification skill, not a one-command CLI, so the clearest way for a first-time reader to grasp it is to **reason through one complete pass** — stated input, steps, and expected output:

- **Input.** A governing DIB, its derived completeness map (the closure-dimension enumeration from §2), and the built implementation to be judged.
- **Steps.**
  1. The completeness map enumerates the closure dimensions the artifact must satisfy.
  2. `/auto-evals` generates scenarios **pinned to those dimensions**, each classified up front as a strict contract gate, an evidence probe, a corpus scan, or an ergonomics warning.
  3. An **independent verifier** (a separate agent, given the law + target + artifacts but *not* the designer's conclusions) walks each scenario against the implementation from the outside in.
- **Expected output / artifact.** A durable eval package: per-scenario verdicts drawn from the honest vocabulary (`ALIGNED` / `PARTIAL` / `CONTRADICTED` / `SILENT` / `AMBIGUOUS`, §4) plus a single canonization verdict — **`yes` / `yes-with-surgical` / `no-blocking-found`** — written to a file, not just emitted to chat.

**What that output licenses:** a *scoped behavioral* claim — "the contract, as tested, holds" — and **not** a claim that the design is complete. Why that boundary is exactly where the value (and the risk) lives is the next section.

---

## 4. Claim semantics — what a green verdict CAN and CANNOT support

This is the section a reader must not skip. A passing `/auto-evals` run is **necessary evidence, not sufficient proof.** The distinction between the two is where releases go wrong.

### What a green verdict CAN support

A clean `/auto-evals` result licenses a **behavioral** claim, scoped to what was tested:

- The generated suite is **materially distinct** from the implementation's own tests — it exercises contract edges the built-in tests do not.
- The tested scenarios show the implementation **behaves as its governing contract requires**, from the outside in.
- Where the suite found a gap, ambiguity, or drift, it **surfaced it explicitly** rather than absorbing it into a green pass.

That is a real, valuable claim: *the contract, as tested, is satisfied by observed behavior.*

### What a green verdict CANNOT support

- **It does not certify that the governing DIB is complete.** "Every tested scenario passed" is a *behavioral* claim about the sampled contract surface. "The DIB is complete" is a *completion-accounting* claim about the whole artifact — its own subject, its parent-owned obligations, and sibling/publisher scope that no scenario suite covers. These are **different claims,** and the second is not inferable from the first.
- **A "nothing blocking was found" verdict is not "proven correct."** The most a coverage-bounded, holdout-disciplined pass can honestly assert is that *no blocking issue was found within the tested scenarios* — never that none exists. Absence of a found defect is not proof of absence.
- **It does not certify completion-accounting.** Whether every closure dimension is genuinely closed (vs. deferred, delegated, or parent-owned) is the completeness map's job, enforced by the completion gate below — not something an eval pass establishes.

### Written ≠ wired

`/auto-evals` exists precisely because a suite can be green for the wrong reason. It judges whether the implementation satisfies its **contract**, not merely whether its own tests **rerun green** — an implementation's tests can pass while the intent goes unrealized. The same principle governs completion claims: *a requirement is satisfied only when it is present, accurate, and actable — not merely when a file exists.* A green suite that only checks that files are present, or that reruns the shipped tests under a new name, has certified nothing.

### The completion-gate honesty rule

The verification arm carries a hard **completion-claim gate** as its final honesty backstop. Its rule:

> **Do not infer that a governing DIB is complete from the completion of its child work or its passing evals unless a DIB-level closure map exists.** "All scoped work passed" ≠ "the DIB is complete."

When asked to certify DIB completion with no DIB-level closure map present, the gate **stops and reports** rather than upgrading the claim, and the honest fallback is the narrower **"all scoped work complete."** Every completion report that touches a governing DIB carries a **Residual Obligations** block reconciling each obligation into one of four buckets — satisfied in this pass / intentionally out of scope / deferred to future / known parent- or sibling-owned — and may claim full DIB completion only when a DIB-level closure map exists **and** every obligation is reconciled.

This gate is not decorative. Applied to its own release, it forced the honest claim "all scoped work complete" rather than the tempting compression "the work units passed, therefore the system is complete" — which is exactly the over-claim it exists to stop.

### The honest verdict vocabulary

Walkthrough-style validation (below) reports per-scenario verdicts from a fixed vocabulary designed to **name a gap rather than round it up to a pass:**

| Verdict | Meaning |
|---|---|
| `ALIGNED` | The implementation realizes the intent for this scenario. |
| `PARTIAL` | Realized in part; something is missing. |
| `CONTRADICTED` | The implementation actively conflicts with the intent. |
| `SILENT` | The spec/implementation says nothing where the intent required something. |
| `AMBIGUOUS` | The intent could be read more than one way; the gap is in the contract. |

The final canonization verdict is deliberately modest: **`yes` / `yes-with-surgical` / `no-blocking-found`.** Note the third is *"no blocking issue found"* — not *"proven complete."* The vocabulary is a load-bearing honesty surface; it is chosen so a coverage-bounded result cannot be mistaken for a completeness proof.

---

## 5. Walkthrough mode — orthogonal validation (optional)

For validating an implementation against its intent, `/auto-evals` offers a **walkthrough** mode that runs several *orthogonal* validation lanes and cross-checks them, instead of trusting a single reading:

- A **scenario-design lane** derives scenarios from the **intent only** — deliberately withheld from the resolved spec set. A designer who has already read the spec cannot expose a spec that silently fails to realize the intent, so this lane is held to that intent-only diet on purpose.
- A **walkthrough lane** walks each scenario through the actual specs/implementation.
- A **downward lane** traces intent → spec, and an **upward lane** traces spec → intent, independently.
- A **meta-synthesis** step reconciles all lanes into a single verdict.

The load-bearing commitment is an **asymmetric-knowledge holdout:** the scenario-design lane and the walkthrough lane are *different readers with different knowledge*, so a scenario cannot be quietly shaped to match a spec the designer already saw. Any design that lets one reader both write the scenarios and walk them through the specs destroys the error-detection the mode exists for.

One subtle, honest property worth stating: when a finding shows up in only one lane, the meta-synthesis step checks whether other lanes even *addressed the topic.* If the topic is structurally absent from the corroborating lanes, that **absence strengthens the finding** rather than weakening it — a gap that no lane covers is itself evidence, not noise.

---

## Provider notes

The core above is provider-neutral. These mechanics are specific to how the shipped skill runs under agent providers (e.g. Claude, Codex) and are not part of the contract a reader must understand to use `/auto-evals`.

- **Bind a large-context model for whole-bundle verification.** When the verifier reads a full intent + contract + spec + implementation + evidence bundle, the convenient short model aliases resolve to a small context window and will silently truncate. Bind an explicit large-context model instead.
- **Orthogonal lanes are enforced by *separate agents*, not filesystem isolation.** The asymmetric-knowledge holdout is a property of *which agent knows what*, not of directory permissions. Each lane declares the files it read, and the meta-synthesis step audits the holdout by set-intersecting that read-set against the resolved spec set — so the check is corpus-agnostic and does not depend on any naming convention.
- **Every lane writes its output to a deterministic file path; chat-only emission is forbidden.** This is an operational lesson, not a preference: a real run once survived a multi-minute provider outage precisely because every lane's output had already been written to disk rather than held only in the conversation.
- **Walkthrough is opt-in.** Without the opt-in chain flag, the scenario-design lane runs alone and returns its scenarios; with it, the full multi-lane pipeline runs through meta-synthesis. Batch sizes, wave counts, and scenario counts are run-tuned parameters, not hardcoded constants — the lane prompts ship as parameterized templates the orchestrator fills in at dispatch time.
- **Surgical-patch recommendations are never auto-landed.** A walkthrough may *recommend* a surgical patch, but landing it requires orchestrator or human approval — the eval proposes, it does not self-apply.

---

*`/auto-evals` proves behavioral contract satisfaction from the outside in. It does not, and is not meant to, certify that a design is complete — that is the completeness map and its completion gate. Read a green verdict as "the contract, as tested, holds," never as "done."*
