# DIB Write Gate — Authority-Chain Doctrine

<!-- BEGIN DIB-TREE-GATE -->
<!-- This block placeholder is preserved by heal-dib-gate-block.py. -->
<!-- The doctrine file itself does NOT carry a marker-bracketed managed block in its own content — it is the doctrine the tripwire *points to*, not a tree-root tripwire instance. These markers are placeholder annotations; future heal-tool sweeps MUST NOT misclassify this file as a tripwire instance. -->
<!-- END DIB-TREE-GATE -->

> **What this doctrine is.** This is the full authority-chain doctrine that every registered DIB tree's inline `CLAUDE.md` / `AGENTS.md` tripwire points to. The tripwire is intentionally compact. The detailed authority-chain reasoning lives here, in one canonical file, not duplicated inline across tree gates. Updates to write-classes taxonomy, FM cross-references, or authority-chain rules land in this one file.

---

## 1. When to consult this file

An agent reading this file was sent here by a DIB tree's path-local `CLAUDE.md` / `AGENTS.md` — the inline `DIB-TREE-GATE` tripwire — because it is about to **write to a protected surface in that DIB tree**. The tripwire's rule is absolute: **"Before editing any protected surface, read this. No read = no write."**

Three triage outcomes from here:

1. **The write target is a protected surface** (see §2) — continue through this doctrine; the authority chain (§4) gates the write.
2. **The write target is a non-governing companion or derived file** — return to the DIB tree and consult *that file's* 5-field role block. Role-blocked companions are governed by the lifecycle declared in their role block, not by this doctrine.
3. **The write target has no role block, no clear classification, or you cannot establish the authority chain** — do not write. Surface the proposed edit in chat, cite the target file by path, and escalate (see §4.6 and §8). The failsafe is *escalate via chat, not via filesystem.*

This doctrine pairs with the inline tripwire's four load-bearing rules: protected-set enumeration; mandatory-pre-write-read pointer to this file; non-governing role-block pointer; escalate-via-chat failsafe. The tripwire asserts those rules in compact form; this file is their full statement.

---

## 2. Scope — protected surfaces in this DIB tree

The protected-surface set this doctrine governs is **tree-recursive**. For the registered DIB tree this gate covers, the protected surfaces are:

- **`DIB.md`** — the canonical intent entrypoint of each `.dib/` in the tree.
- **`versions/`** — the version history folder of each `.dib/` in the tree (every file inside it).
- **`authorship.yaml`** — the authorship-provenance ledger of each `.dib/` in the tree.
- **The tree-root `CLAUDE.md` / `AGENTS.md`** — the files carrying the managed `DIB-TREE-GATE` block itself (the gate file is gated; it is in the protected set).
- **The same set inside every nested `.dib/`** down the tree — a nested `.dib/`'s `DIB.md`, its `versions/`, its `authorship.yaml`.

**The stopping rule.** This doctrine's scope stops at any nested `.dib/` that is *separately registered as its own DIB tree root* in `~/.agentic-systems/forests.yaml` `trees:` (a `registered: true` entry). A separately-registered nested `.dib/` has its own gate, its own protected-surface set, its own authority chain; it is its own tree, on its own terms. Operations that walk *down* into such a separately-registered child are operating on the child DIB and are subject to the child's gate, not this one.

**Why "tree-recursive" does not mean "gate-file duplicated everywhere."** The registered-tree-root gate covers the whole tree; a nested `.dib/` *inherits* it (§5 below). "Tree-recursive" means the doctrine's *rules* apply to a protected surface at any depth in the tree, not that the doctrine *file* (or the tripwire) is re-installed at every level. A redundant nested gate is hygiene debt, not a requirement (§5; FM 58).

