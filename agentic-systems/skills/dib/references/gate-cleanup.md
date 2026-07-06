# `/dib gate-cleanup` — Lazy-loaded Subroutine

> **When this file loads.** Only when (a) `/dib gate-cleanup <tree>` is explicitly invoked, (b) `/dib heal --gate-blocks <tree>` is invoked (the composable alias form), OR (c) one of the eight `/dib` lifecycle ops (`create` / `move` / `rename` / `edit` / `adopt` / `register` / `validate` / `repair`) hits its gate-hygiene sub-step. Never loaded by default — main `SKILL.md` summary carries a single dispatch line.

> **Authoritative behavior.** Managed-block convention, registered-tree-root placement, marker convention, heal-tool contract, workflow-embedded hygiene, hook trigger taxonomy, recursion-stop, independent `.dib/` authorship boundaries, FM 37 / 58 / 59 / 60 / 64, and Validation Record emission.

---

## Invocation forms

```text
/dib gate-cleanup <tree>          # primary explicit invocation
/dib heal --gate-blocks <tree>    # alternative composable form
```

`<tree>` resolves to a registered DIB tree root — a `.dib/`-collection folder declared with `registered: true` in `~/.agentic-systems/forests.yaml` `trees:`. A bare path resolving to a registered tree root is accepted. A path to a non-registered nested `.dib/` is reported (it has no gate of its own to clean — its gate, if any, *is* the redundancy being detected; cleanup operates from the enclosing registered root). If the registry is absent, treat the local `.dib/` tree as a degenerate single-tree forest.

---

## What it detects and (with authorization) heals

Five failure modes are scanned per affected `.dib/` in the tree:

| FM | Condition | Default severity | Action class |
|---|---|---|---|
| 37 | Registered-tree-root gate missing/incomplete (37a file absent / 37b markers absent / 37c managed-block content incomplete) | WARN (or FAIL by mode) | **Delegate to heal tool** at `~/.agentic-systems/lib/heal-dib-gate-block.py`; install or complete canonical block. Authorization-gated. |
| 58 | Redundant managed gate block in a non-root nested `.dib/` (not separately registered as a tree root) | WARN / hygiene | Remove the managed block **only** (preserve everything outside markers). Authorization-gated. |
| 59 | Malformed managed gate block (mismatched/garbled markers, malformed or unsafe content) | WARN, or FAIL by strictness / protected-surface-safety | Repair to canonical block content **inside markers**. Authorization-gated. |
| 60 | Local nested gate block that *contradicts* the nearest registered-tree-root gate | FAIL in strict / canonization mode | **Flag for repair. Do NOT silently rewrite.** A contradiction may encode intent the system cannot infer; surface for explicit human decision. |
| 64 | Managed gate block placed at raw filesystem depth instead of a registered tree root | INFO / WARN — hygiene | Flag; treat as FM 58 if the depth-placed block is in a non-registered `.dib/`. Authorization-gated. |

---

## Authorization gate

By default, `gate-cleanup` runs in **detect-only mode** — it emits a hygiene report listing detected drift but does NOT mutate. To authorize repair:

- CLI users: pass `--apply` flag to enable mutation.
- Orchestrator-mediated: the orchestrator's invocation context implicitly authorizes repair.

A `gate-cleanup` invocation that mutates without authorization fails the FM 37 heal-recommendation contract.

---

## Mandatory preservation invariants

Across all detection states + actions:

1. **Outside-marker content is user-territory.** The cleanup MUST preserve byte-for-byte content outside `<!-- BEGIN DIB-TREE-GATE -->` / `<!-- END DIB-TREE-GATE -->` markers. Users add custom project-specific instructions, team-vocabulary clarifications, or other governance content outside the markers; those customizations survive heal/cleanup operations indefinitely.
2. **Unmarked content is never removed.** A `.dib/` that has no managed block at all is *not* a defect; the cleanup does not insert one unless the `.dib/` is a registered tree root (FM 37 delegation to heal-tool).
3. **Absence of cleanup is hygiene debt, not invalidity.** A `.dib/` tree never becomes invalid because cleanup wasn't run. FM 58/64 are WARN/INFO, not FAIL.
4. **No touching of `DIB.md` / `versions/` / `authorship.yaml`.** Gate-cleanup is not a governing-edit operation. Mutating a governing surface during cleanup bypasses the authority chain and fails the boundary contract.
5. **No marker rename.** The marker form `DIB-TREE-GATE` is retained. Variants like `MANAGED DIB WRITE GATE` are not honored.

---

## Recursion-stop rule

Cleanup operates on the **registered tree root**, not recursively into separately-registered nested DIB trees. Concretely:

- If a nested `.dib/` inside the tree is itself separately registered (a distinct `trees:` entry with `registered: true`), cleanup **stops at that boundary**. The child tree's gate is the child's, governed by its own gate doctrine instance. The bidirectional `.dib/` lease invariant applies: *"Inheritance can flow across `.dib/` boundaries. Operational edit authority cannot leak across `.dib/` boundaries."*
- Nested `.dib/` folders that are NOT separately registered are within scope — FM 58 applies to redundant managed blocks they may carry; FM 60 applies to contradictions with the parent's registered-tree-root gate.

