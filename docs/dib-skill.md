# Durable Intent Brief (DIB)

A Durable Intent Brief is a human-authored document that declares what a design is *for*, what *good* looks like, and the governing principles, tradeoffs, and evaluation dimensions that shape it. It is the primary bridge between human design intent and machine-executable work: a durable artifact that humans author and approve, and that implementer agents, validator agents, and evaluation systems consume as governing law.

DIBs are written upstream of implementation. They do not describe how a system is built — they describe what it must honor. That framing is what lets a DIB survive architectural change: the principles, tradeoffs, and behavioral contracts it defines remain true even as the code that implements them is rewritten.

This skill is provider-neutral. It defines the DIB *artifact* and the authoring doctrine. Provider-specific mechanics (how the skill is invoked, where governance metadata lives) are isolated in the **Provider notes** subsection so they can be swapped without touching the doctrine.

## Why DIBs Exist

Agent-assisted development benefits from speed, but suffers from intent drift. Without a shared artifact that declares what "good" means, implementer agents make locally reasonable choices that accumulate into globally wrong systems. Validators have no authoritative standard to measure against. Evaluation suites end up mirroring the implementation instead of testing the intent behind it.

A DIB is the artifact that prevents this drift. It is the place where a human commits — in writing, in durable form — to *what the thing is for and what it must honor*. Every downstream participant reads it as law.

## When to Use

Create a DIB when any of the following are true:

- You are about to start work whose quality depends on alignment with a design intent that does not yet exist in written form
- A conversation has surfaced principles, tradeoffs, or non-negotiables that would otherwise be lost
- Implementer agents are producing locally reasonable outputs that drift from your intent
- You need validators or evaluation systems to have an authoritative standard to measure against
- You are about to author an implementation spec and would benefit from declaring intent first
- You are iterating on an existing artifact and want to make the target quality bar explicit before revising

The skill supports two modes: **greenfield** (declaring intent for something new) and **iteration** (making the target quality bar explicit before revising something that exists).

## The Four Consumers

DIBs are written for four kinds of readers, each with equal weight. A well-written DIB serves all four.

**Humans** author DIBs, approve them, and read them as the canonical entrypoint for understanding what a scope of work is supposed to do. A human reading a DIB should be able to answer: what is this for, what does it commit to, and what would violate its intent?

**Implementer agents** read the DIB to make intent-aligned choices where the design is underspecified, and to honor explicit constraints where the design is specific. A good DIB lets an implementer reason independently without requiring constant check-ins: intent-backed principles tell the agent how to think about tradeoffs, and behavioral contracts tell it what the output must always satisfy.

**Validator agents** compare a built system against the DIB, clause by clause, and report alignment or drift. Every normative statement in a DIB should be traceable to observable behavior in the built system. Validators run post-implementation — during review, periodically, or on demand — and they measure what is, against what the DIB declared should be.

**Evaluation systems** (automated eval/scenario generators) work upstream of validation. They derive test scenarios *from* the DIB — translating evaluation dimensions, non-goals, and priority contracts into scenario families that probe the implementation's intent rather than mirroring its existing tests. Where a validator asks "does this built system honor the DIB?", an evaluation system asks "what cases would most stress-test the DIB's claims?" and generates them.

The rule that keeps a DIB serving all four: every load-bearing statement should be simultaneously human-legible, implementer-actionable, validator-traceable, and evaluator-testable.

## Core Stance

- A DIB declares what must be true, not how to make it true. The abstraction layer sits above implementation and is designed to survive architectural change.
- A DIB may specify behavioral contracts and output properties when the scope makes that specification load-bearing. Scope-appropriate specificity is correct; implementation specification is drift.
- A DIB is authored by a human (possibly collaborating with an agent), approved by a human, and treated as law by agents downstream.
- A DIB is a bridge, not a monologue. It should read as clearly to a human stakeholder as it does to an agent consuming it programmatically.
- A DIB should surface its central tensions explicitly. Principles that paper over tradeoffs are principles that will be ignored at the first edge case.

## Scope-Appropriate Specificity

The most common DIB drift is in either direction: too abstract to be actionable, or so specific that it collapses into an implementation plan. The correct level of specificity is determined by the DIB's *scope*.

A DIB for a company's core values is abstract by necessity. Its specifics are principles ("we do not ship features that require dark patterns to monetize"), not instructions.

A DIB for a specific module or component may legitimately include behavioral contracts ("this store must return results in monotonically increasing order of timestamp") and even numeric targets ("p95 query latency under 5ms on reference hardware").

