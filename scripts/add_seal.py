#!/usr/bin/env python3
"""Append a new seal <symbol> to assets/seals.svg.

    python3 scripts/add_seal.py --id seal-star-8 --points 5 --outer 245 --inner 95 \
        --outer-handle -30 -60 --inner-handle 30 40 --rotation 12

The star geometry comes from make_seal.py; this only wraps it in the
`<symbol id="…" viewBox="0 0 1000 1000">` form that build.py inlines into a page,
using the same transform stack as the original exports. Nothing is drawn until an
edition JSON names the id.

By default the scale is computed so the seal fills a consistent radius inside the
1000-unit box (`--fit`), which keeps a set of seals looking like one family. Pass
`--scale` to pin it instead.
"""

import argparse
import math
import re
import sys
from pathlib import Path

import make_seal

ROOT = Path(__file__).resolve().parent.parent
SPRITE = ROOT / "assets" / "seals.svg"


def path_points(d, steps=24):
    """Every node and a flattened sample of the curve, as (x, y) floats."""
    numbers = [float(n) for n in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)]
    start = (numbers[0], numbers[1])
    points = [start]
    current = start
    rest = numbers[2:]
    for i in range(0, len(rest), 6):
        c1 = (rest[i], rest[i + 1])
        c2 = (rest[i + 2], rest[i + 3])
        end = (rest[i + 4], rest[i + 5])
        for step in range(1, steps + 1):
            t = step / steps
            u = 1 - t
            points.append((
                u**3 * current[0] + 3 * u**2 * t * c1[0] + 3 * u * t**2 * c2[0] + t**3 * end[0],
                u**3 * current[1] + 3 * u**2 * t * c1[1] + 3 * u * t**2 * c2[1] + t**3 * end[1],
            ))
        current = end
    return points


def max_radius(points, rotation):
    """Furthest sample from the centre, after rotation, before the 1.22 wrapper."""
    angle = math.radians(rotation)
    cos, sin = math.cos(angle), math.sin(angle)
    return max(math.hypot(x * cos - y * sin, x * sin + y * cos) for x, y in points)


def build_symbol(seal_id, path, rotation, scale, wrapper=1.22):
    """Same nesting as the seals exported from the original generator."""
    return (
        f'<symbol id="{seal_id}" viewBox="0 0 1000 1000">'
        f'<g transform="translate(500 500) scale({make_seal.fmt(wrapper)}) translate(-500 -500)">'
        f'<g transform="translate(500, 500) rotate({make_seal.fmt(rotation)})">'
        f'<g transform="scale({make_seal.fmt(scale)})">'
        f'<g transform="rotate(0) scale(1)">'
        f'<path d="{path}"/></g></g></g></g></symbol>'
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--id", required=True, help="symbol id, e.g. seal-star-8")
    parser.add_argument("--points", type=int, default=10, help="outer points (default 10)")
    parser.add_argument("--outer", type=float, default=230)
    parser.add_argument("--inner", type=float, default=126.5)
    parser.add_argument("--outer-handle", type=float, nargs=2, default=(-79.76, -109.78), metavar=("RAD", "TAN"))
    parser.add_argument("--inner-handle", type=float, nargs=2, default=(175.75, 181.99), metavar=("RAD", "TAN"))
    parser.add_argument("--rotation", type=float, default=0)
    parser.add_argument("--scale", type=float, default=None, help="pin the scale instead of fitting")
    parser.add_argument("--fit", type=float, default=340, help="radius to fill before the 1.22 wrapper")
    parser.add_argument("--print", dest="show", action="store_true", help="print the symbol, do not write it")
    args = parser.parse_args()

    if not re.fullmatch(r"seal-[a-z0-9-]+", args.id):
        raise SystemExit("id must look like seal-lowercase-dashes")
    if not 3 <= args.points <= 20:
        raise SystemExit("points must be between 3 and 20")
    if args.inner >= args.outer:
        raise SystemExit("inner radius must be smaller than outer")

    sprite = SPRITE.read_text()
    if f'id="{args.id}"' in sprite:
        raise SystemExit(f"{args.id} is already in assets/seals.svg")

    path = make_seal.build_path(args.outer, args.inner, tuple(args.outer_handle), tuple(args.inner_handle), args.points)
    radius = max_radius(path_points(path), args.rotation)
    scale = args.scale if args.scale is not None else args.fit / radius
    symbol = build_symbol(args.id, path, args.rotation, scale)

    extent = radius * scale * 1.22
    if extent > 495:
        raise SystemExit(f"seal would overflow the viewBox (radius {extent:.0f}) — lower --fit")

    if args.show:
        print(symbol)
        return

    SPRITE.write_text(sprite.replace("</svg>\n", symbol + "\n</svg>\n"))
    print(f"added {args.id}: {args.points} points, scale {scale:.4f}, drawn radius {extent:.0f}/500")


if __name__ == "__main__":
    main()
