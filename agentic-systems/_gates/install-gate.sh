#!/bin/bash
# install-gate.sh — thin bash wrapper around heal-dib-gate-block.py
#
# The doctrine references the literal `install-gate.sh /path/to/tree/`
# callable surface. The canonical implementation lives at
# $AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py — this wrapper exists to
# preserve that exact callable surface.
#
# Usage:
#   install-gate.sh <tree-root>                # heal mode, detect-only
#   install-gate.sh <tree-root> --apply        # heal mode, mutate
#   install-gate.sh --gate-blocks <tree>       # cleanup mode, detect-only
#   install-gate.sh --gate-blocks <tree> --apply
#
# Binding: forwards ALL arguments + exit code from heal-dib-gate-block.py.
#
# Authority disclaimer: this is a callable-surface wrapper. The behavior
# contract is owned by the doctrine §7; the implementation is owned by
# heal-dib-gate-block.py; the wrapper has zero independent behavior.

set -euo pipefail

# Resolve AGENTIC_SYSTEMS_HOME — match the Python's resolution order:
# 1. $AGENTIC_SYSTEMS_HOME (env var)
# 2. $HOME/.agentic-systems (default)
AGENTIC_HOME="${AGENTIC_SYSTEMS_HOME:-$HOME/.agentic-systems}"
HEAL_TOOL="$AGENTIC_HOME/lib/heal-dib-gate-block.py"

if [[ ! -x "$HEAL_TOOL" ]]; then
    # Try without executable bit (some installs may not have +x set)
    if [[ ! -f "$HEAL_TOOL" ]]; then
        echo "error: heal tool not found at $HEAL_TOOL" >&2
        echo "       expected canonical implementation at \$AGENTIC_SYSTEMS_HOME/lib/heal-dib-gate-block.py" >&2
        exit 2
    fi
fi

# Forward all arguments + exit code
exec python3 "$HEAL_TOOL" "$@"