A narrowly scoped leaf DIB for a single component may go further. It might specify "use middleware X" — because at that scope, the middleware choice *is* the intent to preserve, not an implementation detail.

The rule: specificity must match scope. A specific decision belongs in a DIB when (a) the scope is narrow enough that the decision is itself a design commitment, or (b) the decision is load-bearing intent that must survive future implementation changes. Everything else goes in a spec.

When including specifics, self-label them. "Intent-locked" vs "starting policy" vs "intent target" are three useful strengths. A reader should be able to tell which numbers are negotiable and which are not.

## Governing, Operational, and Capsule Content

DIBs accumulate content of different lifespans. Distinguishing them matters because downstream agents read the DIB as law, and capsule content is not law.

**Governing content** is timeless and authoritative. Purpose, principles, tradeoffs, evaluation dimensions, non-goals, behavioral contracts — these bind the system and every future piece of work within the DIB's scope. Validators compare the built system to governing content.

**Operational content** governs how humans and agents collaborate through the DIB — assumption protocols, question-asking conventions, review posture. This content is durable and re-usable across tasks, but it guides interaction rather than output.

**Capsule content** is timely and task-scoped. Controller prompts, one-off handoff messages, session-rehydration capsules. These are included for operational convenience (a DIB can launch an implementer directly) but they expire when the task they were written for completes. Capsule content must be labeled as such so future readers do not treat it as current law.

When including capsule content, use a clear heading or blockquote callout. For example: `## Controller Prompt (task-scoped, not governing)`. Future validators should treat unlabeled content as governing by default.

## Hierarchy

DIBs can stack. A company-wide DIB may govern target-level DIBs, which may govern feature-level DIBs, which may govern leaf DIBs for individual components. Child DIBs *inherit* from their parents: they may narrow or specialize the parent's intent, but they cannot quietly violate it.

When authoring a DIB that inherits from a parent, reference the parent and declare explicitly which of its non-negotiables apply unchanged, which are specialized, and which are relaxed (with justification).

When authoring a DIB that may become a parent to future child DIBs, include an "Implications for Child DIBs" section declaring what inheritors must state and what non-negotiables they cannot weaken. The inheritance contract shape — which fields are required, how non-negotiables are phrased — is documented as a pattern in the pattern library; author it there as the single source of truth rather than duplicating the contract in each DIB.

## Format

Write a DIB as a standalone Markdown document with the following structure. Required sections are always present. Conditional sections are included when they materially help the brief; omit sections that would otherwise be empty or padded.

### Required sections

```markdown
# Durable Intent Brief: <Title>

| Field | Value |
| --- | --- |
| Version | <v0.1> |
| Status | <draft / active / superseded> |
| Mode | <greenfield / iteration> |
| Date | <YYYY-MM-DD> |
| Scope | <one-line scope of what this DIB governs> |
| Change Summary | <short note; omit for first version> |

## Purpose

## Intended Outcome / Quality Bar

## Guiding Principles

## Core Tensions / Tradeoffs

## Evaluation Dimensions

## Non-Goals / Failure Modes

## Update Notes
```

### Conditional sections

Include when they sharpen the brief:

- **Current State Assessment** — for iteration mode; compares what exists against the target quality bar
- **Starting Assumptions / Reference Analogs** — for greenfield mode; surfaces premises and inspirations
- **Scope-Appropriate Specifics** (named by the DIB; e.g., "Storage Model," "Behavior Contracts," "Supported Inputs") — load-bearing specifics that survive implementation change
- **Implications for Next Iterations** — forward-scaffolding; conditional branches welcome
- **Implications for Child DIBs** — when authoring a parent DIB, the required-declarations contract for inheritors
- **What Must Not Regress** — iteration mode; explicit list of currently-working behaviors that must survive the change
- **Governing DIBs** — when this DIB is governed by or inherits from other DIBs; see below

Advanced patterns (calibration exemplars, behavioral hard failures, enforceability requirements, global-constraint specifications, decision rules, etc.) are documented in the pattern library and drawn on when the DIB's context calls for them.

### Declaring governing DIBs

A DIB that is governed by, or inherits from, other DIBs declares them with a `Governing DIBs:` field in its body, in one of two forms.

Inline form — one reference, or a short comma-separated list, on the field line:

```text
Governing DIBs: Engineering-Standards
Governing DIBs: Engineering-Standards, Platform-Governing-DIB
```

