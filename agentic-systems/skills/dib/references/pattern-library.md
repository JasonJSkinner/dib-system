# DIB Pattern Library

A catalog of domain-agnostic patterns that DIBs commonly carry beyond the base skeleton. This file is loaded on demand when the DIB under construction would benefit from a move its author has not yet considered.

The library is not a menu to apply reflexively. Patterns are tools; include only the ones that sharpen the DIB for the work it governs. A small DIB that reuses three patterns from this library is stronger than a large DIB that reuses twelve.

## How to Read This File

Patterns are grouped by cluster. Each cluster covers a category of move that DIBs use when the base skeleton is not enough. Within a cluster, each pattern entry follows the same shape:

- **What it is** — one-sentence description of the move.
- **When to use** — the situation where the pattern helps.
- **Example** — a short, domain-neutral snippet showing the pattern in context.
- **Caution** — (where relevant) when the pattern becomes harmful.

Patterns often co-occur. A DIB iterating on a legal-but-broken v1 often carries three or four substrate-upgrade patterns; an aesthetic DIB often carries several calibration patterns. Combinations are fine.

## Clusters

1. [Inheritance and Cross-DIB Machinery](#1-inheritance-and-cross-dib-machinery)
2. [Calibration Moves](#2-calibration-moves)
3. [Substrate-Upgrade Moves](#3-substrate-upgrade-moves)
4. [Global-Constraint Moves](#4-global-constraint-moves)
5. [Named-Vocabulary Moves](#5-named-vocabulary-moves)
6. [Decision-Support Moves](#6-decision-support-moves)
7. [Text-Level Signals](#7-text-level-signals)
8. [Operational and Collaboration Moves](#8-operational-and-collaboration-moves)

---

## 1. Inheritance and Cross-DIB Machinery

Patterns for DIBs that stack. Use when a DIB is intended to govern other DIBs, when a DIB inherits from a parent, or when a DIB applies across multiple contexts without being a formal parent.

### Parent/Child Inheritance Contract

What it is: a section in a parent DIB listing the fields every inheriting DIB must declare, plus a non-negotiables clause stating what no child may weaken.

When to use: the DIB is explicitly intended to govern other DIBs in its scope. Common for company-wide standards, cross-repo release standards, and cross-product quality bars.

Example:

```markdown
## Implications for Child DIBs

Every DIB inheriting from this standard must declare:

- the specific artifact, system, or workflow it governs
- its primary audience
- its target readiness tier (if this parent defines tiers)
- what "first success" means in its scope
- which principles from this DIB are critical vs relaxable in its context

Child DIBs may narrow or specialize this standard. They may not quietly
violate the parent intent around: trust, honest scope claims, first-run
success, and maintainability.
```

Caution: do not turn this section into a template the child must literally copy. It is a required-declarations contract, not a fill-in-the-blanks form.

### Tiered Readiness Ladder with Default

What it is: multiple legitimate done-states, each tied to an audience or usage context, with a default tier for inheritors that do not state otherwise.

When to use: the DIB governs work that may legitimately ship at multiple levels of polish (internal vs public, alpha vs beta vs stable, dev-tool vs consumer-product).

Example:

```markdown
### Readiness Tiers

- **Tier 1 — Internal.** Works for the author and close collaborators.
- **Tier 2 — Public-ready.** Understandable and adoptable by technical
  strangers without author support.
- **Tier 3 — Consumer-ready.** Low friction for users without technical
  context or patience.

The default target is Tier 2 unless the child DIB explicitly declares
otherwise.
```

Caution: tiers become decorative if they do not carry distinct quality thresholds. Each tier should name a different bar.

### Cross-Surface Applicability

What it is: a section declaring that a DIB's intent applies across multiple surfaces or contexts that are not each other's parent or child.

When to use: the design concern is cross-cutting (a voice standard that applies to docs, error messages, and marketing copy; a rate-limiting policy that applies to multiple services; a data-handling rule that applies across features).

Example:

```markdown
## Cross-Surface Applicability

This standard applies across:

- public REST endpoints
- CLI command output
- library error messages
- user-facing docs

Exact cadence may differ by surface; the intent does not.
```

### Inherited-Constraint Callout

What it is: a prominent block at or near the top of the DIB surfacing an upstream non-negotiable, with a `Why:` link back to the source.

When to use: the DIB operates inside a larger law stack and a specific upstream constraint is load-bearing for its scope. Prevents drift into territory that upstream law forbids.

Example:

```markdown
> ## Inherited Non-Negotiable
>
> All work under this DIB must comply with the company's Data Handling
> Policy v3. Specifically: no PII may be logged at INFO or lower.
>
> **Why:** Company Data Handling Policy v3 §4.2. Violations are a
> compliance incident, not a quality issue.
```

### Upward Back-Link

What it is: a lightweight pointer proposing that a principle in this DIB be lifted into a parent-scope DIB.

When to use: the current DIB discovers a principle that deserves broader authority than its own scope. Signals to future editors that the principle may need to migrate.

Example:

```markdown
## Implications for Parent Scope

The principle that error messages must distinguish user/environment/internal
failure classes has proven load-bearing here and likely belongs in the
project-wide voice DIB rather than just this CLI's DIB.
```

---

## 2. Calibration Moves

Patterns for DIBs where principle-words alone drift. Use when the quality bar depends on "I'll know it when I see it," and examples are load-bearing, not decorative.

### Calibration Exemplars

What it is: labeled before/after pairs showing the texture target, held at the DIB level as part of the design truth.

When to use: voice, tone, formatting, API ergonomics, error-message texture — anywhere the target cannot be fully specified in principle-words.

Example:

```markdown
## Calibration Examples

**Target:**
> "Could not find config file at ~/.app/config. Run `app init` to create one."

**Anti-target (too technical):**
> "ENOENT: no such file or directory, open '<home>/.app/config'"

**Anti-target (too cute):**
> "Oops! Looks like we couldn't find your config. 🙈"
```

Caution: examples are part of the design truth, not decoration. If a child implementation contradicts an example, that is a DIB violation — treat it as such.

### Sample Output Prototype

What it is: a blockquote showing representative target output in its final form.

When to use: the system produces text or structured output whose shape is load-bearing. Distinct from calibration exemplars — this pattern shows one target, not a target/anti-target pair.

Example:

```markdown
## Sample Output

A successful build should produce output like:

> Built 47 files in 2.3s.
> Bundle size: 142 KB (+3 KB from last build).
> Warnings: 2. Run `app build --verbose` for detail.
```

### Felt-Contrast Pattern

What it is: target inner voice vs anti-target inner voice, shown as quoted pairs.

When to use: the design targets a user or reader response that is best described by how the recipient feels, not what the system does.

Example:

```markdown
After using the tool, users should think:

> "That was fast, and I know what happened."

Not:

> "I think it worked. I should double-check by running it again."
```

### Design Lineage

What it is: named cultural, aesthetic, or engineering ancestors the design draws from, with a note that the result should carry their markers without mimicking any single one.

When to use: the design target is a synthesis of recognizable influences. Helps implementer agents orient even when principles alone would leave them under-constrained.

Example:

```markdown
## Design Lineage

This CLI should not copy any single tool, but it should carry markers of:

- **git** — concise output, aggressive use of short flags, dense help text
- **ripgrep** — sane defaults that make common cases zero-config
- **httpie** — friendly color output without sacrificing script-ability
```

Caution: lineage is orientation, not homework. Do not require implementers to study every named ancestor. One sentence on what each contributes is enough.

### Pre-Ship Rubric

What it is: a compact checklist of self-applied questions the producer asks before shipping, distinct from evaluator-applied evaluation dimensions.

When to use: the producer is an agent or writer who benefits from a final-check prompt that internalizes the DIB's intent in question form.

Example:

```markdown
## Pre-Ship Check

Before finalizing, ask:

- Does the output help the user classify the failure in under three seconds?
- Does the message suggest a next step when one is knowable?
- Would the error read the same tone in a script's stderr and in an
  interactive terminal?
- Is there a way for the user to get more detail if they want it?
```

---

## 3. Substrate-Upgrade Moves

Patterns for iteration-mode DIBs where a v1 shipped something legal-but-broken — the artifact satisfied its contract on paper but failed its intent in practice. These patterns give v2 teeth.

### Behavioral Hard Failures

What it is: an explicit section naming outputs that pass contract or schema checks but fail behavioral intent.

When to use: v1 produced outputs that would pass a naive test but were substantively wrong. Forces v2 to target the intent gap, not the schema gap.

Example:

```markdown
## Behavioral Hard Failures

The following outputs should be treated as failures, even when the artifact
is technically emitted:

- one query returning more than 80% of the dataset (a "catch-all" result)
- responses that include every requested field but leave load-bearing
  fields empty or constant
- results whose ranking is stable across all queries regardless of input
```

### Go/No-Go Readiness Signals

What it is: discrete conditions under which the substrate is "not ready for downstream use" vs "approaching readiness." Turns the DIB into a gate definition, not just an aspiration.

When to use: downstream systems depend on this artifact's trustworthiness and need a concrete signal for when to trust it.

Example:

```markdown
## Go/No-Go Readiness Signals

This substrate should be considered **not ready** for trusted downstream
use if any of the following are true:

- the top query captures most of the dataset
- fewer than N distinct categories appear in the output
- category labels are derived primarily from noise fields

It should be considered **approaching ready** when:

- diverse categories appear at sane relative frequencies
- every non-singleton category has informative defining metadata
- re-runs produce stable category identity
```

### Required Diagnostic Visibility

What it is: a list of metrics or views that must be inspectable so a human can make the go/no-go call quickly.

When to use: paired with Go/No-Go Readiness Signals. Defines what must be observable, not what must be true.

Example:

```markdown
## Required Diagnostic Visibility

Future iterations should make it easy to inspect:

- category size distribution
- singleton vs multi-member counts
- per-category defining-metadata density
- stability across re-runs on the same input
```

### Hard Dependency Boundary

What it is: a self-declared upstream precondition stating that v2 requires substrate X to exist and be correct; v2 will not be worth attempting otherwise.

When to use: v1's failure exposed a hidden precondition. Prevents v2 from inheriting the same invisible dependency gap.

Example:

```markdown
## Hard Dependency Boundary

Trustworthy behavior at this layer depends on the underlying indexer
providing:

- stable content identifiers that survive re-index
- position metadata accurate to the line level
- explicit coverage boundaries

This DIB treats those as binding preconditions, not aspirations. If the
indexer does not meet them, this layer should not be built until it does.
```

### Enforceability Requirements

What it is: a section explicitly upgrading principles from "soft advice" to "binding design constraints," usually when the principle will be outcompeted by other instincts in the system unless given teeth.

When to use: a previous attempt expressed a principle as preference, and implementers defaulted to the opposite because competing instincts were stronger.

Example:

```markdown
## Enforceability Requirements

The following should be treated as binding constraints, not soft advice:

1. Separate rankings must exist for structural importance and for display
   priority. If collapsed, structural ordering will win in all cases.

2. Every user-facing message must pass through a single rendering layer.
   Bypasses will drift in tone within one release cycle.

3. The system must be able to detect violations of these rules in CI, not
   only in review.
```

### Dedicated Layer Requirement

What it is: a declaration that enforcement of the DIB's intent requires its own pipeline stage or layer with explicit authority.

When to use: the DIB's intent will not hold if enforcement is distributed across every implementer; it needs a named owner in the system's architecture.

Example:

```markdown
## Dedicated Layer Requirement

A voice-consistency layer must exist as a first-class stage in the
publishing pipeline, or be embedded as an explicit gating pass with
equivalent authority.

Its job is not to rewrite content. Its job is to:

- reject outputs that violate the tone principles above
- flag outputs that weaken trust signals
- recommend revisions when a cheaper fix is obvious

Without such a layer, outputs will drift toward the default tone of
whichever model or agent produced them.
```

---

## 4. Global-Constraint Moves

Patterns for DIBs governing systems where some constraints can only be enforced by a coordinating layer, because individual components cannot see enough context to enforce them locally.

### Cross-Component Coordination Constraint

What it is: explicit rules that only an orchestrator, editor, or coordinating layer can enforce because parallel components cannot coordinate themselves.

When to use: multi-agent pipelines, microservice systems, parallel workers producing a shared artifact — anywhere global properties of the output depend on decisions that no single component can make alone.

Example:

```markdown
## Cross-Component Coordination

The following are orchestrator responsibilities, not component
responsibilities:

- no more than half of parallel workers should produce the same category
  of result; the orchestrator must detect clustering and rebalance
- distinct strategy types must be represented in the final output; the
  orchestrator audits and reassigns if not
- global consistency checks belong at the merge step, not in workers

Individual components cannot enforce these rules because they do not have
visibility into other components' choices.
```

### Preserved-Sidecar Convention

What it is: a data-flow rule stating that unused candidates, intermediate results, or rejected options must be preserved in sidecars for downstream rework.

When to use: the system is a selection or filtering pipeline where downstream layers may need to reconsider earlier rejections.

Example:

```markdown
## Preserved Artifacts

Each selection pass must preserve its unused candidates in a sidecar
alongside the selected output. Downstream rework may draw from these
pools without re-running the selection.

Rationale: rework without preserved candidates forces full re-execution,
which is expensive and often non-deterministic.
```

### Layered Output Shape

What it is: a prescribed output package with multiple layers serving distinct readers (e.g., human-readable synthesis + linked evidence + raw source).

When to use: the system produces research, synthesis, or analysis artifacts that multiple readers consume for different purposes (a human skimmer, a machine re-consumer, a human auditor).

Example:

```markdown
## Output Shape

The default output is a three-layer package:

1. **Synthesis** — human-readable, organized by finding, suitable for
   skimming
2. **Evidence index** — machine-readable mapping from finding to supporting
   source spans, for traceability
3. **Raw excerpts** — full source excerpts, grouped for deeper review

Readers should be able to consume any layer independently.
```

---

## 5. Named-Vocabulary Moves

Patterns for DIBs that introduce named primitives or taxonomies the downstream system must preserve. Use when the system's clarity depends on a specific conceptual decomposition being maintained.

### Named Primitive with Trigger

What it is: a named concept defined partly by the user question or situation that triggers it.

When to use: the DIB introduces a primitive whose purpose is best conveyed by when it is invoked, not by its structure alone.

Example:

```markdown
### "Explain This" Mode

Activates when the user asks a why-question about a previous result.

Best for users asking:
- Why did you decide this?
- What in my input led to this output?
- How confident are you, and why?

Explain mode surfaces the system's reasoning chain, not just the conclusion.
```

### Typed Unit Taxonomy

What it is: a taxonomy of unit types with distinct rules per type, stronger than a per-category intent subsection because each type has allowed/forbidden behaviors.

When to use: the system produces heterogeneous units (chapters, stages, phases, modes, roles) and "treat all units the same" is a diagnosed failure mode.

Example:

```markdown
## Pipeline Stage Types

### Ingest stages
- **Rules:** may block on I/O; must be idempotent; must emit metrics on
  throughput.
- **Forbidden:** interpretation of content; filtering based on content.

### Transform stages
- **Rules:** pure functions; deterministic; streaming if input is large.
- **Forbidden:** network calls; state persistence.

### Output stages
- **Rules:** may retry; must handle partial output; must report failure
  surface.
- **Forbidden:** silent drops.
```

### Vocabulary Declaration

What it is: introduction of named concepts the downstream system must preserve and use.

When to use: the design's legibility depends on a shared vocabulary. Implementers who collapse the vocabulary into a single concept break the design.

Example:

```markdown
## Core Vocabulary

The system distinguishes:

- **lease** — a time-bounded hold on a resource
- **reservation** — an intent to acquire a lease at a future time
- **claim** — an active, exercised lease

These are three distinct lifecycle states. Collapsing any two into one will
produce subtle race conditions and is explicitly out of scope.
```

### Conceptual Distinction Statement

What it is: a short, precise statement drawing a line between two easily-confused concepts.

When to use: the design relies on a distinction that is easy to collapse by accident. Names the distinction so it survives implementation.

Example:

```markdown
## A Note on "Ready"

Eligibility and readiness are distinct.

A task may be **eligible** for execution (dependencies satisfied, inputs
present) without being **ready** (resources allocated, runtime primed).

The scheduler tracks eligibility; the executor tracks readiness. These
states advance independently.
```

---

## 6. Decision-Support Moves

Patterns that help implementer agents arbitrate when a DIB's tensions fire in practice.

### Priority-Ordered Decision Rule

What it is: a small ordered list declaring which values win when tradeoffs fire.

When to use: the DIB has real tensions and downstream agents will face ambiguous cases where a judgment must be made.

Example:

```markdown
## Decision Rule

When tradeoffs arise, prefer the design that best preserves this order:

1. Correctness under adversarial input
2. Predictable latency
3. Throughput
4. Implementation simplicity
```

### Dual Decision Rule

What it is: paired statements — one for substantive arbitration, one for posture or stance.

When to use: the DIB has both a "what to prefer" rule and a "how to hold it" rule. Separating them reduces drift into vagueness.

Example:

```markdown
## Decision Rule

**Substantive:** Prefer the path that preserves auditability over the path
that minimizes storage.

**Posture:** Treat auditability as a constrained system behavior with
explicit checks, not as a stylistic preference.
```

### Practical Heuristics

What it is: a short list of in-process intent anchors that an implementer or writer can consult mid-work. Distinct from a pre-ship rubric — these fire during the work, not at the end.

When to use: the work is long enough that the implementer needs prompts during the process, not only a final check.

Example:

```markdown
## Practical Heuristics

Ask at each decision point:

- Would this choice still feel right if the user had no context for it?
- What layer of the system is responsible for stopping this if it becomes
  wrong later?
- Is this a default that will be invisible to most users, or a choice
  they will feel?
- What would a fair critic cite as the weakness of this choice?
```

### Sequence-Ordering Visual

What it is: an arrow diagram or ordered sequence making an ordering a structural design artifact rather than prose.

When to use: the design turns on a specific ordering (of operations, concerns, or priorities) that is easy to get wrong when expressed in sentences.

Example:

```markdown
## Priority Flow

Correct:

    correctness → predictability → throughput → simplicity

Anti-pattern observed in v1:

    simplicity → throughput → correctness → predictability
```

### Collapse-Prevention Rationale

What it is: an explicit statement of the failure mode that would result from collapsing a distinction or weakening a separation. Often paired with enforceability requirements.

When to use: the DIB has just named a separation that implementers are likely to collapse for perceived simplicity. Names the consequence so the separation is respected.

Example:

```markdown
Rationale: if eligibility and readiness are collapsed into one state,
tasks will appear runnable before their resources are allocated, and the
executor will fail in a way that looks like resource exhaustion rather
than a logic bug.
```

---

## 7. Text-Level Signals

Patterns that operate at the phrase or sentence level, signaling strength, flexibility, or lifespan of a statement.

### Self-Labeled Specificity

What it is: short textual labels that tell the reader whether a specific number or choice is intent-locked, a starting policy, or a target.

When to use: the DIB includes numbers, defaults, or concrete choices whose strength varies. Labeling prevents downstream confusion about what is negotiable.

Example:

```markdown
- Cache TTL: 5 minutes *(starting policy; tunable per environment)*
- Max retry attempts: 3 *(intent-locked — higher counts degrade UX)*
- Target p95 latency: 200ms *(intent target, not SLA)*
```

### Binding-Constraint Escalation

What it is: explicit text upgrading a principle from soft to hard, making the requirement's strength a readable signal.

When to use: the context calls for a statement to be stronger than principle-level. Often paired with Enforceability Requirements.

Example:

```markdown
The following are **binding constraints**, not soft advice. Implementations
that violate them should be treated as misaligned, regardless of how
well they score elsewhere.
```

### Section-Level Self-Labeling

What it is: a label in a section header indicating the section's flexibility or firmness.

When to use: a DIB section contains exploratory or preliminary content that should not be read as locked.

Example:

```markdown
## Feature Direction (Loose)

These directions are exploratory. Treat as a starting shape, not a
commitment.
```

### Self-Aware Abstraction Note

What it is: a line in Update Notes signaling the DIB's own abstraction-level intent.

When to use: the DIB is deliberately kept high-level (or deliberately specific), and readers will otherwise apply the wrong expectations.

Example:

```markdown
## Update Notes

v1.0 — initial draft. Intentionally kept high-level. This DIB governs the
*what*; implementation choices about the *how* belong in a downstream spec.
```

### Meta-Framing Statement

What it is: an opening blockquote explicitly signaling the DIB's abstraction level and non-intent.

When to use: readers unfamiliar with DIBs are likely to expect a spec; the framing prevents that misreading.

Example:

```markdown
> This is a Durable Intent Brief. It defines what good looks like and the
> governing principles for this system. It is intentionally outcome-oriented
> rather than a byte-for-byte implementation spec.
```

---

## 8. Operational and Collaboration Moves

Patterns that govern how humans and agents collaborate *through* a DIB, rather than what the system built under the DIB does.

### Assumption Protocol

What it is: guidance for how implementer agents should handle uncertainty — typically, surface material assumptions up front, only ask when the assumption is too risky to make unilaterally, and report actual assumptions after the work.

When to use: long-running implementer tasks where a bombardment of upfront questions would be worse than surfaced assumptions.

Example:

```markdown
## Assumption Protocol

Before starting implementation:

- identify any material assumptions not implied by this DIB
- surface those assumptions in a short upfront note
- only ask direct questions when an assumption is too risky to make

After the work:

- report the important assumptions actually made during the run
- flag any that may have meaningfully shaped the output
```

### Controller Prompt (Task-Scoped)

What it is: an agent launch message embedded at the end of a DIB for operational convenience — the DIB can directly launch an implementer without a separate controller document.

When to use: pilot-scoped DIBs or one-off tasks where a hybrid DIB+launch artifact is more useful than two files. Always label as task-scoped, not governing.

Example:

```markdown
## Controller Prompt (task-scoped, not governing)

You are being asked to run a focused pilot against the intent defined
above. Your job is to produce a working prototype that satisfies the
Intended Outcome section, not to extend this DIB or to rewrite any of
its principles.

Required focus:
- [bullet list of scoped deliverables]

Not in scope:
- [bullet list of out-of-scope moves]
```

Caution: the controller prompt expires with its task. Future readers of this DIB should treat it as historical, not as current law. Clear labeling prevents drift.

### Rehydration Capsule

What it is: a short paste-able block that a new agent session can use to pick up context after a compaction or a fresh start.

When to use: the DIB governs work expected to span multiple sessions, and losing context between sessions is a known failure mode.

Example:

```markdown
## Rehydration Capsule (context-recovery, not governing)

> You are resuming work under this DIB. Core invariants: [1–3 sentences].
> Current phase: [phase name]. Key recent decisions: [bullet list].
> Read §Purpose, §Guiding Principles, and §Current State Assessment
> before proceeding.
```

Caution: same as Controller Prompt — capsule content, not law. Label clearly.

### Material-Assumption Surface

What it is: a section where the author lists assumptions the DIB is built on, distinct from Current State Assessment (which describes what exists).

When to use: greenfield DIBs where the DIB's validity depends on premises the reader may not share.

Example:

```markdown
## Starting Assumptions

This brief assumes:

- the underlying data model already distinguishes users from sessions
- rate limiting is enforced at the gateway layer, not per-service
- observability infrastructure exists and supports structured events
- the system is deployed as a single region in its current form

If any of these become untrue, this DIB should be revisited.
```

---

## Pattern Combinations

Some patterns naturally co-occur. If you find yourself reaching for one in these clusters, consider whether its peers would help:

- **V2 substrate-upgrade cluster:** Behavioral Hard Failures + Go/No-Go Readiness Signals + Required Diagnostic Visibility + Hard Dependency Boundary + Enforceability Requirements + Dedicated Layer Requirement. Use together when a v1 shipped something that passed contract checks but failed in practice.
- **Calibration cluster:** Calibration Exemplars + Design Lineage + Pre-Ship Rubric. Use together for DIBs governing voice, tone, aesthetic, or ergonomics — anywhere words alone drift.
- **Inheritance cluster:** Parent/Child Inheritance Contract + Tiered Readiness Ladder with Default + Inherited-Constraint Callout. Use when authoring a parent DIB or a child that inherits from one.
- **Global-constraint cluster:** Cross-Component Coordination Constraint + Preserved-Sidecar Convention + Layered Output Shape. Use for multi-agent or distributed pipelines where global output properties depend on coordination.
- **Enforcement cluster:** Enforceability Requirements + Dedicated Layer Requirement + Binding-Constraint Escalation + Collapse-Prevention Rationale. Use when the DIB's intent will lose to default instincts unless given architectural teeth.

A DIB that combines several patterns from one cluster while remaining compact is stronger than a DIB that samples one pattern from each cluster.
