# Known Limitations

This is the plain account of what the DIB System v0.1.0 release does not do, or
does only partially. It is separate from the install-time trust disclosure in
`SECURITY.md`, which you should read before running the installer.

## 1. The Companion Shared Skills Are Separate

This repo ships `/dib` and the optional substrate. It does not ship
`auto-evals`, `completeness-map`, `deferrals`, `orthogonal-audit-review`, or
`root-cause`; those live in the companion shared-skills repository. The split is
intentional so each repo can be installed and maintained independently.

## 2. The Full Design Corpus Is Described, Not Bundled

The methodology docs describe the design-law, synthesis, and implementation
layers that produced this release. They do not bundle every historical brief,
spec, decision record, review, or snapshot.

## 3. Enforcement Is Advisory And Detective

The substrate's gate works by instruction and post-hoc validation. It can tell an
agent what to do, and validators can inspect transcripts after the fact. It does
not intercept tool calls in real time and cannot forcibly stop an adversarial or
misconfigured agent from writing a protected file.

## 4. Provider Integration Notes Are Not Exhaustive

The installer can publish the `/dib` skill for Claude, Codex, and Gemini-style
skill directories. Provider-specific invocation behavior still depends on the
host agent platform, and this release does not claim exhaustive provider
coverage.

## 5. The Install Proof Is A Dry-Run Record

`INSTALL-PROOF.md` records a real dry-run of the installer and the final success
line. It is evidence that the install path was exercised, not a substitute for
running `./install.sh --dry-run` in your own environment before installing.

## 6. License And Patent Language Should Be Reviewed

The repo is source-available under PolyForm Noncommercial 1.0.0, not
OSI-approved "open source." Commercial use requires a separate written license.
Patent and license language should be reviewed by qualified counsel before you
rely on it for publication or commercial planning.
