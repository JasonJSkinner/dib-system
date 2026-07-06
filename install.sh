#!/usr/bin/env bash
# install.sh — idempotent installer for the DIB-system substrate.
#
# Installs the mirrored source layout into the runtime locations used by the
# DIB-system tools and provider skills.
#
# Source of truth: this repo. This script materializes the source into runtime
# targets:
#   - $AGENTIC_SYSTEMS_HOME ← agentic-systems/
#   - <enabled provider skill install paths> ←
#         agentic-systems/skills/   (the DIB skill: /dib)
#   - Heal gate blocks across $DIB_TREES (when heal tool installed)
#
# The installer can materialize the substrate home and publish the /dib provider
# skill together (default) or either surface alone:
#   - substrate home + /dib skill (default)
#   - substrate home only (`--skip-skills`)
#   - /dib skill only (`--skills-only`)
#
# Resolution: every target path comes from lib/paths.py — NO operational
# constants in this script. The script invokes
#     python3 lib/paths.py --emit-env --override=KEY=VALUE ...
# to learn the resolved env-var values and sources them into Bash.
#
# Idempotence: re-running is safe. Already-installed files are detected and
# skipped (or refreshed when content differs); no destructive overwrites.
#
# Provider eagerness: SKILL INSTALLS GO TO PROVIDER PATHS THAT ALREADY EXIST
# or paths explicitly opt-in'd via --create-provider <name>. NO eager
# scaffolding of ~/.gemini/skills/ etc.
#
# Modes:
#   install.sh                  # full install with defaults
#   install.sh --dry-run        # print actions; do not modify filesystem
#   install.sh --home=PATH      # override AGENTIC_SYSTEMS_HOME
#   install.sh --create-provider=NAME  # explicitly create a provider target that
#                                      # does not yet exist (claude / codex / gemini)
#   install.sh --skip-skills    # materialize the agentic-systems home, install
#                               # NO provider skills
#   install.sh --skills-only    # publish the /dib provider skill WITHOUT
#                               # materializing the agentic-systems substrate home
#                               # (no step 1 / step 3)
#                               # — mutually exclusive with --skip-skills
#   install.sh --skip-heal      # do not invoke heal-dib-gate-block on $DIB_TREES
#
# Exit codes:
#   0   success (install completed or dry-run completed cleanly)
#   1   user-error (bad flag, missing required tool)
#   2   environment-error (Python missing, source dir not found)
#   3   write-error (target unwritable, copy failed)
#   4   verification-error (post-install structural check failed)

set -euo pipefail