Block-list form — preferred for two or more references: the field line carries nothing, and each reference is a markdown `- ` list item, one per line, contiguous, immediately below the field line:

```text
Governing DIBs:
  - Engineering-Standards
  - Platform-Governing-DIB
```

State the absence of any governing DIB explicitly with `Governing DIBs: none`. A reference identifies a governing DIB by name or by a relative / repo-anchored path; an absolute local filesystem path is not a valid reference identity.

## Section Guidance

- **Purpose**: State what the DIB governs and why it exists. One or two paragraphs.
- **Intended Outcome / Quality Bar**: Define what good looks like in a way that can guide judgment. Specific enough to be testable, not so specific that it collapses into a spec.
- **Guiding Principles**: Numbered, typically 5–8. Each principle should lead with the rule and include a short rationale. Principles with only the rule and no reason produce implementers who follow the letter and miss the intent.
- **Core Tensions / Tradeoffs**: Name the central tensions explicitly as `X vs Y` pairs. These are forces to balance knowingly, not problems to solve away.
- **Evaluation Dimensions**: Declare the dimensions future iterations should be judged against. These are the rails validators and evaluation systems use. Qualitative dimensions are fine if they are concrete; each dimension should suggest how it would be observed.
- **Non-Goals / Failure Modes**: What the DIB is not trying to do, and what failure shapes it guards against. Keep this sharp — non-goals that sprawl dilute the brief.
- **Update Notes**: Brief provenance and what changed in this version. Can include a self-aware note on abstraction level when the DIB is deliberately kept high-level or deliberately includes specifics.

## A Minimal Example

The following is a compact illustrative DIB for a neutral domain. It demonstrates the required skeleton at a small scope. Real DIBs vary considerably in length depending on what they govern.

```markdown
# Durable Intent Brief: CLI Error Output Convention

| Field | Value |
| --- | --- |
| Version | v1.0 |
| Status | Draft |
| Mode | Greenfield |
| Date | 2026-04-22 |
| Scope | Error messages produced by the tool's command-line interface |

## Purpose

Define the design intent for error output produced by the CLI, so that users can
diagnose failures quickly without reading source code, and so that implementer
agents extending the tool produce error output that matches the tool's voice.

## Intended Outcome / Quality Bar

A user hitting an error should be able to tell, within seconds, whether the
failure was their input, their environment, or a bug in the tool. Messages
should be actionable by default.

## Guiding Principles

1. Name the failure class before the detail.
   Users need to classify the failure before they can triage it.

2. Propose the next action when one exists.
   If a typo is the likely cause, suggest the closest valid input.

3. Distinguish user error, environment error, and internal error in wording.
   Collapsing them teaches users to ignore error output.

4. Do not include stack traces in default output.
   Stack traces are a debug flag, not a default.

## Supported Error Classes

Every error message classifies its failure along exactly three classes.
The classes are *intent-locked* — they must remain distinguishable in
output regardless of implementation:

1. **User error** — the user has something they can change.
2. **Environment error** — something outside the tool needs attention
   (no network, disk full, permission denied).
3. **Internal error** — the tool itself is at fault.

Exact wording and short-code prefixes per class are *starting policy*
and may evolve with user research.

## Core Tensions / Tradeoffs

- Brevity vs. diagnostic completeness
- Consistency vs. context-appropriate tone
- Helpfulness vs. misleading suggestions when the cause is ambiguous

## Evaluation Dimensions

1. Classification clarity — can a user tell the failure class at a glance?
2. Actionability — does the message suggest a next step when one is knowable?
3. Voice consistency — do error messages across commands feel authored by the
   same tool?
4. Debug accessibility — is deeper detail available under a flag?

## Non-Goals / Failure Modes

- Localization of error messages (deferred)
- Structured error output for programmatic consumers (separate DIB)
- Collapsing user error and internal error into a single surface

## Update Notes

v1.0 — initial draft. Intentionally high-level; does not prescribe exact message
formats, which are left to the implementation spec.

## Controller Prompt (task-scoped, not governing)

You are implementing the error-output layer for the first time. Focus on
§Supported Error Classes and §Guiding Principles. Produce a minimum
implementation that classifies at least 80% of existing failure paths
correctly; surface unclassified paths for review rather than forcing
them into a class. Treat this prompt as historical once the initial
implementation lands.
```

This example is deliberately small. For a larger or more consequential DIB, expect additional sections drawn from the conditional list above and from the pattern library.

## Writing DIBs Downstream Systems Can Consume

A DIB is useful to machines only if its statements are traceable. Three habits help.

