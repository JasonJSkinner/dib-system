# SECURITY — read this before you install

> **Installing these components runs code on your machine and writes files into
> your agent's environment.** This page states plainly what that means, which
> parts of your machine are touched, what runs by itself versus only when you
> ask, and the trust you extend by installing — so you can decide *before* you
> run anything, not discover it after.

This is a deliberate, prominent trust disclosure. It is separate from — and more
important than — the general known-limitations notes.

---

## In one paragraph

The installer is a shell script that runs local code (a path resolver, a skill
publisher, and structural self-checks) and copies files into two places: a
**state/home directory** it creates for the substrate, and your **agent's skills
directory**. If you have opted a project's *DIB trees* in, it can also make a
small, surgical edit to the agent-instruction files at those tree roots. After
install, nothing runs on its own: the installed skills are plain documents and
local scripts that execute **only when you invoke them**. The substrate can
*observe and gate* what an agent does — but by **instructing** the agent and by
**reading session transcripts after the fact**, not by sitting in the tool-call
path. It does **not** install anything that intercepts your agent's tool calls,
and it does **not** touch your agent's settings/config file or any hooks
directory.

---

## What executes code

Installing and using these components runs local code in three situations:

1. **At install time — automatic.** The installer executes local scripts to
   resolve target paths, render and publish each skill for your provider, and
   run post-install self-checks. One of those checks **imports every Python
   module it installed** to confirm the installed tree is internally consistent
   — i.e. installed code is *imported* (loaded and its top level executed) as a
   verification step, not merely copied.
2. **On demand — only when you invoke a skill.** Some skills carry local helper
   scripts (path resolution, schema/gate checks, validators, eval harnesses)
   that run when — and only when — you invoke that skill. Nothing dispatches
   itself.
3. **Optional, opt-out — a gate-block heal step.** If (and only if) you point
   the installer at one or more *DIB trees*, it runs a local heal script that
   edits a marker-bracketed managed block inside each tree's agent-instruction
   file. This is off unless you opt those trees in, and you can suppress it
   entirely (see *Opt-in and approval boundary*).

There is **no daemon, no background watcher, and no scheduled task.** After the
installer exits, nothing from this software runs until you next invoke a skill.

---

## Which surfaces are touched

Durable writes land in these categories (named by category — your actual paths
depend on your setup):

