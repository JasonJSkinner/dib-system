---
name: DIB
version: "2.1.2"
description: "Create a Durable Intent Brief (DIB): a human-authored document that bridges design intent into agent-executable governance. DIBs define what good looks like, capture governing principles and tradeoffs, establish evaluation dimensions, and specify behavioral contracts at a scope-appropriate level of abstraction. Use when the user invokes /DIB, asks for a Durable Intent Brief, or needs to define the quality bar and intent for an artifact, workflow, or system. Supports greenfield and iteration modes. Do not use for internal implementation plans, task decomposition, or execution sequencing — those are specs, not DIBs. v2.1 adds lifecycle ops (create / move / rename / edit / adopt / register / validate / repair) with workflow-embedded gate hygiene + a lazy-loaded gate-cleanup sub-command; v2.1.2 adds immutable versions/vNNN.md snapshots for DIB.md-mutating ops."
---

> **Terminology note:** "PRB" / "Phase Review Brief" referenced in this skill is the same as "PCB" / "Phase Contract Brief". When writing new prose, prefer "PCB (formerly PRB)" at first reference and "PCB" thereafter.

> **v2.1 note:** v2.1 is **additive** over v2.0 — the four-consumer model, scope-appropriate specificity, governing/operational/capsule content distinction, hierarchy/inheritance framing, the section skeleton, and the pattern library are unchanged. v2.1 adds DIB-tree gate hygiene to the skill: a workflow-embedded sub-step in eight lifecycle operations + a lazy-loaded `gate-cleanup` sub-command. The authoring doctrine below stands unchanged; the lifecycle-operations section near the end of this file is the new surface.

# Durable Intent Brief (DIB)

A Durable Intent Brief is a human-authored document that declares what a design is *for*, what *good* looks like, and the governing principles, tradeoffs, and evaluation dimensions that shape it. It is the primary bridge between human design intent and machine-executable work: a durable artifact that humans author and approve, and that implementer agents, validator agents, and evaluation systems consume as governing law.

DIBs are written upstream of implementation. They do not describe how a system is built — they describe what it must honor. That framing is what lets a DIB survive architectural change: the principles, tradeoffs, and behavioral contracts it defines remain true even as the code that implements them is rewritten.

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

Do not use a DIB for:

- Internal implementation plans, task decomposition, or execution sequencing (those are specs)
- Architectural detail, file layout, or prompt mechanics at a scope broader than the DIB governs
- A full audit of an existing system (a DIB compares against intent; it is not an exhaustive review)
- Run reports, changelogs, or backlogs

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

When authoring a DIB that may become a parent to future child DIBs, include an "Implications for Child DIBs" section declaring what inheritors must state and what non-negotiables they cannot weaken. The contract shape — which fields are required, how non-negotiables are phrased — lives in the pattern library as the single source of truth. Point to it rather than duplicating it here.

Full inheritance machinery, including upward back-links, load-bearing invariant callouts, and the parent/child contract template, is documented in the pattern library (see `references/pattern-library.md`).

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

Advanced patterns (calibration exemplars, behavioral hard failures, enforceability requirements, global-constraint specifications, decision rules, etc.) are documented in `references/pattern-library.md` and loaded on demand when the DIB's context calls for them.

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
| Date | <YYYY-MM-DD> |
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

`references/pattern-library.md` is a domain-agnostic catalog of patterns that DIBs commonly carry beyond the base skeleton. Load it when the current DIB's context suggests patterns would help. The library is organized into eight clusters:

- Inheritance and cross-DIB machinery (when DIBs stack)
- Calibration moves (when words alone drift and examples are load-bearing)
- Substrate-upgrade moves (when a v1 shipped something legal-but-broken and v2 needs teeth)
- Global-constraint moves (when a system has constraints that only a coordinating layer can enforce)
- Named-vocabulary moves (when the DIB introduces primitives downstream work must preserve)
- Decision-support moves (priority-ordered rules, heuristics, arbitration ladders)
- Text-level signals (self-labeled specificity, binding-constraint escalation, meta-framing)
- Operational and collaboration moves (assumption protocols, controller prompts, rehydration capsules)