**Intent-backed statements.** Every normative statement should carry enough rationale that an implementer agent can extrapolate to cases the DIB does not cover. "Timestamps are always UTC" by itself is not enough; "Timestamps are always UTC — user-facing surfaces format to local time, but stored and logged values stay UTC so cross-timezone incidents remain correlatable" lets the agent reason about edge cases the DIB did not anticipate (background jobs, audit trails, third-party webhooks).

**Traceable clauses.** Each load-bearing statement should be identifiable enough that a validator can walk through the DIB and say, for each clause: satisfied here, out-of-scope with justification, or gap. Numbering, consistent headings, and clear pronouns make traceability cheap.

**Testable dimensions.** Evaluation dimensions should each suggest what "good" looks like in observable terms. An evaluation system reading "trustworthiness" as a dimension needs sub-bullets that indicate what trustworthiness looks like when present.

## Pattern Library

Beyond the base skeleton, DIBs commonly carry recurring patterns. A companion pattern library (where provided alongside this skill) is a domain-agnostic catalog of them, organized into eight clusters:

- Inheritance and cross-DIB machinery (when DIBs stack)
- Calibration moves (when words alone drift and examples are load-bearing)
- Substrate-upgrade moves (when a v1 shipped something legal-but-broken and v2 needs teeth)
- Global-constraint moves (when a system has constraints that only a coordinating layer can enforce)
- Named-vocabulary moves (when the DIB introduces primitives downstream work must preserve)
- Decision-support moves (priority-ordered rules, heuristics, arbitration ladders)
- Text-level signals (self-labeled specificity, binding-constraint escalation, meta-framing)
- Operational and collaboration moves (assumption protocols, controller prompts, rehydration capsules)

The library is not a menu to apply reflexively. Patterns are tools; include only those that sharpen the DIB for the work it governs.

## Guardrails

- Do not drift into implementation detail at a scope broader than the DIB governs. A leaf DIB may legitimately specify a library or format; a cross-cutting DIB that does the same is overreaching.
- Do not pad with generic truisms. Every principle should rule something in or out.
- Do not invent intent the user has not supplied. If the author has not committed to a position, do not manufacture one; ask.
- Do not let non-goals dominate the brief. Non-goals are a scalpel, not a wall.
- Do not let iteration mode turn into a full audit. Current State Assessment is comparative, not exhaustive.
- Do not let the document grow into a pseudo-spec. If you are describing task decomposition or execution sequencing, you have left the DIB layer.

## Quality Bar

- The brief is compact and high-signal; every section earns its place.
- Load-bearing statements are intent-backed.
- Capsule content, when present, is labeled.
- Tradeoffs are surfaced, not hidden.
- A first-time reader can answer, within one pass: what this governs, what good looks like, what is negotiable, and what is not.

If the work would benefit from a DIB but the user has not asked for one explicitly, say so plainly and explain why it would help. Do not silently author one; the artifact only works if the human owns it.

## Optional: The Folderized Lifecycle Layer

Everything above stands on its own: a DIB can be a single standalone Markdown file. For systems that manage many DIBs over time, an optional heavier layer adds lifecycle management. It is not required to author or use a DIB, and is described here only so adopters can decide what to opt into.

In this layer, a DIB lives in a `<name>.dib/` folder whose `DIB.md` is the canonical intent entrypoint. Alongside it sit companion surfaces:

- **`versions/`** — immutable full snapshots (`vNNN.md`) written whenever `DIB.md` changes, so history is recoverable and never hand-maintained as deltas.
- **`authorship.yaml`** — an authorship/provenance ledger recording who ratified which change.
- A folderized `DIB.md` carries a small leading metadata block (identity/lifecycle fields) above the DIB body; a flat DIB is the body alone.

A **registry file** lets DIBs stack into trees: it records which folders are registered tree roots, name aliases, and cross-tree precedence. Absence of the registry is not a defect — a lone DIB folder is treated as a degenerate single-tree forest.

Governing surfaces (`DIB.md`, `versions/`, `authorship.yaml`, and the tree-root instruction files) are **protected**: an agent must read the tree's write-doctrine before editing any of them ("no read = no write"), and an authored edit requires one of a short **authority chain** of proofs — just-received explicit human approval for this specific edit, a matched open author role editing within already-ratified intent, or a recorded handoff of the author role. New non-negotiables always escalate to human approval. If the doctrine file is unavailable, the failsafe is to escalate to the human before any governing write.