# ─── Locate the source directory (where this script lives) ───
# Robust to symlinks; handles `bash install.sh` from any cwd.
SCRIPT_PATH="${BASH_SOURCE[0]}"
while [ -h "$SCRIPT_PATH" ]; do
    DIR="$(cd -P "$(dirname "$SCRIPT_PATH")" && pwd)"
    SCRIPT_PATH="$(readlink "$SCRIPT_PATH")"
    # if-form, not `[[ ]] &&`: a trailing false conditional under set -e is a
    # silent fatal exit.
    if [[ $SCRIPT_PATH != /* ]]; then SCRIPT_PATH="$DIR/$SCRIPT_PATH"; fi
done
INSTALL_SRC="$(cd -P "$(dirname "$SCRIPT_PATH")" && pwd)"
SOURCE_AGENTIC_SYSTEMS="$INSTALL_SRC/agentic-systems"
PATHS_PY="$SOURCE_AGENTIC_SYSTEMS/lib/paths.py"
PUBLISH_SKILL_SOURCE="$INSTALL_SRC/publish-skill.py"

# ─── Default mode flags ───
DRY_RUN=0
SKIP_SKILLS=0
SKILLS_ONLY=0
SKIP_HEAL=0
HOME_OVERRIDE=""
PUBLISH_RETRY_DELAY_SECONDS="${PUBLISH_RETRY_DELAY_SECONDS:-5}"
declare -a CREATE_PROVIDERS=()
declare -a PROVIDER_FAILURES=()
declare -a PUBLISHED_SKILL_ARTIFACTS=()

# ─── Parse flags ───
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY_RUN=1 ;;
        --skip-skills) SKIP_SKILLS=1 ;;
        --skills-only) SKILLS_ONLY=1 ;;
        --skip-heal) SKIP_HEAL=1 ;;
        --home=*) HOME_OVERRIDE="${arg#--home=}" ;;
        --create-provider=*) CREATE_PROVIDERS+=("${arg#--create-provider=}") ;;
        -h|--help)
            sed -n '2,55p' "$0"
            exit 0
            ;;
        *)
            echo "error: unknown argument: $arg" >&2
            echo "use --help for usage" >&2
            exit 1
            ;;
    esac
done

# --skip-skills and --skills-only are mutually exclusive group selectors;
# passing both is contradictory.
if [ "$SKIP_SKILLS" = "1" ] && [ "$SKILLS_ONLY" = "1" ]; then
    echo "error: --skip-skills and --skills-only are mutually exclusive" >&2
    echo "       (--skip-skills = substrate only; --skills-only = /dib provider skill only; default = both)" >&2
    exit 1
fi

# ─── Logging helpers ───
log()  { printf "%s\n" "$*"; }
info() { printf "[install.sh] %s\n" "$*"; }
warn() { printf "[install.sh] warning: %s\n" "$*" >&2; }
fail() { printf "[install.sh] error: %s\n" "$*" >&2; exit "${2:-3}"; }
act()  {
    # act <description> <command...>
    # Prints what would happen in dry-run; runs in install mode.
    local desc="$1"; shift
    if [ "$DRY_RUN" = "1" ]; then
        printf "  [DRY-RUN] %s\n" "$desc"
        printf "           %s\n" "$*"
    else
        printf "  [INSTALL] %s\n" "$desc"
        "$@"
    fi
}

# ─── Pre-flight: locate Python 3 ───
if ! command -v python3 >/dev/null 2>&1; then
    fail "python3 not found in PATH. install.sh requires Python 3 to resolve paths via lib/paths.py." 2
fi

if [ ! -f "$PATHS_PY" ]; then
    fail "paths.py not found at $PATHS_PY — repository may be corrupted or this script run from the wrong location." 2
fi

if [ "$SKIP_SKILLS" = "0" ] && [ ! -f "$PUBLISH_SKILL_SOURCE" ]; then
    fail "publish-skill.py not found at $PUBLISH_SKILL_SOURCE — provider skill publishing requires it." 2
fi

# ─── Pre-flight: validate Python paths.py ───
info "validating lib/paths.py..."
if ! python3 "$PATHS_PY" --self-check; then
    fail "lib/paths.py self-check failed; refusing to proceed with install." 2
fi

# ─── Resolve target paths via paths.py ───
info "resolving target paths via lib/paths.py..."

declare -a OVERRIDE_FLAGS=()
if [ -n "$HOME_OVERRIDE" ]; then
    OVERRIDE_FLAGS+=("--override=AGENTIC_SYSTEMS_HOME=$HOME_OVERRIDE")
    info "  (override) AGENTIC_SYSTEMS_HOME=$HOME_OVERRIDE"
fi

# Source the env-var emission as a tmp file (avoids eval-of-untrusted-output
# concerns; we control the emitter and the format is mechanical).
RESOLVED_ENV="$(mktemp -t agentic-paths-XXXXXX)" || fail "failed to create temp file for resolved env" 3
trap 'rm -f "$RESOLVED_ENV"' EXIT
python3 "$PATHS_PY" --emit-env "${OVERRIDE_FLAGS[@]+"${OVERRIDE_FLAGS[@]}"}" > "$RESOLVED_ENV"
# shellcheck source=/dev/null
source "$RESOLVED_ENV"

info "resolved AGENTIC_SYSTEMS_HOME=$AGENTIC_SYSTEMS_HOME"

# ─── Step 1: materialize the agentic-systems home ───
# Step 1 materializes the substrate home. Under --skills-only the substrate is
# NOT materialized — only the /dib provider skill is installed in Step 2. The
# skill-source staging dir is still created (Step 2 stages canonical sources
# there before fan-out to provider targets).
if [ ! -d "$SOURCE_AGENTIC_SYSTEMS" ]; then
    fail "source directory not found: $SOURCE_AGENTIC_SYSTEMS" 2
fi

if [ "$SKILLS_ONLY" = "1" ]; then
    info "step 1/3: SKIPPED substrate materialization (--skills-only) — /dib provider skill only"
    # The staging source dir is still needed so Step 2 can assemble + fan out.
    act "create skill-source staging dir" mkdir -p "$AGENTIC_SYSTEMS_SKILLS_SOURCE"
else
    info "step 1/3: materialize \$AGENTIC_SYSTEMS_HOME ($AGENTIC_SYSTEMS_HOME) from $SOURCE_AGENTIC_SYSTEMS"
    act "create home directory" mkdir -p "$AGENTIC_SYSTEMS_HOME"
    act "create lib/ subdirectory" mkdir -p "$AGENTIC_SYSTEMS_HOME/lib"
    act "create _gates/ subdirectory" mkdir -p "$AGENTIC_SYSTEMS_HOME/_gates"
    act "create doctrine/ subdirectory" mkdir -p "$AGENTIC_SYSTEMS_HOME/doctrine"
    act "create templates/ subdirectory" mkdir -p "$AGENTIC_SYSTEMS_HOME/templates"
    act "create skills/ subdirectory" mkdir -p "$AGENTIC_SYSTEMS_HOME/skills"
    act "create dibs/organization/ collection folder" mkdir -p "$AGENTIC_SYSTEMS_HOME/dibs/organization"
    act "create dibs/user/ collection folder" mkdir -p "$AGENTIC_SYSTEMS_HOME/dibs/user"
fi

# Copy-hygiene denylist. Recursive copy must NOT leak build/test
# junk (e.g. if tests ran in the source tree pre-install) or source-only
# placeholders into provider/runtime targets. Matched on BASENAME.
#   - __pycache__/ .pytest_cache/ .mypy_cache/ .git/  — build/test/VCS dirs
#   - *.pyc                                            — compiled bytecode
#   - .DS_Store                                        — macOS Finder cruft
#   - .gitkeep                                         — git-tracking placeholder
#                                                        for otherwise-empty source
#                                                        dirs; never wanted at the
#                                                        target (the target dir is
#                                                        created by mkdir anyway)
should_exclude_copy_entry() {
    # should_exclude_copy_entry <basename> → 0 (exclude) / 1 (keep)
    local base="$1"
    case "$base" in
        __pycache__|.pytest_cache|.mypy_cache|.git|.DS_Store|.gitkeep) return 0 ;;
        *.pyc) return 0 ;;
        *) return 1 ;;
    esac
}

# Copy individual files / subdirs (idempotent — rsync would be cleaner, but
# we avoid the dependency; `cp -a` plus content-comparison keeps it portable).
copy_if_different() {
    # copy_if_different <src> <dst>
    local src="$1" dst="$2"
    # Skip excluded entries at BOTH the directory-recursion step (below)
    # and any direct top-level call, so an excluded path is never materialized.
    if should_exclude_copy_entry "$(basename "$src")"; then
        return 0
    fi
    if [ -d "$src" ]; then
        # Directory copy: recurse via the same helper for each file.
        act "ensure $dst exists" mkdir -p "$dst"
        local entry
        for entry in "$src"/* "$src"/.[!.]*; do
            [ -e "$entry" ] || continue
            local base="$(basename "$entry")"
            # Drop build/test junk + source-only placeholders.
            if should_exclude_copy_entry "$base"; then
                log "  [SKIP] excluded (copy-hygiene denylist): $entry"
                continue
            fi
            copy_if_different "$entry" "$dst/$base"
        done
    elif [ -f "$src" ]; then
        if [ ! -f "$dst" ] || ! cmp -s "$src" "$dst"; then
            act "copy file: $src → $dst" cp -p "$src" "$dst"
        else
            log "  [SKIP] unchanged: $dst"
        fi
    fi
}

publisher_for_install() {
    # Prefer the canonical materialized publisher when Step 1 installed it.
    # Under --skills-only the home may intentionally be absent, so fall back to
    # the repo source publisher for this invocation.
    if [ -f "$AGENTIC_SYSTEMS_HOME/publish-skill.py" ]; then
        printf "%s\n" "$AGENTIC_SYSTEMS_HOME/publish-skill.py"
    else
        printf "%s\n" "$PUBLISH_SKILL_SOURCE"
    fi
}

verify_publisher_bytes() {
    # verify_publisher_bytes <publisher-path>
    local publisher="$1"
    if [ ! -f "$publisher" ]; then
        warn "publisher missing: $publisher"
        return 20
    fi
    if [ "$publisher" != "$PUBLISH_SKILL_SOURCE" ] && ! cmp -s "$PUBLISH_SKILL_SOURCE" "$publisher"; then
        warn "publisher drift: $publisher differs from source $PUBLISH_SKILL_SOURCE"
        return 20
    fi
    return 0
}

read_header_field() {
    # read_header_field <file> <field-name>
    local file="$1" field="$2" line
    [ -f "$file" ] || return 1
    while IFS= read -r line; do
        case "$line" in
            "$field: "*) printf "%s\n" "${line#"$field: "}"; return 0 ;;
            "-->") return 1 ;;
        esac
    done < "$file"
    return 1
}

sha256_file() {
    # sha256_file <path>
    python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$1"
}

copy_skill_assets_if_different() {
    # copy_skill_assets_if_different <skill_dir> <dst_dir>
    # Copies every skill asset except SKILL.md; SKILL.md is generated by the
    # provider publisher and must never be raw-copied to provider targets.
    local skill_dir="$1" dst_dir="$2"
    local entry base
    for entry in "$skill_dir"/* "$skill_dir"/.[!.]*; do
        [ -e "$entry" ] || continue
        base="$(basename "$entry")"
        [ "$base" = "SKILL.md" ] && continue
        [ "$base" = "REFRESH.md" ] && continue
        copy_if_different "$entry" "$dst_dir/$base"
    done
}

publish_skill_md_if_different() {
    # publish_skill_md_if_different <skill_dir> <dst_dir> <provider>
    local skill_dir="$1" dst_dir="$2" provider="$3"
    local src="$skill_dir/SKILL.md"
    local dst="$dst_dir/SKILL.md"
    local publisher existing_generated_at tmp rc

    if [ ! -f "$src" ]; then
        warn "skill source missing SKILL.md: $src"
        return 20
    fi

    publisher="$(publisher_for_install)"
    verify_publisher_bytes "$publisher" || return $?

    mkdir -p "$dst_dir" || return 1
    tmp="$(mktemp "$dst_dir/.SKILL.md.tmp.XXXXXX")" || return 1

    existing_generated_at=""
    if [ -f "$dst" ]; then
        existing_generated_at="$(read_header_field "$dst" "Generated at" || true)"
    fi

    if [ -n "$existing_generated_at" ]; then
        if python3 "$publisher" "$src" --provider "$provider" --generated-at "$existing_generated_at" > "$tmp"; then
            :
        else
            rc=$?
            rm -f "$tmp"
            return $rc
        fi
        if [ -f "$dst" ] && cmp -s "$tmp" "$dst"; then
            rm -f "$tmp"
            log "  [SKIP] unchanged published SKILL.md: $dst"
            return 0
        fi
    fi

    if python3 "$publisher" "$src" --provider "$provider" > "$tmp"; then
        :
    else
        rc=$?
        rm -f "$tmp"
        return $rc
    fi
    mv -f "$tmp" "$dst" || {
        rc=$?
        rm -f "$tmp"
        return $rc
    }
    return 0
}

record_published_artifact() {
    # record_published_artifact <skill> <provider> <artifact-path>
    # Dedupe: a provider retry re-records skills that succeeded pre-failure,
    # duplicating clean rows in the parity record (R4X UG-01).
    local entry="$1|$2|$3" e
    for e in "${PUBLISHED_SKILL_ARTIFACTS[@]+"${PUBLISHED_SKILL_ARTIFACTS[@]}"}"; do
        if [ "$e" = "$entry" ]; then return 0; fi
    done
    PUBLISHED_SKILL_ARTIFACTS+=("$entry")
}

provider_artifact_source_version_hash() {
    # provider_artifact_source_version_hash <artifact-path>
    read_header_field "$1" "Source version/hash"
}

discover_installed_skill_artifacts() {
    # The parity audit covers every canonical skill with ANY
    # provider install present ON DISK — not only artifacts published by THIS
    # run (a prior run's artifact, or one left stale by a partial failure,
    # must still be audited).
    local skill_dir skill_name name target path entry found
    for skill_dir in "$AGENTIC_SYSTEMS_SKILLS_SOURCE"/*/; do
        [ -d "$skill_dir" ] || continue
        skill_name="$(basename "$skill_dir")"
        for name in claude codex gemini; do
            case "$name" in
                claude) target="$CLAUDE_SKILLS_INSTALL" ;;
                codex)  target="$CODEX_SKILLS_INSTALL" ;;
                gemini) target="$GEMINI_SKILLS_INSTALL" ;;
            esac
            [ -n "$target" ] || continue
            path="$target/$skill_name/SKILL.md"
            [ -f "$path" ] || continue
            found=0
            for entry in "${PUBLISHED_SKILL_ARTIFACTS[@]+"${PUBLISHED_SKILL_ARTIFACTS[@]}"}"; do
                [ "$entry" = "$skill_name|$name|$path" ] && found=1 && break
            done
            [ "$found" = "0" ] && PUBLISHED_SKILL_ARTIFACTS+=("$skill_name|$name|$path")
        done
    done
    # Explicit success: without this, a final found=1 iteration leaves the
    # function returning 1 and set -e kills the install AFTER targets were
    # mutated but BEFORE parity + verification.
    return 0
}

