# `/dib` Lifecycle Op Contracts — Detailed Per-Op Reference

> **When this file loads.** When an implementer needs precise op semantics beyond the at-a-glance table in `SKILL.md`. Load on demand — main context bloat is a concern.

> **Authoritative behavior.** Managed gate hygiene, independent `.dib/` boundaries, recursion-stop, drag/drop validity, `dib_schema: dib.v1`, FM 37/38/39/56/58/59/60/64, and Validation Record emission.

> **The general contract.** Each of the eight lifecycle ops MUST: (a) run a gate-hygiene sub-step as part of its execution; (b) report what the sub-step did (it is never silent); (c) honor the hook-trigger taxonomy verbatim — *"Explicit or semantic, yes. Ambient/invisible, no."*; (d) respect the bidirectional `.dib/` lease invariant at any boundary. The op's *broader* semantics (filesystem ops, registry writes, etc.) beyond gate-hygiene are documented per op below; where this doc says "the op", read it as "whichever tool surface ultimately owns the op". Deeper non-gate logic (e.g., the `authorship.yaml` append-only writer) is `manual://`-deferred.

---

## `create`

**Purpose.** Make a new `.dib/` folder, either as a nested member of an existing registered tree OR as a new registered tree root.

**Gate-hygiene sub-step.** Distinguish two cases:

1. **Nested-inside-existing-registered-tree:** the new `.dib/` *inherits* the nearest ancestor registered-tree-root gate. **MUST NOT add a redundant local gate block** (would be FM 58 hygiene debt at creation time).

2. **New-registered-tree-root** (the new `.dib/` IS or WILL be registered with `registered: true` in `forests.yaml` `trees:`): **MUST ensure the tree root carries a correct, complete `DIB-TREE-GATE` block** — delegate to the heal tool at `~/.agentic-systems/lib/heal-dib-gate-block.py`. The heal tool is idempotent + surgical + auditable.

**`dib_schema: dib.v1` set.** When `/dib create` makes a folderized DIB, **MUST set `dib_schema: dib.v1`** in the frontmatter envelope. This is unconditional for folderized creates: tool-created folderized DIBs MUST include it. The 4-mode fallback governs validation of existing DIBs, not creation of new ones.

**Other deliverables.** Folderize per existing DIB structure (`DIB.md` + `versions/` + `authorship.yaml`); seed the frontmatter envelope; populate the required `DIB.md` header lines. After the final created `DIB.md` content exists, run the sanctioned snapshot writer so `Version: v001` and `versions/v001.md` match exactly as a complete immutable snapshot.

**Reports.** Per the general contract, MUST report what was created + what gate-hygiene action was taken + what `dib_schema` value was written + what version snapshot was written.

## `move`

**Purpose.** Move a `.dib/` folder to a new filesystem location.

**Gate-hygiene sub-step.**

1. Filesystem move the `.dib/` folder.
2. Recompute the moved DIB's *implicit-parent* (T1) effective-authority context. A move MAY change effective authority context — this is INFO/WARN per FM 56, **NOT FAIL**. The core DIB system must still work when a user drags a `.dib/` folder manually in a file browser; `/dib move`'s extra behavior is convenience layered on top, never a precondition for validity.
3. Update `forests.yaml` registration if the move changes a registered-tree-root's location (the `trees:` entry's `root:` field).
4. Update derived registries / indexes / overlays / validation caches that heal around the new location.
5. Run gate-hygiene cleanup on the affected source AND destination trees — a moved `.dib/` may now be redundant under a different root (FM 58), or a previously redundant block may now be at a registered root (no longer FM 58), etc.

**Reports.** What moved + what was cleaned + whether an alignment/staleness review was triggered.

**MUST NOT.** Rewrite `DIB.md`. Version-bump the moved DIB. (A move triggers an effective-authority recompute INFO/WARN; not a content edit.)

## `rename`

**Purpose.** Rename a `.dib/` folder. **Folder name carries DIB identity** (the `DIB ID` is not a header line).

**Gate-hygiene sub-step.**

1. Rename the folder.
2. Update `forests.yaml` `trees:` and `aliases:` entries that reference the old name (a registered-tree-root rename is a registry-touching event).
3. Update derived registries/indexes.
4. Run gate-hygiene cleanup on the affected tree.

**Reports.** What was renamed + what was cleaned + whether registry/alias updates were required.

**MUST NOT.** Rewrite `DIB.md` content (the folder name, not a header line, carries identity). Version-bump.

---

## `edit`