---

## Detection-state state machine (per `.dib/` encountered)

For each `.dib/` folder in the registered tree (excluding separately-registered nested trees):

```
1. Read tree-root CLAUDE.md / AGENTS.md (the registered tree root's files):
   - File absent at registered root → FM 37a — delegate to heal-tool
   - Markers absent → FM 37b — delegate to heal-tool
   - Markers present, content drifted from canonical → FM 37c — delegate to heal-tool
   - Markers present, content matches canonical → no FM 37 finding

2. For each .dib/ folder in the tree (depth-first, respecting recursion-stop):
   - If .dib/ is the registered tree root: skip (handled in step 1)
   - If .dib/ is separately registered: skip (recursion-stop)
   - Else (nested non-root .dib/):
     a. Look for managed DIB-TREE-GATE block in CLAUDE.md / AGENTS.md / nested-trip files
     b. If no managed block: no finding (inheritance from ancestor root is correct)
     c. If managed block present:
        - Block well-formed + matches canonical: FM 58 (redundant nested) — recommend removal
        - Block malformed: FM 59 — recommend canonical repair (subject to safety mode)
        - Block contradicts nearest registered-root gate: FM 60 — flag for human decision (NEVER silently rewrite)
        - Block placed at raw depth (not registered): FM 64 hygiene
```

---

## Hygiene report (always emitted)

Every invocation emits a structured report listing, per affected path:

```yaml
gate_cleanup_report:
  ts: <ISO-8601 timestamp>
  tree_root: <abs-path>
  mode: detect_only | apply
  findings:
    - path: <abs-path>
      fm: 37 | 37a | 37b | 37c | 58 | 59 | 60 | 64
      severity: FAIL_HARD | WARN | INFO
      detection_state: <human-readable>
      action_recommended: <what would be done with --apply>
      action_taken: <what was actually done; null if detect-only or no-op>
      end_of_run_content_check: pass | fail | n/a
  summary:
    total_findings: <int>
    actioned: <int>
    surfaced_for_decision: <int>  # FM 60 contradictions
```

---

## Validation Record emission (on mutation)

When `gate-cleanup` performs ANY mutation, it MUST emit a Validation Record. The Validation Record schema:

```yaml
ts: <ISO-8601>
target_path: <abs-path>
detection_state: <FM N + sub-case>
action_taken: <human-readable>
content_check: pass | fail
```

Storage: `~/.agentic-systems/_validation-records/<TS>-gate-cleanup-<tree-id>.json` (canonical default; install-resolved). Fallback chain if `~/.agentic-systems/` is read-only: `$XDG_CACHE_HOME/agentic-systems/_validation-records/` → `/tmp/agentic-systems/_validation-records/` (WARN noting the chosen fallback path).

---

## Heal-tool delegation contract (FM 37 cases)

When a fix amounts to installing/completing the registered-tree-root gate (FM 37 sub-cases 37a/b/c), `gate-cleanup` delegates to the canonical heal tool:

```bash
~/.agentic-systems/lib/heal-dib-gate-block.py <tree-root-path> [--apply]
```

Behavior contract: idempotent / surgical / auditable / manually invokable / workflow-invokable, never ambient / recursion-stop respecting / authorization-gated.

**Bootstrapping refusal.** If `~/.agentic-systems/_gates/dib-write-gate.md` is unavailable, the heal tool MUST refuse to operate (it cannot install a tripwire pointing at a non-existent target). `gate-cleanup` propagates the failure: emit a clear error noting the bootstrapping gap; do NOT guess at doctrine content; do NOT install a malformed tripwire.

The bootstrapping case applies whenever the canonical doctrine file is absent (e.g., agentic-systems layer not built yet; doctrine file deleted; environment partial). The failsafe is *escalate via chat, not via filesystem.*

---

## What it MUST NOT do

- Auto-heal ANY mutation without explicit user-or-orchestrator authorization (detect-and-recommend freely; mutation requires a yes).
- Touch non-gate content of `CLAUDE.md` / `AGENTS.md` (outside-marker content is user-territory).
- Modify `DIB.md`, `versions/`, or `authorship.yaml` (those are governing surfaces; gate-cleanup is not a governing-edit operation).
- Trigger ambiently — runs only on explicit invocation or as a sub-step of an explicit `/dib` op.
- Rename the `DIB-TREE-GATE` marker (not renamed to `MANAGED DIB WRITE GATE` or any longer wording).
- Recurse into a nested `.dib/` that is *separately registered* as its own tree root.
- Silently rewrite a contradictory local gate block (FM 60) — surface for human decision.

---

## Operational References

- **Companion** — `~/.agentic-systems/lib/heal-dib-gate-block.py` (heal tool) + `~/.agentic-systems/_gates/dib-write-gate.md` (canonical doctrine).
- **Edit-lease invariant** — bidirectional `.dib/` lease boundary.
- **Sibling reference (this skill)** — `references/op-contracts.md` (the detailed per-op gate-hygiene contracts for the eight lifecycle ops). Loaded on demand when an implementer needs op semantics beyond the at-a-glance table in SKILL.md.