check_publish_parity() {
    # Cross-provider parity for the just-published artifacts. Drift here means
    # the canonical source changed mid-run or one provider was generated from
    # stale bytes; surface loudly after all provider attempts finish.
    local entry skill rest seen already other other_skill other_rest
    local expected actual provider path mismatch
    declare -a checked_skills=()

    for entry in "${PUBLISHED_SKILL_ARTIFACTS[@]+"${PUBLISHED_SKILL_ARTIFACTS[@]}"}"; do
        skill="${entry%%|*}"
        already=0
        for seen in "${checked_skills[@]+"${checked_skills[@]}"}"; do
            [ "$seen" = "$skill" ] && already=1
        done
        [ "$already" = "1" ] && continue
        checked_skills+=("$skill")

        expected=""
        mismatch=0
        for other in "${PUBLISHED_SKILL_ARTIFACTS[@]+"${PUBLISHED_SKILL_ARTIFACTS[@]}"}"; do
            other_skill="${other%%|*}"
            [ "$other_skill" = "$skill" ] || continue
            other_rest="${other#*|}"
            provider="${other_rest%%|*}"
            path="${other_rest#*|}"
            actual="$(provider_artifact_source_version_hash "$path" || true)"
            if [ -z "$actual" ]; then
                warn "publish parity: missing Source version/hash for $provider:$path"
                mismatch=1
                continue
            fi
            if [ -z "$expected" ]; then
                expected="$actual"
            elif [ "$actual" != "$expected" ]; then
                warn "publish parity drift for skill '$skill': $provider has '$actual' but expected '$expected'"
                mismatch=1
            fi
        done
        if [ "$mismatch" = "1" ]; then
            PROVIDER_FAILURES+=("parity:$skill:source-hash drift among successfully published providers; rerun install.sh after source is stable")
        fi
    done
}

