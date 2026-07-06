# DIB Skill REFRESH

Post-compaction recovery surface for the canonical `/dib` skill.

## Read Policy

1. **Fresh session / first use:** read the skill `README.md` or `SKILL.md` for full orientation.
2. **Post-compaction / first high-stakes use:** read this `REFRESH.md` before acting.
3. **Stale-suspect / editing this skill:** reread the full `SKILL.md` plus relevant `references/` files before changing canonical bytes.

## Load-Bearing Invariants

- The DIB is human-authored intent law: it states what must be true, not implementation sequencing.
- `/dib` lifecycle operations must respect DIB-tree gate hygiene and the `DIB.md` / `versions/` / `authorship.yaml` protected-surface boundary.
- `references/` files are lazy-loaded by operation; do not bulk-read or rewrite them unless the operation requires it.
- Skill source lives in the canonical skill tree; provider installs are generated and must not be edited directly.

## Verify Current State

- Confirm `SKILL.md` frontmatter version and lifecycle notes match the intended release.
- For create/edit flows, verify snapshot/version behavior against the current staged snapshot-writer design before claiming support.
- If this file conflicts with `SKILL.md`, trust `SKILL.md` and refresh this recovery note.