**Connection to the recursion-stop rule.** A parent DIB's edit-lease / authorship gate, its `authorship.yaml` scope (`artifact_scope` covers the parent's own files, never a child `.dib/`'s files), the heal tool's gate-block install/repair, and the validator pass all **stop at the child `.dib/` boundary**. A parent operation that walks down into a child `.dib/` to edit a protected surface is operating on the child DIB and is subject to the same doctrine *as that child's gate* — which, if the child is not separately registered, is *this* gate, applied at that depth. The recursion-stop rule is what makes "a nested `.dib/` is its own DIB" structurally true rather than aspirational; this doctrine's tree-recursive scope is its write-gate corollary.

The bidirectional `.dib/` lease invariant — *"Inheritance can flow across `.dib/` boundaries. Operational edit authority cannot leak across `.dib/` boundaries."* — applies here in both directions: parent-side ops stop at nested children AND child-side ops stop at enclosing parents + siblings. Cross-boundary crossings in any direction require entering the target DIB's own authority / authorship / gate / protected-surface context.

---

## 3. The "no read = no write" rule

An agent **must read this doctrine file before any governing-write** — before any Edit or Write that commits bytes to a protected surface (§2). This is not advisory. The inline tripwire's mandatory-pre-write-read assertion is the primary documentation-layer enforcement surface for DIB edits; validator checks are the secondary, post-hoc enforcement surface.