| Surface | What is written | When |
|---|---|---|
| **A state/home directory** (created by the installer for the substrate) | Library scripts, doctrine/templates, gate definitions, and empty DIB-collection folders | Default install |
| **Your agent's skills directory** | One generated skill document per skill, plus each skill's supporting assets | Default install — but see the opt-in rule below |
| **The agent-instruction file at each registered DIB-tree root** (e.g. the tree's `CLAUDE.md` / `AGENTS.md`) | A single marker-bracketed managed block, inserted or repaired **surgically** — content outside the markers is preserved byte-for-byte | Only when you opt DIB trees in, and only with the apply step enabled |

**What is explicitly NOT touched:** the installer does **not** modify your
agent's **settings/config file**, and it does **not** write to any **hooks
directory** or install any hook. It performs no OS-level, shell-profile, PATH,
or login-item changes. (This matters for your trust decision in both
directions — see below.)

---

## Automatic vs. on-demand — the full split

**Runs automatically during install:**

- Path resolution, skill rendering/publishing, and the post-install structural
  and import self-checks.
- The DIB-tree gate-block heal — **only** if you supplied DIB trees to operate
  on *and* did not disable the heal step.

**Runs only when you explicitly invoke it (after install):**

- Any skill and its helper scripts. Invoking a skill is your action each time.

---

## The trust you extend by installing

Installing this substrate lets it **observe and gate an agent's actions** — this
is real, and it is the point of the governance layer. Be precise about the
mechanism, because the mechanism is what bounds the trust:

- **Observe.** A validator can read your **agent session transcripts** to check,
  *after the fact*, whether protected design-intent files were edited without
  the required prior read. This means the software can read the transcript of
  what your agent did in a session.
- **Gate.** The governance is enforced two ways: (1) **instruction** — installed
  documents tell the agent to stop and get human approval before certain writes;
  and (2) that **post-hoc transcript check**. Both are advisory/detective, not
  preventive.

**What this trust does NOT include — stated plainly, because over-estimating
enforcement is itself a security error:**

- It does **not** intercept, inspect, or block your agent's tool calls in real
  time. There is no tool-call hook, no pre-execution gate in the tool path.
- It therefore **cannot forcibly stop** a determined or misconfigured agent from
  writing a protected file. The gate catches the *common, non-adversarial*
  failures (an uninformed helper agent, an over-eager "I'll just fix it" edit,
  ordinary process drift). **Adversarial bypass is explicitly out of scope** at
  this layer; stopping a motivated bad actor would require OS-level controls,
  which this software does not provide and does not claim.

In short: you are trusting installed **code to run** (at install and on your
invocation), installed **documents to steer** your agent's behavior, and a
validator to **read your session transcripts** for after-the-fact audit. You are
**not** handing it a live veto over your agent's actions.

---

## Opt-in and human-approval boundary

The design is opt-in at every surface that reaches outside its own home:

- **Skills install only to providers you already use** — a provider's skills
  directory is written **only if it already exists**, or if you explicitly
  opt a new provider in with `--create-provider=<name>`. The installer does
  **not** eagerly create provider directories you never set up.
- **DIB-tree edits are doubly gated.** The heal step touches DIB-tree
  agent-instruction files **only** when you name the trees to operate on, and it
  is **detect-only by default** — it reports what it *would* change and changes
  nothing unless you pass the explicit apply flag. You can also disable it
  outright with `--skip-heal`.
- **The substrate ships its own edit gate.** Files under the substrate home are
  marked as requiring **explicit human approval at edit time**, even inside a
  session that already has broad edit permission. The substrate is designed to
  ask before it is changed.
- **Group selection.** You can install the substrate only (skip skills), or the
  skills only (skip the substrate), rather than everything.

Nothing here removes your provider's own permission prompts. This software runs
inside whatever approval model your agent platform already enforces.

---

## How to inspect before you install

You do not have to take this page's word for it:

- **Dry-run the installer.** Run it with `--dry-run`. It prints **every action
  it would take** — every file it would write and every command it would run —
  and changes nothing on disk. Read that output first.
- **Read the source; it *is* the install image.** The install source is a
  mirror of what lands on your machine: the directory you install *from* is what
  your state/home directory will look like *after*. There is no hidden
  build step.
- **Read the skills — they are plain Markdown.** Each skill is a human-readable
  document. Open them before installing.
- **Read the helper scripts.** The path resolver, publisher, gate/heal tool, and
  validators are short, local scripts you can review before running anything.

---

## How to uninstall

There is little to unwind precisely because little was installed globally:

1. **Delete the substrate state/home directory.** That removes the library
   scripts, doctrine, templates, gates, and any DIB collections you created
   under it.
2. **Delete the installed skill folders** from your agent's skills directory
   (one folder per skill).
3. **Revert DIB-tree gate blocks** if you enabled them: each is a
   marker-bracketed managed block, so it can be removed cleanly by deleting the
   block between its markers, leaving the rest of that file untouched.

There are **no settings entries, hooks, daemons, or shell-profile changes to
remove** — because none were installed.

---

## Provider notes (platform-specific mechanics)

The disclosure above is provider-neutral. The provider-specific details:

- **Where skills land.** "Your agent's skills directory" is the per-provider
  skills location — e.g. the Claude Code skills directory, or the Codex skills
  directory. The installer publishes a provider-tailored copy of each skill into
  the directory for each provider you use, and (per the opt-in rule) only for
  providers whose directory already exists or that you opt in explicitly.
- **Generated skill files carry provenance and a do-not-edit notice.** Each
  installed skill document is generated for its target provider and includes a
  header recording what it was generated from and by; edit the canonical source
  and reinstall rather than editing the installed copy.
- **Agent-instruction files.** The DIB-tree managed block lives in the
  conventional per-tree agent-instruction file for your platform (for example
  `CLAUDE.md` for Claude Code, `AGENTS.md` for Codex). Only the marker-bracketed
  block is managed; the rest of the file is yours.
- **Transcript reads.** The post-hoc validator inspects your provider's session
  transcript/log format to perform its after-the-fact audit. This is a read of
  local session data; it is what "observe" above concretely means on your
  platform.

---

*This disclosure describes the behavior of the installer and substrate in this
release. If the software's behavior and this page ever disagree, treat the
discrepancy as a bug and inspect via `--dry-run` before proceeding.*