**Purpose.** Make an authored edit to a governing surface (`DIB.md`, `versions/`, `authorship.yaml`, or the tree's `CLAUDE.md`/`AGENTS.md`).

**The "no read = no write" doctrine-read precondition.** Before committing any byte to a governing surface, the operation MUST have loaded `~/.agentic-systems/_gates/dib-write-gate.md` into context within the same session (or carry an explicit cached-read carry-over annotation). This is the documentation-layer primary-enforcement surface for DIB edits.

**Detection.** The validator detects "no read = no write" violations by tool-call-sequence inspection of the agent transcript (FM 39). The cached-read carry-over annotation is recognized by the same validator.

**The authority chain — three proofs.** A governing-write to `DIB.md` / `versions/` is permitted only when the writing agent holds DIB-author authority. There are exactly three proofs:

- **(a)** Explicit, just-received human approval for *this specific edit* — recorded as `revision_events: human_ratification` referencing the edit. "Just-received" and "this specific edit" are both load-bearing.
- **(b)** Actor-instance match against the current open DIB-author role — the agent's `actor_instance_id` equals the most recent role-holder's, the `run_id` is still open, the `continuity_state` is `open` (or transitioned to `open` via a recorded handoff), AND the edit qualifies as clarification inside already-ratified intent under the 5-point gate (typo / grammar / parenthetical / citation refresh / cross-reference refresh; **NOT** a new bullet, new section, new acceptance gate, new MUST/SHOULD at higher binding force, new non-negotiable). A new non-negotiable always escalates to human approval, regardless of self-approval state.
- **(c)** Explicit handoff record in `authorship.yaml` transferring the `dib-author-orchestrator` role **to the agent's `actor_instance_id`** — recording `from_actor_instance` / `to_actor_instance` / `role` / `artifact_scope` / `reason` / `approved_by` / `approval_ref`. A successor agent without a handoff to its specific `actor_instance_id` is a helpful contributor, not the author: it MAY draft / propose / stage, it MUST NOT commit.

**Limitation.** `/dib edit` ships the doctrine-read preflight + three-proofs check (using `authorship.yaml` as **read-only** source). The `authorship.yaml` append-only event-log writer is **deferred** (manual://). With no writer: proof-(c) requires pre-existing handoff records (manually authored or from external tool); proof-(b) actor-instance match remains the natural self-author path; proof-(a) just-received human approval also works. **Document this in `/dib edit`'s in-skill help so users know how to satisfy the authority gate.**

**Immutable version-snapshot sub-step.** `/dib edit` and any `/dib` op that mutates `DIB.md` MUST use the sanctioned snapshot writer for `versions/` (a gate-protected surface). Before mutating `DIB.md`, ensure the current `Version:` line already has an exact `versions/vNNN.md` snapshot; if missing, write that current full snapshot first or refuse before edit. Then apply intent edits, bump `Version:` to the next monotonic zero-padded value, update "What changed in this update", save `DIB.md`, and copy the complete resulting file to `versions/vNNN.md`. Never write deltas. Never overwrite an existing snapshot. A collision is an error.

**Authority-chain integrity for delegated edits.** Parent-orchestrators MAY grant approval on a sub-agent's behalf ONLY if the parent itself satisfies (a)/(b)/(c). Parent-orchestrator-on-own-initiative is **FORBIDDEN**. "User" means the actual human user at the top of the prompt chain — NOT whatever entity addresses the agent as "user" in its immediate operating context. FM 38 covers this.

**Gate-hygiene sub-step.** After the edit, re-check the tree-root gate is still correct/complete (an edit to `CLAUDE.md`/`AGENTS.md` could have damaged the managed block — FM 37c / FM 59). **Surface drift; do NOT auto-heal a damaged block without authorization.**

## `adopt`

**Purpose.** Bring a *foreign* `.dib/` (one that arrived via drag/drop, export, package extraction, or import from another system) under a registered DIB tree.

**Gate-hygiene sub-step.**

1. Determine adoption outcome:
   - The adopted `.dib/` becomes its own **new registered tree root** → ensure it carries a correct gate (heal-tool delegation).
   - The adopted `.dib/` becomes a **nested non-root member** under the adopting tree → **remove** any gate block it brought with it (FM 58 — it now inherits the adopting tree's root gate).
2. Reconcile any contradictory local gate to the adopting tree's gate. If cannot be safely auto-reconciled, **surface the contradiction for repair** (FM 60). Do NOT silently rewrite a contradiction.
3. Preserve all outside-marker content the foreign `.dib/` carried (user-territory).

**Independent boundaries preserved.** The adopted `.dib/` retains its own `versions/`, `authorship.yaml`, role blocks, and version line. **Adoption changes effective authority context, not internal identity.** A parent-side adopt op does NOT cross into the adopted `.dib/`'s protected surfaces; the bidirectional `.dib/` lease invariant applies.

**Reports.** The adoption + the gate reconciliation outcome.

## `register`

**Purpose.** Make a `.dib/`-collection folder a *registered DIB tree root*.

**Gate-hygiene sub-step.**

0. **Pre-registration FM 68 consult (alias-vs-tree-root namespace check).** Before writing the new `trees:` entry, consult `check_fm_68(tree_root, mode, forests_data)` from `~/.agentic-systems/lib/validators` against the *intended-post-registration* `forests_data` snapshot (existing forests.yaml + the proposed new entry). If FM 68 fires with severity WARN (non-strict) or FAIL_HARD (strict / canonization), the registration MUST be refused or escalated to the user for explicit override:
   - The intended tree name collides with an existing `@<scope>/` alias name, OR
   - An existing tree name collides with the intended `aliases:` entry (if step 2 is also adding an alias).
   The check is pre-mutation: no `forests.yaml` write occurs if FM 68 fires. The user/orchestrator must either pick a different name, remove the colliding alias/tree, or explicitly accept the collision (only via human-approval override at the constitutional-event tier). Alias namespaces MUST NOT name an existing tree root in forests.yaml `trees:`.
1. Write (or update) the `trees:` entry in `~/.agentic-systems/forests.yaml`:
   ```yaml
   trees:
     <name>:
       root: <canonical-path-or-alias>
       registered: true
   ```
   The `registered: true` flag drives gate placement. The tree name MUST be lowercase + hyphen-separated + unique within the registry.
2. Add an `aliases:` entry if the registration introduces a new short-form prefix (e.g., `@my-project/...`). Same FM 68 pre-consult applies if step 2's alias name would collide with any existing or to-be-added tree name.
3. Install the tree-root `DIB-TREE-GATE` gate via the heal tool (`~/.agentic-systems/lib/heal-dib-gate-block.py`).
4. Run gate-hygiene cleanup on the newly-registered tree:
   - A previously-redundant nested gate at this exact path is now correctly placed (no longer FM 58).
   - Nested gates *under* the new root that were previously inherited from a higher root may now be redundant relative to this new closer root (new FM 58 findings possible).

**Constitutional event check.** Modifying `authority_cascade:` precedence ordering is a **constitutional event**, requiring just-in-time human approval. `/dib register` MUST **loudly surface** that requirement if the registration also changes precedence direction. A pure `trees:` addition without a precedence change does not itself require constitutional approval but still mutates `~/.agentic-systems/`, which is subject to the per-edit just-in-time human-approval gate.

**Atomicity contract (NON-transactional).** Steps 1-3 are NOT executed transactionally — `forests.yaml` write + heal-tool invocation can succeed/fail independently. Failure modes:

- **`forests.yaml` write succeeds, heal-tool fails** → registry has the entry but the tree root lacks the canonical gate; subsequent `/dib validate <tree>` will surface FM 37; user/orchestrator can retry the heal step via `/dib repair <tree> --apply` without re-registering.
- **`forests.yaml` write fails** (file lock contention, disk full, schema rejection) → no registry mutation; op reports the write failure with the resolver error; no orphan gate block on disk.
- **Step 4 (cleanup) failures are non-blocking** — the registration + heal succeeded; cleanup findings are reported but the tree is valid. The user/orchestrator can re-run `/dib gate-cleanup <tree>` standalone to retry.

**No automatic rollback.** If atomic semantics are required (e.g., in CI/CD contexts), wrap the invocation in a higher-level transaction with explicit pre-condition snapshot + post-failure cleanup. The op itself is best-effort + idempotent — re-invoking `/dib register <same-tree>` after a partial failure converges to the correct state without duplicating entries.

**Reports.** The registration + the gate install + what was cleaned + which steps succeeded/failed (so an external transaction layer can detect partial failure).

## `validate`

**Purpose.** Run the FM 37 / 58 / 59 / 60 / 64 checks **non-mutatingly** against a `.dib/` tree and recommend `/dib gate-cleanup` where drift is detected.

**Behavior contract.**

- **MUST NOT mutate any gate block.** This is a detection-only pass.
- Hash comparison is a fast-path cache only ("file unchanged since last verified hash → skip content-check"). Hash drift alone is **NOT** a violation — validity is determined by content-check against the four load-bearing rules inside the markers.
- The four load-bearing rules:
  1. Protected-set enumeration
  2. Mandatory-pre-write-read pointer to `~/.agentic-systems/_gates/dib-write-gate.md`
  3. Non-governing role-block pointer
  4. Escalate-via-chat failsafe
- Respect recursion-stop: the validate pass on a parent tree stops at any nested `.dib/` boundary, especially separately-registered ones.

**Recommendation surface.** When drift is detected, surface a non-mutating recommendation:

```
run /dib gate-cleanup <tree> — drift detected at <path>
```

This is the validator-recommendation channel — **non-mutating; just a recommendation.**

**Mode parameter.** `/dib validate` accepts `--strict` and `--canonization` flags to escalate WARN findings to FAIL per mode-dependent severities (e.g., FM 50 / 52 / 60 / 61 / 62 / 63 escalate under strict / canonization).

**Calls validators.** The validator implementations live at `~/.agentic-systems/lib/validators/` (Python package, in-process import). `/dib validate` is the Python shim caller that loops over the per-FM functions + aggregates findings.

**Calls the schema resolver.** For FM 61 (missing `dib_schema` by mode), `/dib validate` consults `dib_schema.resolve_schema_mode()` to determine the severity escalation per the 4-mode fallback.

## `repair`

**Purpose.** Heal a malformed/incomplete/missing/contradictory gate block **with explicit authorization**. The authorized-mutation counterpart to `validate`'s detect-only pass and `gate-cleanup`'s explicit-invocation surface.

**Behavior contract.**

1. **Confirm authorization** (the `--apply` flag or orchestrator-mediated context).
2. Delegate to the heal tool for tree-root gate install/complete (FM 37 sub-cases).
3. Repair malformed blocks to canonical content inside markers (FM 59).
4. Remove redundant non-root nested gate blocks (FM 58).
5. **For a contradictory local gate (FM 60), surface the contradiction and require an explicit human decision before overwriting** — a contradiction may encode intent the system cannot infer.
6. Preserve all outside-marker content (user-territory).
7. Emit a Validation Record + a human-readable repair report.

`/dib repair` is the alias landing zone for `/dib heal --gate-blocks <tree>` (the composable form).

## Common invariants across all eight ops

1. **Hook trigger taxonomy.** All ops are triggered by explicit user invocation OR explicit orchestrator invocation. Their gate-hygiene sub-steps count as "semantic DIB-skill workflow triggers". NO ambient observation; NO provider hooks.
2. **Recursion-stop — bidirectional `.dib/` lease invariant.** All ops respect the bidirectional `.dib/` lease invariant: *"Inheritance can flow across `.dib/` boundaries. Operational edit authority cannot leak across `.dib/` boundaries."* Parent-side ops stop at nested-child boundaries; child-side ops stop at enclosing-parent + sibling boundaries. Crossing the boundary in any direction requires entering the *target* DIB's own authority / authorship / gate / protected-surface context.
3. **Outside-marker preservation.** Any op that touches `CLAUDE.md` / `AGENTS.md` (directly or via heal-tool delegation) MUST preserve byte-for-byte content outside the `DIB-TREE-GATE` markers.
4. **Authorization-gating on mutation.** Detect-only is the default; mutation requires explicit authorization (`--apply` flag OR orchestrator-mediated context).
5. **Bootstrapping refusal.** If `~/.agentic-systems/_gates/dib-write-gate.md` is unavailable, the ops MUST escalate to the actual human user before any governing-write attempt. The doctrine file's existence is the precondition for `/dib edit`'s "no read = no write" enforcement; its absence blocks governing-writes via the same failsafe.
6. **forests.yaml integration.** All hygiene-relevant ops consult `forests.yaml` for tree-root resolution + alias context + recursion-stop boundaries. Absent `forests.yaml` → degenerate single-tree forest fallback.
7. **Reports are never silent.** Each op reports what it did. Detection findings emit hygiene reports; mutations emit Validation Records.
8. **Immutable snapshots for DIB.md mutations.** Any op that creates or mutates `DIB.md` MUST leave `DIB.md`'s `Version:` line matching the latest complete immutable `versions/vNNN.md` snapshot; snapshot files are zero-padded, monotonic, full-file copies, and never overwritten.

---

## Operational References

- **Doctrine** — `~/.agentic-systems/_gates/dib-write-gate.md` (the doctrine the no-read-no-write rule binds to).
- **Heal tool** — `~/.agentic-systems/lib/heal-dib-gate-block.py` (the FM 37 install/complete delegate).
- **Validators** — `~/.agentic-systems/lib/validators/` (in-process Python imports for FM 37/58/59/60/64/61 and related checks).
- **Schema enforcer** — `~/.agentic-systems/lib/dib_schema.py` (4-mode resolver consulted by `/dib create` + `/dib validate`).
- **forests.yaml schema** — registry schema all ops read/write.
- **Sibling reference (this skill)** — `references/gate-cleanup.md` (the lazy-loaded cleanup subroutine — FM 58 / 59 / 60 / 64 detection + FM 37 heal-tool delegation contract). Loaded on demand when a `/dib` op's gate-hygiene sub-step executes or when `/dib gate-cleanup <tree>` is invoked directly.
- **Edit-lease concept** — bidirectional `.dib/` lease invariant.