The library is not a menu to apply reflexively. Patterns are tools; include only those that sharpen the DIB for the work it governs.

## Companion Workflow (optional)

A DIB defines the quality bar. For programs large enough to need phased execution, the companion skill `/dib-to-prbs-to-specs-to-evals` (formerly `/dib-to-done` in v2.0 narrative; the canonical name as of v2.1 is the longer hard-gated form) takes an accepted umbrella DIB through phase review briefs (PRBs), sequential phase specs, per-phase evaluations, and final acceptance. It uses the DIB as position #1 in its governing-law stack — every downstream artifact must align with it.

For smaller scopes, a DIB flows directly into a spec or directly to an implementer agent. No workflow orchestration is required.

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

---

# Lifecycle Operations

> **What v2.1 adds.** Eight lifecycle operations — `create`, `move`, `rename`, `edit`, `adopt`, `register`, `validate`, `repair` — each carry a workflow-embedded DIB-tree gate hygiene sub-step. A ninth surface, the `/dib gate-cleanup <tree>` sub-command, lazy-loads cleanup logic from `references/gate-cleanup.md` on explicit invocation. The composable invocation `/dib heal --gate-blocks <tree>` is an alias form that routes to the same lazy-loaded subroutine — when invoked standalone it behaves as `/dib gate-cleanup`; when invoked via `/dib repair`'s explicit-mutation-authorized surface, the subroutine runs with `--apply` implicit.
>
> **What v2.1 does NOT add.** No ambient filesystem watchers. No git/IDE/CI hooks. No always-on observers. No standalone `gate-cleanup` skill. The DIB-authoring doctrine above (four-consumer model, scope-appropriate specificity, the section skeleton, the pattern library) is unchanged.

> **Path resolution note.** All `~/.agentic-systems/...` literals throughout this section are the canonical default path. The actual installed location is resolved via `paths.py` / `$AGENTIC_SYSTEMS_HOME` (env-var → config → home-derived default chain). Agents reading this skill at runtime should resolve via `paths.py.resolve_paths()` rather than hardcoding the tilde form.

## The hook trigger taxonomy — the load-bearing constraint

Gate hygiene triggers on three classes of event ONLY:

| Trigger class | Status | Example |
|---|---|---|
| Explicit user invocation | ✅ Accepted | `/dib gate-cleanup <tree>` |
| Semantic DIB-skill workflow trigger | ✅ Accepted | `/dib create` / `/dib move` / `/dib rename` / `/dib edit` / `/dib adopt` / `/dib register` / `/dib validate` / `/dib repair` runs hygiene as a sub-step |
| Validator recommendation | ✅ Accepted | Validator surfaces "run `/dib gate-cleanup`" — non-mutating recommendation |
| Ambient filesystem watcher | ❌ Rejected | A file watcher mutates `CLAUDE.md` on a `.dib/` folder move |
| Provider hook | ❌ Rejected | A git / IDE hook silently runs cleanup |

> **Mantra:**
> *"Explicit or semantic, yes. Ambient/invisible, no."*

The governing distinction: the trigger MUST be a semantic DIB-system event the user or orchestrator initiated — NOT an ambient observer of filesystem state. Users who want complete `CLAUDE.md` / `AGENTS.md` cleanliness MAY add their own hooks (post-commit, pre-push, IDE save, file-watcher) that *semantically invoke* `/dib gate-cleanup <tree>`; that is an opt-in user customization, not a system-supplied feature.

## The protected surfaces (what's gated)

The `DIB-TREE-GATE` managed block in a registered DIB tree's `CLAUDE.md` / `AGENTS.md` protects these surfaces:

- **`DIB.md`** — the canonical intent entrypoint of each `.dib/` in the tree
- **`versions/`** — the version history folder of each `.dib/` in the tree
- **`authorship.yaml`** — the authorship-provenance ledger of each `.dib/` in the tree
- **The tree-root `CLAUDE.md` / `AGENTS.md`** — the files carrying the managed `DIB-TREE-GATE` block itself
- **The same set inside every nested `.dib/`** down the tree