write_publish_parity_record() {
    # write_publish_parity_record <record-path> <timestamp>
    local record="$1" ts="$2"
    local tmp entry rest skill provider path source_path actual source_hash status drift_count=0
    tmp="$(mktemp "$(dirname "$record")/.publish-parity-audit.XXXXXX")" || return 1
    {
        printf "# Publish-Time Parity Audit\n\n"
        printf "Checked artifact: installed provider skill surface\n"
        printf "Artifact type: generated provider artifact\n"
        printf "Governing sources: skill publisher parity contract\n"
        printf "Governing source version + hash: repository state at install time\n"
        printf "Validator: Tier 1 install.sh publisher parity audit\n"
        printf "Validation kind: publisher-gate\n"
        printf "Confidence: high; byte-hash comparison\n"
        printf "Scope: installed surface at audit time\n"
        printf "Trigger: publisher invocation via install.sh\n"
        printf "Inputs consumed: generated provider SKILL.md provenance headers and canonical source bytes\n"
        printf "Timestamp: %s\n\n" "$ts"
        printf "## Findings\n\n"
        for entry in "${PUBLISHED_SKILL_ARTIFACTS[@]+"${PUBLISHED_SKILL_ARTIFACTS[@]}"}"; do
            skill="${entry%%|*}"
            rest="${entry#*|}"
            provider="${rest%%|*}"
            path="${rest#*|}"
            source_path="$(read_header_field "$path" "Generated from" || true)"
            actual="$(provider_artifact_source_version_hash "$path" || true)"
            status="clean"
            if [ -z "$source_path" ] || [ ! -f "$source_path" ] || [ ! -r "$source_path" ]; then
                # Unreadable canonical = the audit CANNOT RUN for this artifact;
                # counter is checked after record emission.
                status="drift: canonical source unreadable (audit cannot run)"
                drift_count=$((drift_count + 1))
                PARITY_AUDIT_UNREADABLE=$((PARITY_AUDIT_UNREADABLE + 1))
            else
                source_hash="$(sha256_file "$source_path" || true)"
                if [ -z "$source_hash" ]; then
                    # Guard the empty-pattern wildcard: `case X in *""*)` matches
                    # ANYTHING, which recorded chmod-000 sources as clean (R4).
                    status="drift: canonical source hash unavailable (audit cannot run)"
                    drift_count=$((drift_count + 1))
                    PARITY_AUDIT_UNREADABLE=$((PARITY_AUDIT_UNREADABLE + 1))
                else
                    case "$actual" in
                        *"$source_hash"*) ;;
                        *)
                            status="drift: installed Source version/hash does not match canonical source bytes"
                            drift_count=$((drift_count + 1))
                            ;;
                    esac
                fi
            fi
            printf -- "- skill: %s; provider: %s; artifact: %s; source: %s; installed-source-hash: %s; status: %s\n" \
                "$skill" "$provider" "$path" "${source_path:-missing}" "${actual:-missing}" "$status"
        done
        printf "\nVerdict: "
        if [ "$drift_count" = "0" ]; then
            printf "clean\n"
            printf "Delta / findings: no cross-provider source-hash drift detected\n"
            printf "Recommended action: none\n"
        else
            printf "drift-detected\n"
            printf "Delta / findings: %s drift finding(s)\n" "$drift_count"
            printf "Recommended action: rerun install.sh for affected provider artifacts after source stability is confirmed\n"
        fi
    } > "$tmp" || {
        rm -f "$tmp"
        return 1
    }
    mv -f "$tmp" "$record"
}

