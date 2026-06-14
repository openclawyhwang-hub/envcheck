"""CLI entry point for envcheck."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .scanner import scan


def _format_human(result) -> str:
    lines = []
    lines.append("envcheck — environment variable drift report")
    lines.append("=" * 50)
    lines.append(f"Declared: {len(result.declared)}    Used: {len(result.used)}")
    lines.append("")

    if result.ok:
        lines.append(f"✅ OK ({len(result.ok)})")
        for v in sorted(result.ok):
            lines.append(f"  {v}")
        lines.append("")

    if result.undeclared:
        lines.append(f"❌ UNDECLARED — used in code but missing from .env ({len(result.undeclared)})")
        for v in sorted(result.undeclared):
            locs = ", ".join(result.used_locations.get(v, [])[:3])
            lines.append(f"  {v}    (e.g. {locs})")
        lines.append("")

    if result.unused:
        lines.append(f"⚠️  UNUSED — declared but never referenced ({len(result.unused)})")
        for v in sorted(result.unused):
            locs = ", ".join(result.declared_locations.get(v, [])[:3])
            lines.append(f"  {v}    (e.g. {locs})")
        lines.append("")

    if not (result.undeclared or result.unused):
        lines.append("No drift detected. 🎉")
    return "\n".join(lines)


def _format_json(result) -> str:
    return json.dumps(
        {
            "declared": sorted(result.declared),
            "used": sorted(result.used),
            "ok": sorted(result.ok),
            "undeclared": sorted(result.undeclared),
            "unused": sorted(result.unused),
            "used_locations": {k: sorted(v) for k, v in result.used_locations.items()},
            "declared_locations": {k: sorted(v) for k, v in result.declared_locations.items()},
        },
        indent=2,
        sort_keys=True,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="envcheck",
        description="Detect drift between declared and used environment variables.",
    )
    parser.add_argument(
        "path", nargs="?", default=".",
        help="Project root to scan (default: current directory)",
    )
    parser.add_argument(
        "--json", dest="as_json", action="store_true",
        help="Emit machine-readable JSON instead of a human table",
    )
    parser.add_argument(
        "--quiet", "-q", action="store_true",
        help="Suppress output; exit code only (0=clean, 1=drift, 2=error)",
    )

    args = parser.parse_args(argv)

    try:
        result = scan(Path(args.path))
    except (FileNotFoundError, NotADirectoryError) as e:
        print(f"envcheck: error: {e}", file=sys.stderr)
        return 2

    if not args.quiet:
        out = _format_json(result) if args.as_json else _format_human(result)
        print(out)

    return 1 if (result.undeclared or result.unused) else 0


if __name__ == "__main__":
    sys.exit(main())
