"""CLI entrypoint for the validators package.

Usage: `python -m validators <tree-root> [--mode=...] [--ignore=FM<N>,...] [--json]`.

Default output: human-readable findings list. `--json` produces machine-readable.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import Mode, validate_tree


def main(argv: list = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m validators",
        description="DIB-System validators",
    )
    parser.add_argument("tree_root", help="path to the DIB tree root")
    parser.add_argument(
        "--mode",
        choices=[m.value for m in Mode],
        default=Mode.LEVEL_3PLUS.value,
        help="validation mode (default: level_3plus)",
    )
    parser.add_argument(
        "--ignore",
        default="",
        help="comma-separated FM numbers to skip (e.g., --ignore=58,64)",
    )
    parser.add_argument("--json", action="store_true", help="emit JSON output")
    parser.add_argument(
        "--forests-yaml",
        default=None,
        help="override forests.yaml path",
    )

    args = parser.parse_args(argv)

    tree_root = Path(args.tree_root).expanduser().resolve()
    if not tree_root.exists():
        print(f"error: tree root does not exist: {tree_root}", file=sys.stderr)
        return 1

    mode = Mode(args.mode)
    ignore = set()
    if args.ignore:
        for n in args.ignore.split(","):
            try:
                ignore.add(int(n.strip()))
            except ValueError:
                pass
    forests_yaml_path = Path(args.forests_yaml).expanduser().resolve() if args.forests_yaml else None

    findings = validate_tree(
        tree_root=tree_root,
        mode=mode,
        forests_yaml_path=forests_yaml_path,
        ignore=ignore,
    )

    if args.json:
        out = []
        for f in findings:
            out.append({
                "fm": f.fm,
                "severity": f.severity.value,
                "path": str(f.path),
                "message": f.message,
                "mode_dependent": f.mode_dependent,
                "mode_default": f.mode_default.value,
                "sub_case": f.sub_case,
                "extra": f.extra,
            })
        print(json.dumps(out, indent=2))
    else:
        if not findings:
            print(f"# validators report — {tree_root}")
            print(f"# mode: {mode.value}")
            print("# findings: 0 (clean)")
        else:
            print(f"# validators report — {tree_root}")
            print(f"# mode: {mode.value}")
            print(f"# findings: {len(findings)}")
            for f in findings:
                line = f"  [FM {f.fm}"
                if f.sub_case:
                    line += f"/{f.sub_case}"
                line += f"] {f.severity.value.upper():<10} {f.path} — {f.message}"
                print(line)

    # Exit code: 0 if clean OR only WARN/INFO; non-zero if any FAIL_HARD
    from .core import Severity
    has_fail = any(f.severity == Severity.FAIL_HARD for f in findings)
    return 1 if has_fail else 0


if __name__ == "__main__":
    sys.exit(main())