A separately-registered nested `.dib/` (a `forests.yaml` `trees:` entry with `registered: true`) is its own tree on its own terms — it has its own gate, its own protected surfaces, its own authority chain.

## The "no read = no write" rule

Before editing any protected surface, an agent MUST read `~/.agentic-systems/_gates/dib-write-gate.md` in the same session. **No read = no write.** This is the documentation-layer primary-enforcement surface for DIB edits. The validator detects "no read = no write" violations by tool-call-sequence inspection of the agent transcript (FM 39).

**The only exception:** a cached-read carry-over annotation — a recorded note (a Validation Record) that the doctrine was read earlier and is current. Format: `{ts, target: doctrine_read, doctrine_path: <abs-path>, doctrine_sha256: <hash>, agent_actor_instance_id: <id>, expires_after: <session_id or run_id>}`, inline in the agent's transcript (not a sidecar file).

**The authority chain — three proofs**:

- **(a)** Explicit, just-received human approval for *this specific edit*. Recorded as `revision_events: human_ratification`. Blanket session-wide approval and approval for a different edit do not count.
- **(b)** Actor-instance match against the current open DIB-author role, AND the edit qualifies as clarification inside already-ratified intent under the 5-point gate. A new non-negotiable *always* escalates to human approval, regardless of self-approval state.
- **(c)** Explicit handoff record in `authorship.yaml` transferring the `dib-author-orchestrator` role to the agent's `actor_instance_id`.

If none of (a)/(b)/(c) holds: human approval is required. The agent may draft, propose, or stage the edit *in chat*; it may not commit bytes to a protected surface.

**Bootstrapping refusal — doctrine file unavailable.** If `~/.agentic-systems/_gates/dib-write-gate.md` (the install-resolved doctrine path; resolved via `paths.py` / `$AGENTIC_SYSTEMS_HOME`) is not readable — the agentic-systems layer hasn't been built yet, the file has been deleted, the environment is partially installed — the failsafe applies: **the agent MUST escalate to the actual human user via chat before any governing-write attempt.** "Cannot read the doctrine" is a "no read" condition, and "no read = no write" is absolute. The agent surfaces, in chat: *"The DIB write-gate doctrine file is unavailable at the resolved path; per the tripwire failsafe I cannot perform this governing-write without escalation — confirming with the actual human user before proceeding."* The agent does not guess at doctrine content, does not proceed on the assumption that the rules are "probably fine", and does not stage the edit. The heal-tool likewise refuses to operate while the doctrine file is missing — it cannot install a tripwire pointing at a non-existent target.

> **Limitation note.** `/dib edit` ships with the doctrine-read preflight + three-proofs check (using `authorship.yaml` as read-only source). The `authorship.yaml` append-only event-log writer (with `actor_instance_id` resolution / `run_id` tracking / `continuity_state` transitions / `revision_events` typing) is **deferred**. With no writer, proof-(c) "explicit handoff record" depends on **pre-existing** handoff records (manually authored or from an external tool). Proof-(b) actor-instance match remains the natural self-author path. Proof-(a) just-received explicit human approval also works. **Where the in-skill help for this limitation lives:** here in this `/dib edit` section of `SKILL.md` is the canonical surface — `references/op-contracts.md` `/dib edit` section cross-refers to this note. A future enhancement may add a `/dib edit --help` CLI form; that surface is `manual://`-deferred.

## Immutable version snapshots — DIB.md-mutating ops

The `versions/` directory is a protected surface. The snapshot writer is the sanctioned workflow path for tool-created immutable `versions/vNNN.md` files; historical snapshots are never hand-maintained separately.

Snapshot scope: `/dib create`, `/dib edit`, and any future `/dib` op that writes `DIB.md` MUST run the snapshot contract. `/dib move` and `/dib rename` MUST NOT snapshot because they do not rewrite `DIB.md`; `/dib adopt`, `/dib register`, `/dib validate`, and `/dib repair` snapshot only if their implementation explicitly changes `DIB.md`.

