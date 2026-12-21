"""Command-line entry point; all story-specific inputs come from JSON."""

import argparse
import sys
from pathlib import Path

from .pipeline import preflight, render


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("render", "validate"):
        sub = commands.add_parser(command)
        sub.add_argument("script_file", nargs="?", help="JSON path, or filename under script/")
        sub.add_argument("--script", dest="script_option", help="Alternative to positional script_file")
        sub.add_argument("--visual-only", action="store_true",
                         help="Explicit silent preview; do not require or generate audio")
        if command == "render":
            sub.add_argument("--output-root", type=Path, help="Override the outputs/ directory")
    args = parser.parse_args(argv)
    if bool(args.script_file) == bool(args.script_option):
        parser.error("Provide exactly one script filename, positionally or with --script.")
    path = Path(args.script_file or args.script_option)
    if not path.is_file() and path.parent == Path("."):
        path = Path("script") / path
    try:
        if args.visual_only:
            print("VISUAL-ONLY: audio is excluded; this is not the final voiced video.", file=sys.stderr)
        if args.command == "validate":
            preflight(path, args.visual_only)
            print(f"Valid: {path}")
        else:
            target = render(path, args.visual_only, args.output_root)
            print(target)
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