**Detection.** The validator detects "no read = no write" violations by **tool-call-sequence inspection of the agent transcript / session JSONL** (FM 39): an Edit or Write to a governing surface (`DIB.md`, `versions/`, `authorship.yaml`, or the tree's `CLAUDE.md` / `AGENTS.md`) without a preceding Read of this doctrine file is a violation. The Read on the doctrine file MUST precede the write to the governing surface **within the same session**.

**The only exception.** A cached-read carry-over is permitted **only** if the agent's transcript carries an explicit cached-read carry-over annotation — a recorded note that the doctrine was read earlier (in this session, or in a documented prior session whose context carried over) and that its content is current. Implicit "I probably read it once," inferred carry-over, or "the orchestrator must have read it" do not satisfy the exception. When in doubt, re-read; re-reading this file is cheap and the safe failure mode.

### 3.1 Cached-read carry-over annotation FORMAT

The cached-read carry-over annotation is a **chat-visible Validation Record** recorded inline in the agent's transcript (not as a sidecar file). The schema:

```yaml
validation_record:
  ts: <ISO-8601 timestamp of the annotation>
  target: doctrine_read
  doctrine_path: <absolute path to the doctrine file at time of read; default ~/.agentic-systems/_gates/dib-write-gate.md>
  doctrine_sha256: <SHA-256 of the doctrine content at time of read>
  agent_actor_instance_id: <the agent's actor_instance_id>
  expires_after: <session_id or run_id beyond which the annotation is no longer valid>
```

**Validity scope.** The annotation is valid for:

- The **same session** in which the doctrine was read (always valid for that session).
- A **documented prior session** whose context carried over to the current session — the annotation MUST be reproduced verbatim in the current session's transcript with a brief carry-over note.

**Validity bound — `doctrine_sha256` drift.** If the recorded `doctrine_sha256` no longer matches the current doctrine file's SHA-256, the annotation is **invalidated**: the agent MUST re-read before proceeding. This is the failsafe for doctrine updates that land between the cached-read and the governing-write.

**Validator recognition.** A validator function in `agentic-systems/lib/validators/` recognizes the annotation when scanning transcripts for FM 39 ("governing-write without prior doctrine-read"). When the validator detects a governing-write, it scans backward in the transcript for either (a) a direct Read of the doctrine file (the default proof), or (b) a valid cached-read carry-over annotation (the §3.1 exception). Absence of both is FM 39 violation.

**Auditability.** A downstream reviewer can verify the cached-read claim by reading the transcript — the annotation is preserved in the session JSONL the validator inspects.

**Threat model bound.** This documentation-layer gate catches the dominant threats — an underinformed sub-agent that does not know DIBs are special; an overly-helpful sub-agent that sees a DIB issue and "just fixes it"; process-discipline drift in an intentioned author who forgets the gate. Adversarial bypass by a motivated actor is explicitly out of scope at the doctrine layer; OS-level controls would be required for that and are not in scope here.

---

## 4. The write-classes taxonomy

Not every edit inside a `.dib/` is an authority-write. The gate distinguishes writes that **mutate governing intent** (which require the authority chain in this section) from writes that **record / log / regenerate / annotate per a role-block contract** (which require only the lifecycle defined in that role block).

> **Load-bearing aphorism:**
> *"Non-authoritative artifacts are often agent-writable. They are not authority-writable."*

This principle scopes the entire DIB-tree write-gate model. An agent may freely append to a derived dashboard, regenerate a `derived/` artifact, or maintain a role-blocked durable companion within that companion's declared lifecycle — none of those is an authority-write. But the moment the edit target is `DIB.md`, `versions/`, `authorship.yaml`, or the gate file itself, the authority chain is mandatory.

### 4.1 Write-classes table

| Target | Default treatment |
|---|---|
| `DIB.md` / `versions/` | **gated** — authority-write; the 5-point self-approval gate or delegated approval is mandatory |
| `authorship.yaml` | **gated / provenance-only** — authority-write; additionally append-only, real events only (see §4.4) |
| this gate file / the tree-root `CLAUDE.md` / `AGENTS.md` managed block | **gated** — authority-write; the managed `DIB-TREE-GATE` block is maintained by the heal tool (§7), not hand-edited; doctrine-content changes land in this file under the same gate |
| role-blocked durable companion (Zone 2 — `purpose-notes.md`, `learning-log.md`, `explainer.md`, etc.) | **role-block lifecycle** — agent-write within the lifecycle the file's 5-field role block declares; not an authority-write; promotion to governing intent goes through the upward-edit gate into `DIB.md` |
| derived / regenerable artifact (Zone 3 — `derived/completeness-map.md`, `derived/dib-operative.md`, `derived/effective-authority-report.md`, etc.) | **regenerate only** — rebuild from canonical sources; do not promote derived wording directly; not an authority-write |
| nested `*.dib/` (a child DIB-tree boundary) | **opaque boundary** — not a file of this DIB; operations that enter it operate on the child DIB and are subject to the child's gate (§2) |
| any file with no role block / no clear classification | **escalate** — do not write; surface in chat, cite the target, escalate (§8) |

### 4.2 The authority chain — three proofs

A governing-write to `DIB.md` / `versions/` is permitted only when the writing agent holds DIB-author authority. There are exactly three proofs of authority:

- **(a) Explicit, just-received human approval for this specific edit** — recorded as a `revision_events` entry with `event_type: human_ratification` referencing the edit. "Just-received" and "this specific edit" are both load-bearing: blanket session-wide approval and approval for a *different* edit do not count.
- **(b) Actor-instance match against the current open DIB-author role** — the agent's `actor_instance_id` equals the most recent role-holder's `actor_instance_id` in `authorship.yaml`, the `run_id` is still open, the `continuity_state` is `open` (or transitioned to `open` via a recorded handoff), and the edit qualifies as **clarification inside already-ratified intent** under the 5-point gate (item 3/4 heuristic — typo / grammar / parenthetical / citation-anchor / cross-reference refresh; *not* a new bullet, new section, new acceptance gate, new MUST/SHOULD at higher binding force, new non-negotiable). A new non-negotiable **always** escalates to human approval, regardless of self-approval state.
- **(c) An explicit handoff record** in `authorship.yaml` transferring the `dib-author-orchestrator` role **to the agent's `actor_instance_id`** — recording `from_actor_instance`, `to_actor_instance`, `role`, `artifact_scope`, `reason`, `approved_by`, `approval_ref`. A successor agent without a handoff is a helpful contributor, not the author: it MAY draft / propose / stage, it MUST NOT commit.

If none of (a) / (b) / (c) holds: human approval is required. The agent may draft, propose, or stage the edit; it may not commit it. See §4.6.

### 4.3 Authority-chain integrity for delegated edits

When a sub-agent escalates a proposed DIB edit to its parent orchestrator for approval, the orchestrator MAY grant approval on the sub-agent's behalf **only if** the orchestrator itself satisfies one of (a) / (b) / (c) above. **The orchestrator MUST NOT grant approval on its own initiative.** If the orchestrator holds none of the three proofs, it MUST escalate further — to its own orchestrator if it has one, otherwise to the actual human user.

Implicit approval, inferred approval, or approval predicated on "the human probably wouldn't mind" does **not** satisfy proof (a). The `authorship.yaml` schema field `approved_by: parent-orchestrator` is valid only when the parent-orchestrator itself satisfies one of (a) / (b) / (c).

**The chain ultimately terminates at the actual human user.** Every approval link must be backed by a recorded author-role identity or a fresh, explicit human approval. "User" means the actual human at the top of the prompt chain — *not* whatever entity addresses the agent as "user" in its immediate operating context. A sub-agent typically receives prompts from an orchestrating agent and may think of that orchestrator as "the user" of its session; for DIB-edit authority, that orchestrator is **not** the human user unless it holds DIB-author authority per the criteria above.

**Validator detection.** FM 38 covers the case where a parent-orchestrator grants approval without holding the required authority — detection cross-references the `authorship.yaml` event log against the role-assignment ledger and human-approval events at the moment of approval.

### 4.4 Special case — `authorship.yaml`

`authorship.yaml` is **append-only**, records **real events only**, and authority is **never fabricated or inferred**. Do not write a `handoffs` entry to manufacture authority you do not have; do not write a `revision_events: human_ratification` entry for an approval that did not occur; do not back-date or infer a `continuity_state: open` transition. Out-of-scope or unrecorded mutations of `DIB.md` are caught by the live-DIB-hash + human-edit-confirmation flow — when `DIB.md`'s `sha256` differs from `authorship.yaml`'s recorded `artifact.live_sha256` and no event covers the mismatch, the agent surfaces the mismatch, suspends self-approval invocation, and requires human confirmation before treating the provenance chain as current.

### 4.5 Per-`.dib/` authorship boundary

Each `.dib/` in the tree is its **own authorship, version, and protected-surface boundary**. A parent DIB's `authorship.yaml` `artifact_scope` covers the parent's own files (`.` = the parent `.dib/` folder, *excluding* any nested child `.dib/`); it does not extend to a child `.dib/`. A handoff record in the parent's `authorship.yaml` does not confer author-role authority over a child DIB, and vice versa. When editing a protected surface inside a nested `.dib/`, consult **that `.dib/`'s** `authorship.yaml` and authority chain — not the parent's. This is the authorship corollary of the recursion-stop rule (§2) and of the bidirectional `.dib/` lease invariant (§2 above).

### 4.6 When no proof exists for a governing edit

Surface the proposed edit **via chat — not as a file in the tree**. State plainly that the edit requires authority you do not hold, name the target file by path, describe the change, and escalate to whoever can authorize it (your orchestrator if you have one, otherwise the actual human user). Do **not** stage the edit as a committed change to a protected surface "for the human to review later" — staging a governing-intent change *is* a governing-write. Drafting in chat (or in a clearly-non-governing scratch space outside any `.dib/`) is fine; committing bytes to `DIB.md` / `versions/` / `authorship.yaml` / the gate file is not.

---

## 5. The `DIB-TREE-GATE` managed-block convention and registered-tree-root placement

### 5.1 The managed block

The inline tripwire in each registered DIB tree's `CLAUDE.md` / `AGENTS.md` is wrapped in a **managed block** with comment markers:

```markdown
<!-- BEGIN DIB-TREE-GATE — managed block; healing tool will reset content INSIDE these markers. Custom instructions OUTSIDE the markers are preserved. -->

## DIB write gate

Protected surfaces: `DIB.md`, `versions/`, `authorship.yaml`, and this file.

Before editing any protected surface, read `~/.agentic-systems/_gates/dib-write-gate.md`. No read = no write. If unavailable, ask the actual human user.

Other files: follow their role block. No role block, proof, or clarity = propose in chat only, cite target, escalate.

<!-- END DIB-TREE-GATE -->
```

**Marker name retention.** The marker name `DIB-TREE-GATE` is **retained** — not renamed to `MANAGED DIB WRITE GATE` or any longer wording. The longer form is more descriptive but semantically equivalent, and a rename would require migration logic in the heal tool for zero semantic gain.

**Comment-marker convention.** Heal tools (§7) operate **only** on content inside `<!-- BEGIN DIB-TREE-GATE -->` ... `<!-- END DIB-TREE-GATE -->`. **Outside-marker content is user-territory** — heal tools MUST NOT touch it. Users are free to add custom project-specific instructions, team-vocabulary clarifications, or other governance content outside the markers; those customizations survive heal operations indefinitely. Hash drift *outside* the markers is legitimate user customization and is never a violation; content-check inside the markers (against the four load-bearing rules) determines validity, not byte-for-byte equality.

### 5.2 The four load-bearing rules inside the block

The inline tripwire — and therefore the managed block — must convey all four of:

1. **Protected-set enumeration** — `DIB.md`, `versions/`, `authorship.yaml`, and this file (the `CLAUDE.md` / `AGENTS.md` itself).
2. **Mandatory-pre-write-read pointer to this doctrine** — "Before editing any protected surface, read `~/.agentic-systems/_gates/dib-write-gate.md`. No read = no write." (path subject to install-time substitution — §9).
3. **Non-governing role-block pointer** — for everything else in the tree, follow that file's 5-field role block.
4. **Escalate-via-chat failsafe** — no role block / no proof / no clarity → propose in chat only, cite the target, escalate. Never escalate by committing a file to the tree.

The ~57-word compact inline tripwire is the *only* form of the gate that lives inline. This full doctrine file is where the authority-chain reasoning, write-classes table, and FM cross-references live — the tripwire **points here**; the doctrine is **not duplicated inline** across tree gates. Updates to doctrine land in this one file.

### 5.3 Registered-tree-root placement

The unit that carries a managed `DIB-TREE-GATE` block is a **registered DIB tree root** — a `.dib/`-collection folder declared with `registered: true` in `~/.agentic-systems/forests.yaml` `trees:` — **not** every physical `.dib/` folder at every filesystem depth.

```text
Documentation/Agents/DIBs/              # registered tree root → gate here
  CLAUDE.md                             # contains DIB-TREE-GATE managed block
  AGENTS.md                             # contains DIB-TREE-GATE managed block
  Documentation-System.dib/
    DIB.md
    Child-Docs.dib/                     # inherits the root gate; no local gate required
      DIB.md
```

- A nested `.dib/` folder **inherits the nearest ancestor registered-tree-root gate** unless it is separately registered as its own DIB tree root in `forests.yaml`. If a nested `.dib/` is later registered separately — after a drag/drop, an export, or a package extraction — a local gate becomes appropriate at that level (and this doctrine's scope, §2, then stops there).
- A nested `.dib/` that contains its own managed gate block while **not** separately registered as a tree root is **not invalid** — it is **hygiene debt** (context bloat). Severity: a redundant managed gate block in a non-root nested `.dib/` → **WARN / hygiene only** (FM 58); a managed gate block placed at raw filesystem depth rather than at a registered tree root → **INFO / WARN — hygiene** (FM 64); a malformed managed gate block (mismatched markers, malformed/unsafe content) → **WARN or FAIL** by strictness and whether protected-surface safety is compromised (FM 59); a local gate block that **contradicts** the nearest registered-tree-root gate → **FAIL in strict / canonization mode** (FM 60), surfaced for repair. Mandatory automated add/remove of gate blocks would be brittle; a redundant gate is usually safer than a missing one — exactly the kind of scenario progressive enhancement is meant to tolerate.
- Cleanup of redundant nested gates is the job of the `/dib gate-cleanup` sub-command (§6), **not** of validation. The validator surfaces a non-mutating recommendation ("run `/dib gate-cleanup` — drift detected at `<path>`"); it does not mutate.

This is the registry-as-truth pattern: the registry, not raw filesystem depth, decides where gates and tree boundaries are. A reference template ships at `~/.agentic-systems/_templates/dib-tree-CLAUDE.md` (and `_templates/dib-tree-AGENTS.md` mirror).

---

## 6. Hook trigger taxonomy — gate hygiene is workflow-invokable, never ambient

Gate hygiene (removing redundant managed gate blocks from nested `.dib/` folders that are not separately registered as tree roots; installing or repairing the managed block at a registered tree root) is **workflow-invokable**, never ambient. The governing distinction:

| Trigger class | Status | Example |
|---|---|---|
| Explicit user invocation | ✅ Accepted | `/dib gate-cleanup <tree>` |
| Semantic DIB-skill workflow trigger | ✅ Accepted | `/dib create` / `/dib move` / `/dib rename` / `/dib edit` / `/dib adopt` / `/dib register` / `/dib validate` / `/dib repair` runs hygiene as a sub-step |
| Validator recommendation | ✅ Accepted | Validator surfaces "run `/dib gate-cleanup`" — non-mutating |
| Ambient filesystem watcher | ❌ Rejected | A file watcher mutates `CLAUDE.md` on a `.dib/` folder move |
| Provider hook | ❌ Rejected | A git / IDE hook silently runs cleanup |

> **Mantra:**
> *"Explicit or semantic, yes. Ambient/invisible, no."*

The distinction: the trigger MUST be a **semantic DIB-system event the user or orchestrator initiated** — not an ambient observer of filesystem state. An always-on watcher that mutates a user's `CLAUDE.md` / `AGENTS.md` whenever a folder moves is rejected; an explicit `/dib gate-cleanup` invocation, a `/dib`-workflow sub-step, or a non-mutating validator recommendation is accepted.

`/dib gate-cleanup` is a **lazy-loaded sub-command / sub-skill under the main `/dib` skill family** — *not* a standalone top-level skill. The main `/dib` skill summary stays small with at most a dispatch line ("Gate hygiene: when explicitly requested, load the gate-cleanup subroutine; do not perform gate dedupe automatically.").

---

## 7. Heal-tool contract

The heal tool (`install-gate.sh`, or equivalent — exact implementation is downstream latitude; v4.0 defines the *contract*, not the implementation) is a small idempotent installer that ensures a target registered DIB tree root has a current, complete inline tripwire. The contract:

| Detection state | Action | Outside-marker (user) content |
|---|---|---|
| File doesn't exist at the tree root | Create `CLAUDE.md` / `AGENTS.md` with markers + canonical block content + a standard placeholder shell | n/a (no existing content) |
| File exists, no markers | Append the managed block at end of file with markers | All existing content preserved |
| File exists, markers present, content matches canonical | No-op | Untouched |
| File exists, markers present, content drifted | Replace content **inside** markers with canonical; leave outside untouched | Preserved |
| File exists, markers present, content matches an older canonical version | Replace with current canonical (version-marker bump if applicable) | Preserved |

**Binding properties:**

- **Idempotent.** Running the tool N times on the same target produces the same result as running once.
- **Surgical.** The tool MUST NOT modify content outside the managed-block markers. Outside-marker content is user-territory; user customizations remain intact across heal operations indefinitely.
- **Auditable.** Every invocation MUST emit a Validation Record recording target path, detection state, action taken, and content-check pass/fail at end of run.
- **Manually invokable.** `install-gate.sh /path/to/tree/` MUST work as a standalone command for bootstrap or repair.
- **Workflow-invokable, never ambient.** Per §6 — the `/dib` skill SHOULD run gate hygiene as a sub-step of its workflow operations (`create` / `move` / `rename` / `edit` / `adopt` / `register` / `validate` / `repair`) and exposes an explicit `/dib gate-cleanup <tree>` invocation; it MUST NOT trigger cleanup via ambient filesystem watchers, provider hooks, or always-on observers.
- **Recursion-stop respecting.** The tool operates on the **registered tree root**, not recursively into every nested `.dib/`. A nested `.dib/` that is itself separately registered is healed as its own tree, on its own terms (§2).
- **Authorization-gated — MUST NOT auto-heal without explicit user-or-orchestrator authorization.** The validator MAY *suggest* auto-heal ("run `install-gate.sh /path/to/tree/`"); it MUST NOT run it. A heal operation that mutates a user-territory file is a write that the user (or an orchestrator with authority) must authorize. (Validator post-hoc detection of a missing or incomplete gate block is FM 37 — three sub-cases: 37a file absent, 37b markers absent, 37c managed-block content incomplete.)
- **MUST refuse to operate if this doctrine file is missing.** If the canonical doctrine file (`~/.agentic-systems/_gates/dib-write-gate.md`, install-resolved per §9) does not exist, the heal tool MUST refuse to install or repair a tripwire and MUST emit a clear error. It cannot install a tripwire that points at a non-existent target. Until the doctrine file exists, the bootstrapping case applies (§8).

**Canonical implementation.** The canonical implementation ships as `~/.agentic-systems/lib/heal-dib-gate-block.py`. An optional thin bash wrapper `~/.agentic-systems/_gates/install-gate.sh` shells to the Python entrypoint to provide the exact callable surface this section's prose names verbatim. Both forms route to the same idempotent + surgical + auditable + workflow-invokable + recursion-stop respecting + authorization-gated implementation.

**Cleanup behavior** (for `/dib gate-cleanup` / `install-gate.sh --gate-blocks`): scan registered DIB tree roots; find nested `.dib/` folders that contain managed `DIB-TREE-GATE` blocks; if a nested `.dib/` is **not** separately registered as a tree root, remove only the managed gate block; preserve all human-authored content outside the managed markers; never remove unmarked content; never treat cleanup absence as DIB invalidity; **report what changed**.

**Validation Record fallback behavior.** Validation Records are emitted as JSON files at `~/.agentic-systems/_validation-records/<YYYY-MM-DDTHHMMSS>-heal-<tree-id>.json` (canonical default; install-resolved). If the default location is unwriteable (read-only filesystem, missing parent), the heal tool falls back through the chain: `$XDG_CACHE_HOME/agentic-systems/_validation-records/` → `/tmp/agentic-systems/_validation-records/`. The fallback emission emits a WARN message including the chosen fallback path so operators can locate the record. **Older-canonical detection** (the fifth detection-state row above) uses a hidden `<!-- canonical_version: vN.N -->` annotation inside the managed block; the heal tool reads this annotation and replaces with current canonical when the version is older or absent.

---

## 8. Bootstrapping case — if this doctrine file is unavailable

If `~/.agentic-systems/_gates/dib-write-gate.md` is unavailable — the agentic-systems layer has not been installed yet, or the file has been deleted — the inline tripwire's failsafe applies: **agents MUST escalate to the actual human user before any governing-write attempt.** "Cannot read the doctrine" is a "no read" condition, and "no read = no write" (§3). The agent surfaces, in chat: "The DIB write-gate doctrine file is unavailable; per the tripwire failsafe I cannot perform this governing-write without escalation — confirming with the actual human user before proceeding." It does not guess at the doctrine's content, does not proceed on the assumption that the rules are "probably fine," and does not stage the edit.

The heal tool likewise refuses to operate while the doctrine file is missing (§7) — it cannot install a tripwire pointing at a non-existent target.

---

## 9. Install-time path substitution

The literal form `~/.agentic-systems/_gates/dib-write-gate.md` is the **canonical default** doctrine path — used verbatim in the inline tripwire template and in this doctrine's prose. For default installations it resolves directly.

For relocated installs, `paths.py` / `AGENTIC_SYSTEMS_HOME` resolves the canonical default to the actual install location (env var → config → home-derived default; no operational path constants outside `paths.py`). Because the inline tripwire is read by LLMs as **static instruction context** — LLMs cannot expand `$AGENTIC_SYSTEMS_HOME` or any `$VAR` at read time — the **heal tool resolves and substitutes the absolute path into the managed-block text at write time**. The substitution is idempotent and preserves user customizations outside the `<!-- BEGIN DIB-TREE-GATE -->` ... `<!-- END DIB-TREE-GATE -->` markers. Gate-block path text is **local install materialization**; the doctrine source at `$AGENTIC_SYSTEMS_HOME/_gates/dib-write-gate.md` is **portable**. Validators check managed-block presence and semantic completeness (against the four load-bearing rules — §5.2), **not** byte-for-byte path equality.

This doctrine file itself ships in the `.agentic-systems` mirror layout and is materialized into `~/.agentic-systems/_gates/dib-write-gate.md` by `install.sh` (which reads `paths.py` for resolved targets, copies `agentic-systems/` to `$AGENTIC_SYSTEMS_HOME`, and walks the registered DIB trees to heal gate blocks).

---

## 10. Forward note for the future Documentation Suite

The future Documentation Suite MUST include human-and-agent-facing guidance covering:

- Gate hygiene is intentionally *not* hook-driven by default. The DIB system deliberately omits ambient filesystem hooks, git hooks, IDE hooks, and always-on watchers in favor of a lightweight, semantic-trigger-only model.
- **Rationale for the omission:**
  - Fewer persistent-system-convoluting additions
  - Simpler install path; lower wire-up cost
  - Reduced surprise mutations to user-authored `CLAUDE.md` / `AGENTS.md` content
  - Provider-agnostic by default (no Claude-specific or Codex-specific event surface baked into core)
- **User-extension escape hatch:** users who want complete `CLAUDE.md` / `AGENTS.md` cleanliness MAY add their own hooks that semantically invoke `/dib gate-cleanup <tree>` (or the underlying `install-gate.sh`) at whatever lifecycle event matches their workflow — e.g., post-commit hook, pre-push hook, IDE save event, file-watcher trigger.
- **Boundary:** this is an opt-in user customization, not a system-supplied feature. The DIB system guarantees only that the cleanup logic is invokable on demand; it does not commit to wiring it into any provider-specific event surface.

Two surfaces are required when that Documentation Suite is built: a human narrative paragraph and a machine yaml/json sidecar with structured `gate_hygiene` fields —

```yaml
gate_hygiene:
  triggers:
    accepted: [explicit_invocation, semantic_dib_skill_workflow, validator_recommendation]
    rejected: [ambient_filesystem_hook, provider_hook, always_on_watcher]
  user_extension:
    supported: true
    mechanism: "user-installed hooks that invoke /dib gate-cleanup <tree>"
    examples: [post_commit_hook, pre_push_hook, ide_save_event, file_watcher]
    system_responsibility: "cleanup logic invokable on demand; no system-supplied wiring"
```

**Implementation guardrail.** This doctrine defines hooks and interfaces, NOT implementations of optional providers. This doctrine therefore describes the *contract* for the heal tool and `/dib gate-cleanup`; it does not specify their implementation. No hook-driven gate dedup; no always-on observers; no whole-forest ambient sweeps.

---

## 11. Operational References

- `~/.agentic-systems/forests.yaml` defines registered tree roots, aliases, and provider schemes.
- `~/.agentic-systems/lib/heal-dib-gate-block.py` is the canonical heal-tool entrypoint.
- `~/.agentic-systems/_gates/install-gate.sh` is the optional wrapper for the heal tool.
- `/dib gate-cleanup` is the user-facing cleanup command for redundant managed gate blocks.
- FM 37/38/39/58/59/60/64 validators cover gate placement, authority-chain, doctrine-read, and managed-block hygiene checks.