Snapshot timing: before mutating `DIB.md`, the op MUST ensure the current pre-edit DIB content is already represented by its current `Version:` snapshot. If the current `Version:` has no exact `versions/vNNN.md` snapshot, the sanctioned writer writes that missing current snapshot first or refuses before any edit. After intent edits are applied, the op bumps the `Version:` line and saves the complete resulting `DIB.md`; the same writer then copies that complete resulting `DIB.md` to `versions/vNNN.md`. Historical snapshots are full files, never deltas.

Numbering: snapshot names are `vNNN.md` (three-digit zero-padded). Numbering is monotonic and collision-refusing: never overwrite an existing `versions/vNNN.md`; a collision is an error requiring human repair. The current `DIB.md` `Version:` line MUST match the latest immutable snapshot filename and content. On create, the first folderized version is `v001` and `versions/v001.md` is a complete snapshot of the created `DIB.md`. On edit, the next version is the previous latest + 1.

The sanctioned writer is `lib/dib_version_snapshots.py` — ops use `apply_versioned_edit(dib_dir, edited_text)` (ensures pre-edit snapshot, bumps to latest+1, writes DIB.md, writes the immutable final snapshot; refuses on any collision or version drift).

## The eight lifecycle ops — gate-hygiene contracts at a glance

Each op runs a gate-hygiene sub-step as part of its execution AND reports what the sub-step did. The hygiene sub-step satisfies the §hook-taxonomy because the op was user-or-orchestrator-initiated (semantic DIB-skill workflow trigger), not because filesystem state changed.

| Op | Gate-hygiene sub-step |
|---|---|
| `create` | Distinguish nested-in-existing-tree (no local gate; inheritance from ancestor root) from new-registered-tree-root (heal-tool delegation to install canonical block); folderized creates set `dib_schema: dib.v1` in frontmatter envelope and write `versions/v001.md` as a complete immutable snapshot of the created `DIB.md`. |
| `move` | After the filesystem move + `forests.yaml` registration update (if root moved), run gate-hygiene cleanup on affected source AND destination trees. Effective-authority recompute is INFO/WARN (FM 56), not FAIL. **Never rewrites `DIB.md`. Never version-bumps.** |
| `rename` | After folder rename + `forests.yaml` `trees:` / `aliases:` updates (registered-root only), run gate-hygiene cleanup on affected tree. **Never rewrites `DIB.md`. Never version-bumps.** |
| `edit` | Enforce "no read = no write" doctrine-read precondition + three-proofs authority check. Enforce the immutable snapshot contract for `DIB.md`: pre-edit current snapshot present or written/refused, then bumped final `DIB.md` copied to `versions/vNNN.md` with no overwrite. Post-edit, re-check tree-root gate integrity (an edit to `CLAUDE.md`/`AGENTS.md` could have damaged the managed block — FM 37c/59); surface, do not silently re-heal. |
| `adopt` | Bring foreign `.dib/` under registered tree; reconcile its local gate per registration outcome (remove if becomes nested non-root; install if becomes registered root; surface contradiction for repair if conflicting). Adopted `.dib/` retains its own `versions/` / `authorship.yaml` / role blocks. |
| `register` | Write `trees:` entry `{ root: <path>, registered: true }` to `forests.yaml`; add `aliases:` if needed; delegate heal-tool for tree-root gate install; run cleanup on newly-registered tree. **`authority_cascade:` precedence changes are constitutional events** — loudly surface human-approval requirement. |
| `validate` | Non-mutating FM 37/58/59/60/64 detection; recommend `/dib gate-cleanup` where drift is detected. Hash is fast-path cache only; semantic validity is content-check against the four load-bearing rules inside the markers. Respects recursion-stop at nested-tree boundaries. |
| `repair` | Authorized mutation counterpart: heal-tool delegation for FM 37; surgical-repair FM 59; remove redundant non-root nested blocks (FM 58); **surface FM 60 contradictions for explicit human decision** (never silently overwrite). Emits a Validation Record. Alias landing zone for `/dib heal --gate-blocks <tree>`. |