A set of lifecycle operations wraps these rules — **create, move, rename, edit, adopt, register, validate, repair** — each of which runs a gate-hygiene sub-step and reports what it did (operations are never silent). Gate hygiene triggers only on explicit invocation or a semantic workflow event the user or orchestrator initiated — never on an ambient filesystem watcher or a silent provider hook. Operations treat a nested DIB folder as an opaque boundary: intent inheritance can flow across `.dib/` boundaries, but operational edit authority cannot leak across them.

For programs large enough to need phased execution, a companion phased-execution workflow can take an accepted umbrella DIB through phase contract briefs, sequential phase specs, per-phase evaluations, and final acceptance, using the DIB as the first entry in its governing-law stack. For smaller scopes, a DIB flows directly into a spec or directly to an implementer agent, with no workflow orchestration.

## Provider notes

The doctrine above is provider-neutral. These mechanics are agent-harness-specific.

- **Invocation.** In agent harnesses that support slash commands, the skill and its lifecycle operations are invoked through a `/dib` command surface (e.g., `/dib create`, `/dib edit`, `/dib validate`). In harnesses without that surface, the same operations are performed manually against the artifact shape described above.
- **Instruction-file gate blocks.** In the folderized layer, the tree-root protection is carried by a managed gate block inside the harness's agent-instruction file. For Claude-family agents that file is `CLAUDE.md`; for OpenAI/Codex-family agents it is `AGENTS.md`. An adopter on a single provider maintains only that provider's file; an adopter targeting both maintains the block in both.
- **Consumers.** The four-consumer model is provider-agnostic — implementer, validator, and evaluation-system consumers can be any capable agent. The DIB is authored to be legible to agents of any family, not tuned to one model.
- **User-supplied automation.** If an adopter wants automatic gate hygiene (e.g., on commit, on save), they may add their own hook that *semantically invokes* the cleanup operation. That is an opt-in customization, not a system-supplied behavior; the system commits only to invokability on demand.

## When NOT to Use

A DIB is the wrong artifact for:

- **Implementation plans, task decomposition, or execution sequencing.** Those are specs. If you are describing *how* to build in ordered steps, you have left the DIB layer.
- **Architectural detail, file layout, or prompt mechanics** at a scope broader than the DIB governs.
- **A full audit of an existing system.** A DIB compares against intent; it is not an exhaustive review. Iteration-mode Current State Assessment is comparative, not a line-by-line audit.
- **Run reports, changelogs, or backlogs.** A DIB is durable governing law, not a record of activity.
- **Manufacturing intent the author has not supplied.** If the human has not committed to a position, the DIB should ask, not invent one. The artifact only works if the human owns it.

## Partial Adoption

You can adopt the DIB *artifact and authoring doctrine* completely independently of the folderized lifecycle layer, the registry, and any companion workflow.

**Minimum viable adoption (no dependencies).** Write a DIB as a single standalone Markdown file using the required-sections skeleton in **Format**. That file is fully consumable by humans and by any implementer/validator/evaluation agent you point at it. Nothing above the "Optional: The Folderized Lifecycle Layer" heading depends on any other component — the pattern library sharpens a DIB but is not required, and its eight clusters are summarized inline here.

**What is optional (add only if you need it):**

- **Folderization** (`.dib/` + `versions/` + `authorship.yaml`) — add when you need recoverable version history and authorship provenance for many DIBs over time. A flat file is otherwise sufficient.
- **The registry and DIB trees** — add when DIBs must stack and inherit across a hierarchy. A single DIB needs no registry.
- **Gate protection, the write-doctrine, and lifecycle operations** — add when multiple agents edit governing surfaces and you need enforced edit-authority. A solo author editing one file does not.
- **The companion phased-execution workflow** — add only for programs large enough to need phased, gated execution.

**What breaks if you take only part of it:**

- Taking the folderized layer without the registry is fine — a lone DIB folder is treated as a single-tree forest, and registry absence is explicitly not a defect.
- Taking gate protection without the write-doctrine file breaks: the "no read = no write" rule points at a doctrine document, and if that document is missing the safe behavior is to refuse governing writes and escalate to a human. Ship the doctrine with the gate, or run without the gate.
- The `Governing DIBs:` field only resolves if the referenced parent DIBs actually exist and are reachable by name or relative path. Declaring a parent that is not present yields an unresolved reference, not silent inheritance.
- The four-consumer model works regardless of which optional layers you adopt — it is a property of how you *write* the DIB, not of the surrounding machinery.
