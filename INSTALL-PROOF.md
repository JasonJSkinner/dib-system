# Install Proof

This records a real dry-run of the DIB System installer. A dry-run prints the
actions the installer would take and writes nothing to install targets.

## Reproduce

From the repository root:

```bash
./install.sh --dry-run
```

Useful flags include `--home=<path>`, `--skip-skills`, `--skills-only`,
`--create-provider=<name>`, and `--skip-heal`.

## Recorded Result

The installer dry-run completed successfully:

- Exit code: `0`
- Dry-run action lines: `49`
- Skip lines: `5`
- Provider skill targets observed in this environment: two present, one skipped
  because its provider directory did not exist.
- Final line: `DRY-RUN complete. No filesystem changes performed.`

The run previewed:

1. Path resolver self-check.
2. Substrate home materialization by category: library, gates, templates,
   registry defaults, DIB collection folders, and `/dib` canonical skill source.
3. Provider publication of the `/dib` skill for opted-in provider directories.
4. DIB-tree gate healing check, skipped because no DIB-tree environment variable
   was set for this run.

The proof is intentionally path-generic. Exact paths depend on the user's
environment and should be inspected by running the dry-run locally.