Detailed per-op contracts (including the precise outside-marker preservation invariant, the registry-as-truth resolution chain, the recursion-stop semantics, and the heal-tool delegation interface) live in `references/op-contracts.md` — load on demand when implementing an op.

**Invocation forms (typical shapes).** The eight ops are invoked through the `/dib` skill surface:

```text
/dib create <path-or-name>          # create new .dib/; folderized with dib_schema: dib.v1
/dib move <src> <dst>               # filesystem-move a .dib/; recompute T1 implicit-parent
/dib rename <src> <new-name>        # rename .dib/ folder; update forests.yaml trees/aliases
/dib edit <dib-path>                # authored edit to governing surface; doctrine-read preflight + three proofs
/dib adopt <foreign-path> [--into <tree>]   # bring foreign .dib/ under registered tree
/dib register <tree-root>           # register .dib/-collection as DIB tree root in forests.yaml
/dib validate <tree>                # non-mutating FM 37/58/59/60/64 detection; recommends gate-cleanup
/dib repair <tree> [--apply]        # authorized-mutation repair; --apply required to mutate
```

Each op MUST report what it did (per the general contract — never silent). Detailed per-op semantics in `references/op-contracts.md`.

## Gate-hygiene dispatch line — lazy-load

**Gate hygiene: when explicitly requested (via `/dib gate-cleanup <tree>` or `/dib heal --gate-blocks <tree>`, OR as a sub-step of an `/dib` workflow op), load the gate-cleanup subroutine from `references/gate-cleanup.md`; do not perform gate dedupe automatically.**

The cleanup subroutine handles detection + (authorized) repair for FM 58 (redundant nested), FM 59 (malformed), FM 60 (contradictory — surfaces, never silently rewrites), FM 64 (raw-depth placement), and delegates to the heal tool (`~/.agentic-systems/lib/heal-dib-gate-block.py`) for FM 37 install/complete cases.

## Recursion-stop awareness

Every `/dib` op treats a nested `*.dib/` folder — and *especially* a separately-registered nested DIB tree — as an opaque boundary. Concretely:

- The parent's edit-lease / authorship gate stops at the child boundary
- The parent's `authorship.yaml` `artifact_scope` does not extend into a child
- The heal pass (and `/dib gate-cleanup`, `/dib repair`) operates on the registered tree root, not recursively into separately-registered nested `.dib/`
- The validator pass on the parent stops at the child boundary

A parent-side op that walks down into a child `.dib/` to edit a protected surface is operating *on the child DIB* and is subject to the child's gate — "tree-recursive doctrine scope" means the doctrine's *rules* apply at every level, not that the doctrine *file* (or the tripwire) is re-installed at every level.

The boundary is explicitly **bidirectional**: parent-side ops stop at nested-child boundaries AND child-side ops stop at enclosing-parent + sibling boundaries. Crossing the boundary in any direction requires entering the *target* DIB's own authority / authorship / gate / protected-surface context. The invariant: *"Inheritance can flow across `.dib/` boundaries. Operational edit authority cannot leak across `.dib/` boundaries."*

## `forests.yaml` integration — registry-as-truth

Hygiene-relevant ops (`move`, `rename`, `adopt`, `register`, `validate`, `repair`, `gate-cleanup`) consult `~/.agentic-systems/forests.yaml` for:

- **Tree-root resolution** — is this `.dib/` a registered tree root or a nested member? (Drives gate placement per §18.8.)
- **Alias resolution** — `@<scope>/...` aliases via `aliases:` (unresolved alias at Levels 0-2 = WARN per FM 63, NOT FAIL).
- **Cross-tree precedence** — `authority_cascade:` rank (FM 50).
- **Provider scheme registration** — `providers:` for deferral-URI scheme recognition (FM 62).

**Absent `forests.yaml`:** treat the local `.dib/` tree as a degenerate single-tree forest (the tree root is the topmost `.dib/`-collection folder by filesystem position). Gate-cleanup operates on that. Absence of the registry is **not** a defect; it is part of progressive enhancement.