emit_publish_parity_validation_record() {
    local record_dir="$AGENTIC_SYSTEMS_HOME/_validation-records"
    local ts record
    [ "$DRY_RUN" = "0" ] || return 0
    [ ${#PUBLISHED_SKILL_ARTIFACTS[@]} -gt 0 ] || return 0
    ts="$(date -u +%Y%m%dT%H%M%SZ)"
    record="$record_dir/${ts}-publish-parity-audit.md"
    act "create validation-record directory" mkdir -p "$record_dir"
    act "write publish parity Validation Record: $record" write_publish_parity_record "$record" "$ts"
}

# The substrate file-copies belong to the DIBs/substrate group —
# skipped wholesale under --skills-only.
if [ "$SKILLS_ONLY" = "0" ]; then
    copy_if_different "$SOURCE_AGENTIC_SYSTEMS/README.md" "$AGENTIC_SYSTEMS_HOME/README.md"
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/REFRESH.md" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/REFRESH.md" "$AGENTIC_SYSTEMS_HOME/REFRESH.md"
    else
        warn "source missing: $SOURCE_AGENTIC_SYSTEMS/REFRESH.md (skipping agentic-systems recovery surface install)"
    fi
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/CLAUDE.md" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/CLAUDE.md" "$AGENTIC_SYSTEMS_HOME/CLAUDE.md"
    else
        warn "source missing: $SOURCE_AGENTIC_SYSTEMS/CLAUDE.md (skipping agentic-systems edit gate install)"
    fi
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/AGENTS.md" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/AGENTS.md" "$AGENTIC_SYSTEMS_HOME/AGENTS.md"
    else
        warn "source missing: $SOURCE_AGENTIC_SYSTEMS/AGENTS.md (skipping agentic-systems edit gate install)"
    fi
    if [ -f "$PUBLISH_SKILL_SOURCE" ]; then
        copy_if_different "$PUBLISH_SKILL_SOURCE" "$AGENTIC_SYSTEMS_HOME/publish-skill.py"
    else
        warn "source missing: $PUBLISH_SKILL_SOURCE (skipping publisher install)"
    fi
    copy_if_different "$SOURCE_AGENTIC_SYSTEMS/forests.yaml" "$AGENTIC_SYSTEMS_HOME/forests.yaml"
    copy_if_different "$SOURCE_AGENTIC_SYSTEMS/lib/paths.py" "$AGENTIC_SYSTEMS_HOME/lib/paths.py"
    # Heal tool for DIB-TREE-GATE managed-block hygiene. Add additional lib/
    # artifacts as `copy_if_different` lines below if/when they ship.
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/lib/heal-dib-gate-block.py" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/lib/heal-dib-gate-block.py" "$AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py"
        # chmod wrapped in act() so --dry-run respects no-mutation discipline.
        if [ -f "$AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py" ]; then
            act "chmod +x heal tool" chmod +x "$AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py"
        fi
    fi
    # dib_schema 4-mode enforcement module. Module is consumed in-process by
    # /dib commands and by `check_fm_61`.
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/lib/dib_schema.py" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/lib/dib_schema.py" "$AGENTIC_SYSTEMS_HOME/lib/dib_schema.py"
    fi
    # DIB version-snapshot writer; import dependency of
    # validators/fm_version_snapshots.py (FM 73). Without this copy the entire
    # installed validators package fails to import.
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/lib/dib_version_snapshots.py" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/lib/dib_version_snapshots.py" "$AGENTIC_SYSTEMS_HOME/lib/dib_version_snapshots.py"
    fi
    # Provider-block parser used by publish-skill.py when the canonical publisher
    # is materialized at $AGENTIC_SYSTEMS_HOME/publish-skill.py.
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/lib/provider_blocks.py" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/lib/provider_blocks.py" "$AGENTIC_SYSTEMS_HOME/lib/provider_blocks.py"
    fi
    # Validators package, including per-FM validators, the DIB-tree gate
    # recognizer, and the cached-read recognizer. Includes seeded INVALID
    # fixtures (lib/validators/fixtures/) for runnable-probe verification.
    if [ -d "$SOURCE_AGENTIC_SYSTEMS/lib/validators" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/lib/validators" "$AGENTIC_SYSTEMS_HOME/lib/validators"
    fi
    copy_if_different "$SOURCE_AGENTIC_SYSTEMS/_gates" "$AGENTIC_SYSTEMS_HOME/_gates"
    # Ensure install-gate.sh wrapper is executable post-copy (if present);
    # wrapped in act() so --dry-run respects no-mutation discipline.
    if [ -f "$AGENTIC_SYSTEMS_HOME/_gates/install-gate.sh" ]; then
        act "chmod +x install-gate.sh wrapper" chmod +x "$AGENTIC_SYSTEMS_HOME/_gates/install-gate.sh"
    fi
    copy_if_different "$SOURCE_AGENTIC_SYSTEMS/doctrine" "$AGENTIC_SYSTEMS_HOME/doctrine"
    copy_if_different "$SOURCE_AGENTIC_SYSTEMS/templates" "$AGENTIC_SYSTEMS_HOME/templates"

    # config.yaml.template: copy template iff content differs from already-installed
    # copy AND a real config.yaml is not already in place (we never overwrite an
    # active config; we keep the template available so the user can compare/refresh).
    if [ -f "$SOURCE_AGENTIC_SYSTEMS/config.yaml.template" ]; then
        if [ -f "$AGENTIC_SYSTEMS_HOME/config.yaml" ]; then
            info "  (preserve) existing $AGENTIC_SYSTEMS_HOME/config.yaml — template not installed over it"
        else
            copy_if_different "$SOURCE_AGENTIC_SYSTEMS/config.yaml.template" "$AGENTIC_SYSTEMS_HOME/config.yaml.template"
        fi
    fi
fi

# ─── Step 2: install skills to enabled providers ───
if [ "$SKIP_SKILLS" = "1" ]; then
    info "step 2/3: SKIPPED (--skip-skills)"
else
    info "step 2/3: install skills to enabled providers"

    # First — assemble the canonical /dib skill source into
    # AGENTIC_SYSTEMS_SKILLS_SOURCE, then fan it out to each enabled provider.
    # Hygiene-filtered: .gitkeep placeholders + build junk are dropped.
    if [ -d "$SOURCE_AGENTIC_SYSTEMS/skills" ]; then
        copy_if_different "$SOURCE_AGENTIC_SYSTEMS/skills" "$AGENTIC_SYSTEMS_SKILLS_SOURCE"
    fi

    install_provider() {
        # install_provider <name> <target_path>
        # Installs the canonical skill sources to a provider's install target
        # iff the provider opted-in (target exists OR --create-provider passed).
        local name="$1" target="$2"
        local create_requested=0
        local p
        for p in "${CREATE_PROVIDERS[@]+"${CREATE_PROVIDERS[@]}"}"; do
            if [ "$p" = "$name" ]; then create_requested=1; fi
        done
        if [ ! -d "$target" ] && [ "$create_requested" = "0" ]; then
            info "  (silent-skip) provider '$name' install path does not exist: $target"
            info "                pass --create-provider=$name to scaffold."
            return
        fi
        if [ ! -d "$target" ] && [ "$create_requested" = "1" ]; then
            act "scaffold provider install path: $target" mkdir -p "$target"
        fi
        info "  installing skills to provider '$name' at $target"
        # Fan out every staged skill (the /dib skill, assembled above) to this
        # provider target. Hygiene-filtered.
        install_one_skill_for_provider() {
            local skill_dir="$1"
            [ -d "$skill_dir" ] || return 0
            local skill_name="$(basename "$skill_dir")"
            if act "publish SKILL.md for $name:$skill_name" publish_skill_md_if_different "$skill_dir" "$target/$skill_name" "$name"; then
                :
            else
                return $?
            fi
            if act "copy non-SKILL assets for $name:$skill_name" copy_skill_assets_if_different "$skill_dir" "$target/$skill_name"; then
                :
            else
                return $?
            fi
            if [ "$DRY_RUN" = "0" ]; then
                record_published_artifact "$skill_name" "$name" "$target/$skill_name/SKILL.md"
            fi
        }

        if [ "$DRY_RUN" = "1" ]; then
            local source_root skill_dir
            for source_root in "$SOURCE_AGENTIC_SYSTEMS/skills"; do
                [ -d "$source_root" ] || continue
                for skill_dir in "$source_root"/*; do
                    [ -d "$skill_dir" ] || continue
                    install_one_skill_for_provider "$skill_dir" || return $?
                done
            done
        elif [ -d "$AGENTIC_SYSTEMS_SKILLS_SOURCE" ]; then
            local skill_dir
            for skill_dir in "$AGENTIC_SYSTEMS_SKILLS_SOURCE"/*; do
                [ -d "$skill_dir" ] || continue
                install_one_skill_for_provider "$skill_dir" || return $?
            done
        fi
    }

    install_provider_with_retry() {
        # install_provider_with_retry <name> <target_path>
        local name="$1" target="$2" rc failure_class
        if install_provider "$name" "$target"; then
            return 0
        else
            rc=$?
        fi

        if [ "$rc" = "2" ] || [ "$rc" = "20" ]; then
            failure_class="publisher-source-error"
            warn "provider '$name' failed with persistent publisher/source error (no retry): target=$target"
            PROVIDER_FAILURES+=("$name:$failure_class:attempts=1:target=$target:fix source/publisher, then rerun install.sh")
            return 0
        fi

        failure_class="transient-or-write-error"
        warn "provider '$name' failed (class=$failure_class, attempt=1); retrying once after ${PUBLISH_RETRY_DELAY_SECONDS}s"
        if [ "$DRY_RUN" = "0" ]; then
            sleep "$PUBLISH_RETRY_DELAY_SECONDS"
        fi
        if install_provider "$name" "$target"; then
            return 0
        else
            rc=$?
            warn "provider '$name' failed after retry (class=$failure_class, attempts=2): target=$target"
            PROVIDER_FAILURES+=("$name:$failure_class:attempts=2:target=$target:recovery=rerun install.sh after fixing the target")
            return 0
        fi
    }

    install_provider_with_retry "claude" "$CLAUDE_SKILLS_INSTALL"
    install_provider_with_retry "codex"  "$CODEX_SKILLS_INSTALL"
    install_provider_with_retry "gemini" "$GEMINI_SKILLS_INSTALL"

    if [ "$DRY_RUN" = "0" ]; then
        PARITY_AUDIT_UNREADABLE=0
        discover_installed_skill_artifacts
        check_publish_parity
        emit_publish_parity_validation_record
        # Drift = finding (recorded above); FAIL_HARD is for
        # the audit being UNABLE to run — unreadable/unhashable canonical
        # sources.
        if [ "${PARITY_AUDIT_UNREADABLE:-0}" -gt 0 ]; then
            echo "[install.sh] parity audit FAIL_HARD: $PARITY_AUDIT_UNREADABLE artifact(s) with unreadable/unhashable canonical source — audit cannot run for them (record written)" >&2
            exit 3
        fi
    fi
    if [ ${#PROVIDER_FAILURES[@]} -gt 0 ]; then
        echo "[install.sh] provider publish failures (per-provider independent; recovery is by rerun):" >&2
        printf '  %s\n' "${PROVIDER_FAILURES[@]}" >&2
        exit 3
    fi
fi

# ─── Step 3: heal DIB-tree gate blocks ───
# Heal belongs to the substrate group (it materializes managed gate blocks).
# Under --skills-only it is OUT of scope — and crucially, a prior
# substrate install may have left $AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py
# in place, so WITHOUT this guard a --skills-only run with $DIB_TREES set would
# still run heal `--apply` and MUTATE gate blocks, violating skills-only isolation
# (matches the "no step 1 / step 3" contract in --help above).
if [ "$SKILLS_ONLY" = "1" ]; then
    info "step 3/3: SKIPPED (--skills-only — substrate/heal not in scope)"
elif [ "$SKIP_HEAL" = "1" ]; then
    info "step 3/3: SKIPPED (--skip-heal)"
elif [ -z "${DIB_TREES:-}" ]; then
    info "step 3/3: no \$DIB_TREES set — no gate blocks to heal"
else
    info "step 3/3: heal gate blocks across \$DIB_TREES"
    HEAL_TOOL="$AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py"
    if [ ! -f "$HEAL_TOOL" ]; then
        info "  heal-dib-gate-block.py not installed yet. Skip."
    else
        IFS=',' read -ra TREES <<< "$DIB_TREES"
        for tree in "${TREES[@]}"; do
            tree="$(echo "$tree" | xargs)"  # trim
            [ -n "$tree" ] || continue
            if [ ! -d "$tree" ]; then
                warn "  DIB tree path does not exist: $tree (skipping)"
                continue
            fi
            # Heal tool uses positional arg, not --tree flag.
            # --apply authorizes mutation; without it the tool runs detect-only.
            act "heal gate block for tree: $tree" python3 "$HEAL_TOOL" "$tree" --apply
        done
    fi
fi

# ─── Post-install verification ───
if [ "$DRY_RUN" = "0" ]; then
    info "verification: post-install structural check"

    # (1) Substrate structural check — only when the substrate GROUP was installed
    # (i.e. NOT --skills-only). Under --skills-only the home is intentionally absent.
    if [ "$SKILLS_ONLY" = "0" ]; then
        declare -a EXPECTED=(
            "$AGENTIC_SYSTEMS_HOME/forests.yaml"
            "$AGENTIC_SYSTEMS_HOME/lib/paths.py"
            "$AGENTIC_SYSTEMS_HOME/_gates"
            "$AGENTIC_SYSTEMS_HOME/dibs/organization"
            "$AGENTIC_SYSTEMS_HOME/dibs/user"
        )
        declare -a MISSING=()
        for path in "${EXPECTED[@]}"; do
            if [ ! -e "$path" ]; then
                MISSING+=("$path")
            fi
        done
        if [ ${#MISSING[@]} -gt 0 ]; then
            echo "[install.sh] post-install verification FAILED. Missing:" >&2
            printf '  %s\n' "${MISSING[@]}" >&2
            exit 4
        fi
        # Run paths.py self-check against the installed copy.
        info "  re-running paths.py --self-check against installed copy"
        AGENTIC_SYSTEMS_HOME="$AGENTIC_SYSTEMS_HOME" python3 "$AGENTIC_SYSTEMS_HOME/lib/paths.py" --self-check
        # Installed-lib importability check: every importable Python module in
        # the INSTALLED lib/ (identifier-named *.py, discovered dynamically, plus
        # the validators package) must import from the installed tree. Guards the
        # consumer boundary a green repo suite cannot see. Dynamic discovery so
        # a future lib module can't be missed. SOURCE lib is the reference set:
        # globbing only the installed tree makes a never-copied module
        # structurally invisible.
        # Every identifier-named source lib/*.py must exist in the installed
        # tree AND import from it; then the validators package must import.
        info "  import-checking installed lib/ against source set (validators + dependencies)"
        if ! python3 -c "
import sys, pathlib, importlib
src, lib = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.path.insert(0, str(lib))
# Manifest = ALL shipped python artifacts: every top-level .py regardless of
# name shape, plus every package dir, so hyphen-named files and new subpackages
# cannot escape the reference set.
src_files = sorted(p.name for p in src.glob('*.py'))
src_pkgs = sorted(d.name for d in src.iterdir() if d.is_dir() and (d / '__init__.py').exists())
missing = [n for n in src_files if not (lib / n).exists()]
missing += [d for d in src_pkgs if not (lib / d / '__init__.py').exists()]
assert not missing, f'installed lib/ missing source modules: {missing}'
for n in src_files:
    stem = n[:-3]
    if stem.isidentifier(): importlib.import_module(stem)
for d in src_pkgs:
    if d.isidentifier(): importlib.import_module(d)
import validators
" "$SOURCE_AGENTIC_SYSTEMS/lib" "$AGENTIC_SYSTEMS_HOME/lib"; then
            echo "[install.sh] post-install verification FAILED: installed lib/ does not import from the installed tree" >&2
            exit 4
        fi
    else
        info "  (skills-only) substrate structural check skipped — home intentionally not materialized"
        # Affirmatively assert the substrate was NOT materialized (group isolation).
        if [ -e "$AGENTIC_SYSTEMS_HOME/forests.yaml" ] || [ -e "$AGENTIC_SYSTEMS_HOME/lib/paths.py" ]; then
            echo "[install.sh] post-install verification FAILED: --skills-only materialized substrate at $AGENTIC_SYSTEMS_HOME" >&2
            exit 4
        fi
    fi

    # (2) Skills-present-per-mode smoke. Asserts the POSITIVE
    # contract: each OPTED-IN provider target carries the skills the selected
    # group(s) install:
    #   - default / --skills-only → /dib present in each opted-in target.
    #   - --skip-skills → Step 2 is wholesale skipped, so this run installs NO
    #     skills. We do NOT assert skill ABSENCE here: install.sh is idempotent +
    #     non-destructive (it never removes skills), and a provider target can be
    #     SHARED across runs, so a pre-existing skill is not attributable to THIS
    #     run — flagging it would be an unsound false positive. The fresh-target
    #     "no skills installed" assertion lives in the test layer
    #     (test_b01_skip_skills_installs_no_provider_skills), where the target is
    #     guaranteed clean.
    # "Opted-in" = target dir exists (created/refreshed this run or pre-existed).
    DIB_SKILLS="dib"
    declare -a SMOKE_MISSING=()
    smoke_assert_skill() {
        # smoke_assert_skill <provider> <target> <skill_name>
        local prov="$1" target="$2" skill="$3"
        local skill_md="$target/$skill/SKILL.md"
        if [ ! -d "$target/$skill" ] || [ ! -f "$skill_md" ]; then
            SMOKE_MISSING+=("$prov:$skill_md missing")
            return 0
        fi
        if ! grep -q "^Generated from: " "$skill_md"; then
            SMOKE_MISSING+=("$prov:$skill_md missing Generated from provenance")
        fi
        if ! grep -q "^Source version/hash: " "$skill_md"; then
            SMOKE_MISSING+=("$prov:$skill_md missing Source version/hash provenance")
        fi
        if ! grep -q "^Target provider: $prov$" "$skill_md"; then
            SMOKE_MISSING+=("$prov:$skill_md missing/wrong Target provider provenance")
        fi
        if ! grep -q "^Publisher sha256: " "$skill_md"; then
            SMOKE_MISSING+=("$prov:$skill_md missing Publisher sha256 provenance")
        fi
        if ! grep -q "^Do not edit this file directly\\.$" "$skill_md"; then
            SMOKE_MISSING+=("$prov:$skill_md missing do-not-edit provenance")
        fi
        if grep -q "\\[PROVIDER:\\|\\[/PROVIDER:\\|\\[SHARED\\]\\|\\[/SHARED\\]\\|\\[CLAUDE\\]\\[CRITICAL\\]\\|\\[CODEX\\]\\[CRITICAL\\]\\|\\[GEMINI\\]\\[CRITICAL\\]" "$skill_md"; then
            SMOKE_MISSING+=("$prov:$skill_md contains provider tag scaffolding")
        fi
    }
    smoke_check_provider() {
        # smoke_check_provider <provider> <target>
        local prov="$1" target="$2"
        [ -d "$target" ] || return 0  # provider not opted-in this run — nothing to assert
        if [ "$SKIP_SKILLS" = "1" ]; then
            return 0  # substrate-only: nothing to positively assert (see note above)
        fi
        # default OR --skills-only: /dib must be present.
        local s
        for s in $DIB_SKILLS; do
            smoke_assert_skill "$prov" "$target" "$s"
        done
    }
    smoke_check_provider "claude" "$CLAUDE_SKILLS_INSTALL"
    smoke_check_provider "codex"  "$CODEX_SKILLS_INSTALL"
    smoke_check_provider "gemini" "$GEMINI_SKILLS_INSTALL"
    if [ ${#SMOKE_MISSING[@]} -gt 0 ]; then
        echo "[install.sh] post-install skills smoke FAILED. Problems:" >&2
        printf '  %s\n' "${SMOKE_MISSING[@]}" >&2
        exit 4
    fi
    info "  skills smoke OK (per-mode skill presence asserted)"

    info "verification: OK"
fi

if [ "$DRY_RUN" = "1" ]; then
    info "DRY-RUN complete. No filesystem changes performed."
else
    info "install complete."
    info "  AGENTIC_SYSTEMS_HOME=$AGENTIC_SYSTEMS_HOME"
    info "  Set environment to make this the active home:"
    info "    export AGENTIC_SYSTEMS_HOME=$AGENTIC_SYSTEMS_HOME"
fi

exit 0