`/dib register` is the only op that **writes** to `forests.yaml`. Schema reference: `synthesis/forests-yaml-schema-v4.md` (companion design artifact; not duplicated here).

## The folderized `DIB.md` schema + the `Governing DIBs:` field

A folderized DIB lives in a `<name>.dib/` folder whose **`DIB.md`** is the
canonical intent entrypoint. A folderized `DIB.md` has two parts:

1. **Frontmatter envelope** — a leading YAML block delimited by `---` lines,
   carrying machine-read metadata: `dib_schema: dib.v1` (required for a
   folderized DIB; `/dib create` always sets it) plus the
   identity / lifecycle fields (`id`, `type`, `title`, `version`, `status`). The
   envelope is metadata, not governing prose.
2. **Body** — the DIB document proper: the `# Durable Intent Brief: <Title>`
   heading, the `Field | Value` table, and the section skeleton from §Format
   above. The body is what humans author and downstream consumers read as law.
   A flat (non-folderized) DIB is the body alone; folderization adds the
   envelope plus the `.dib/` companion surfaces (`versions/`, `authorship.yaml`).

### The `Governing DIBs:` field — canonical format

A DIB that is governed by, or inherits from, other DIBs declares them with a
`Governing DIBs:` field in its body. This is the field the FM 49 validator
resolves — author it in one of exactly two canonical forms.

**Inline form** — one reference, or a short comma-separated list, on the field line:

```text
Governing DIBs: @global/Engineering-Standards
Governing DIBs: @global/Engineering-Standards, @project/Product-Governing-DIB
```

**Block-list form** — preferred for two or more references: the field line
carries nothing, and each reference is a markdown `- ` list item, one per line,
contiguous, immediately below the field line:

```text
Governing DIBs:
  - @global/Engineering-Standards
  - @project/Product-Governing-DIB
```

State the absence of any governing DIB explicitly with `Governing DIBs: none`.

A reference is either an `@<scope>/<name>` alias — resolved via `forests.yaml`
`aliases:`, or via a `trees:` entry name (a registered tree name auto-aliases
via its root) — or a relative / repo-anchored path to a governing `.dib/`. An
absolute local filesystem path is not a valid reference identity (FM 53).

> **Why the format is pinned.** The two forms above are the complete grammar the
> FM 49 resolver parses. Keep block-list items contiguous with the field line,
> one reference per `- ` line; do not place list items beneath a field line that
> already carries inline content. The block-list form is preferred for multiple
> references — unambiguous and diff-friendly.

## Out-of-scope items closed by v2.1

- **Install-gate automation follow-up** — ARCHITECTURALLY SUPPLANTED by this v2.1 workflow-embedded model (eight-op + sub-command, not just create). If the heal-tool delegate (`~/.agentic-systems/lib/heal-dib-gate-block.py`) is unavailable, FM 37 install/complete delegation surfaces a bootstrapping-failure error rather than performing the install. The supersession applies to the architectural decision: gate hygiene lives inside the workflow, triggers from the workflow, and is invoked on demand.
- **Ambient-hook tooling** — REJECTED under the hook taxonomy. The user-extension escape hatch is documented but not implemented (users may add their own semantic-invoke hooks; the DIB system commits only to invokability-on-demand).
- **Standalone `gate-cleanup` skill** — Rejected under the public hook taxonomy and CLI-context-bloat constraint. The cleanup logic is a `references/`-loaded sub-document, not a top-level skill.

## Cross-references

- **Managed-block convention + registered-tree-root placement** — the installed gate doctrine and `forests.yaml` registry define where managed regions live.
- **Full gate doctrine + heal tool contract** — `~/.agentic-systems/_gates/dib-write-gate.md` and `~/.agentic-systems/lib/heal-dib-gate-block.py`.
- **Independent authorship boundary per `.dib/`** — the edit-lease model governs parent/child DIB boundaries.
- **DIB schema** — `dib_schema: dib.v1` plus the validator FM identifiers named above.
- **Implementation path portability** — `paths.py`, `AGENTIC_SYSTEMS_HOME`, and install-time substitution.
