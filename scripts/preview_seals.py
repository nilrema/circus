#!/usr/bin/env python3
"""Look at the seals: render a sprite to a PNG sheet, or export a flat SVG sheet.

    python3 scripts/preview_seals.py                          # assets/seals.svg -> seal-preview.png
    python3 scripts/preview_seals.py --svg seal-preview.svg   # flat SVG you can open or import
    python3 scripts/preview_seals.py --ids seal-star-8 --size 320
    python3 scripts/preview_seals.py --sprite candidates.svg --out candidates.png

    # one standalone file per seal, named like the ones in assets/CircusSeals/
    python3 scripts/preview_seals.py --out "" --ids seal-star-8 --export assets/CircusSeals

Two output formats, because they answer different questions:

    PNG   fastest to eyeball; uses the non-zero winding rule, which is what SVG
          does by default and what these self-overlapping paths need.
    SVG   a flat contact sheet of real <path> elements — opens directly in a
          browser and imports into Figma/Illustrator, which is what a sprite of
          <symbol>s cannot do (a symbol renders only when something <use>s it).

Nothing here ships to the site. Needs Pillow and numpy for the PNG only.
"""

import argparse
import math
import re
from pathlib import Path

import add_seal

ROOT = Path(__file__).resolve().parent.parent
FILL_HEX = "#d32f2f"      # --l-accent
STROKE_HEX = "#000000"
FILL = (211, 47, 47)
STROKE = (0, 0, 0)
STROKE_WIDTH = 12         # in the 1000-unit seal box, as in styles.css


def symbols(sprite_text):
    """Every <symbol> as {id, d, points, wrapper, rotation, star}."""
    found = []
    for seal_id, body in re.findall(
        r'<symbol id="([^"]+)" viewBox="0 0 1000 1000">(.*?)</symbol>', sprite_text, re.S
    ):
        d = re.search(r' d="([^"]+)"', body).group(1)
        scales = [float(v) for v in re.findall(r"scale\(([-\d.]+)\)", body)]
        found.append({
            "id": seal_id,
            "d": d,
            "points": add_seal.path_points(d),
            "wrapper": scales[0] if scales else 1.0,
            "rotation": float(re.search(r"rotate\(([-\d.]+)\)", body).group(1)),
            "star": scales[1] if len(scales) > 1 else 1.0,
        })
    return found


def place(point, wrapper, rotation, scale):
    x, y = point[0] * scale, point[1] * scale
    angle = math.radians(rotation)
    x, y = x * math.cos(angle) - y * math.sin(angle), x * math.sin(angle) + y * math.cos(angle)
    x, y = x + 500, y + 500
    return 500 + wrapper * (x - 500), 500 + wrapper * (y - 500)


def placed(symbol):
    """The seal outline in its 0..1000 box, transformations applied."""
    return [
        place(p, symbol["wrapper"], symbol["rotation"], symbol["star"])
        for p in symbol["points"]
    ]


# ---------------------------------------------------------------- PNG


def fill_mask(polygon, size):
    """Non-zero winding fill, which is what SVG does by default."""
    import numpy as np

    mask = np.zeros((size, size), dtype=bool)
    edges = list(zip(polygon, polygon[1:] + polygon[:1]))
    ys = [p[1] for p in polygon]
    for row in range(max(0, int(min(ys))), min(size, int(max(ys)) + 1)):
        y = row + 0.5
        crossings = []
        for (x1, y1), (x2, y2) in edges:
            if (y1 <= y < y2) or (y2 <= y < y1):
                crossings.append((x1 + (y - y1) / (y2 - y1) * (x2 - x1), 1 if y2 > y1 else -1))
        crossings.sort()
        winding = 0
        for index, (x, direction) in enumerate(crossings):
            if winding != 0 and index:
                start = max(0, int(round(crossings[index - 1][0])))
                end = min(size, int(round(x)))
                if end > start:
                    mask[row, start:end] = True
            winding += direction
    return mask


def render_png_tile(symbol, size, supersample=3):
    import numpy as np
    from PIL import Image, ImageDraw

    big = size * supersample
    box = [(p[0] * big / 1000, p[1] * big / 1000) for p in placed(symbol)]
    mask = fill_mask(box, big)
    layer = np.zeros((big, big, 3), dtype=np.uint8)
    layer[:] = (255, 255, 255)
    layer[mask] = FILL
    image = Image.fromarray(layer).resize((size, size), Image.LANCZOS)
    ImageDraw.Draw(image).line(
        [(p[0] * size / 1000, p[1] * size / 1000) for p in placed(symbol)]
        + [(box[0][0] * size / big, box[0][1] * size / big)],
        fill=STROKE,
        width=max(1, round(STROKE_WIDTH * size / 1000)),
        joint="curve",
    )
    return image


def write_png(entries, path, size, cols, labels=True):
    from PIL import Image, ImageDraw

    cols = min(cols, len(entries))
    rows = math.ceil(len(entries) / cols)
    sheet = Image.new("RGB", (cols * size, rows * size), "white")
    draw = ImageDraw.Draw(sheet)
    for index, symbol in enumerate(entries):
        left, top = (index % cols) * size, (index // cols) * size
        sheet.paste(render_png_tile(symbol, size), (left, top))
        draw.rectangle([left, top, left + size - 1, top + size - 1], outline=(220, 220, 220))
        if labels:
            draw.text((left + 4, top + 2), symbol["id"].replace("seal-", ""), fill=(0, 0, 0))
    sheet.save(path)
    return f"{path} — {len(entries)} seals ({cols}x{rows} at {size}px)"


# ---------------------------------------------------------------- SVG


def write_svg(entries, path, size, cols, gap=12, labels=True):
    """Flat sheet: real paths, so it opens in a browser or a design tool."""
    cols = min(cols, len(entries))
    rows = math.ceil(len(entries) / cols)
    width = cols * size + (cols + 1) * gap
    height = rows * (size + (18 if labels else 0)) + (rows + 1) * gap
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
    ]
    for index, symbol in enumerate(entries):
        col, row = index % cols, index // cols
        x = gap + col * (size + gap)
        y = gap + row * (size + 18 + gap)
        parts.append(f'<g transform="translate({x} {y})">')
        parts.append(f'<rect width="{size}" height="{size}" fill="#ffffff" stroke="#e6e6e6"/>')
        parts.append(f'<g transform="scale({size / 1000:.6f})">')
        parts.append(
            f'<g transform="translate(500 500) scale({symbol["wrapper"]}) translate(-500 -500)">'
        )
        parts.append(f'<g transform="translate(500, 500) rotate({symbol["rotation"]})">')
        parts.append(f'<g transform="scale({symbol["star"]})">')
        parts.append(
            f'<path d="{symbol["d"]}" fill="{FILL_HEX}" stroke="{STROKE_HEX}" '
            f'stroke-width="{STROKE_WIDTH}" stroke-linejoin="round"/>'
        )
        parts.append("</g></g></g></g></g>")
        if labels:
            parts.append(
                f'<text x="{x + 4}" y="{y + size + 13}" font-family="monospace" '
                f'font-size="12" fill="#000000">{symbol["id"].replace("seal-", "")}</text>'
            )
    parts.append("</svg>")
    Path(path).write_text("\n".join(parts) + "\n")
    return f"{path} — {len(entries)} seals ({cols}x{rows}, flat paths, opens standalone)"


# ---------------------------------------------------------------- standalone files


def write_standalone(entries, directory, force=False):
    """One <svg> per seal, in the same form as the files in assets/CircusSeals/.

    Same recipe the folder already uses: make_seal's own export (no 1.22 wrapper —
    that only gets added when a seal is inlined into a page), seal-november-1
    becoming november-1.svg.
    """
    import make_seal

    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    written, skipped = [], []
    for symbol in entries:
        name = symbol["id"].removeprefix("seal-") + ".svg"
        path = target / name
        if path.exists() and not force:
            skipped.append(name)
            continue
        path.write_text(make_seal.build_svg(symbol["d"], symbol["rotation"], symbol["star"]))
        written.append(name)
    return written, skipped


# ---------------------------------------------------------------- cli


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sprite", default=str(ROOT / "assets" / "seals.svg"))
    parser.add_argument("--out", default=str(ROOT / "seal-preview.png"), help="PNG contact sheet ('' to skip)")
    parser.add_argument("--svg", default="", help="also write a flat, self-contained SVG sheet here")
    parser.add_argument("--size", type=int, default=200, help="pixel size of each tile")
    parser.add_argument("--cols", type=int, default=5)
    parser.add_argument("--ids", nargs="*", help="only these symbol ids")
    parser.add_argument("--export", default="", metavar="DIR", help="write one standalone .svg per seal into DIR")
    parser.add_argument("--force", action="store_true", help="overwrite files that already exist in --export")
    parser.add_argument("--no-labels", dest="labels", action="store_false", help="omit the tile captions")
    args = parser.parse_args()

    entries = symbols(Path(args.sprite).read_text())
    if args.ids:
        entries = [e for e in entries if e["id"] in args.ids]
    if not entries:
        raise SystemExit("no symbols found")
    if not args.out and not args.svg and not args.export:
        raise SystemExit("nothing to write — pass --out, --svg and/or --export")

    if args.out:
        print("wrote " + write_png(entries, args.out, args.size, args.cols, args.labels))
    if args.svg:
        print("wrote " + write_svg(entries, args.svg, args.size, args.cols, labels=args.labels))
    if args.export:
        written, skipped = write_standalone(entries, args.export, args.force)
        if written:
            print(f"exported {len(written)} seals to {args.export}: {' '.join(written)}")
        if skipped:
            print(f"left alone (already there, use --force): {' '.join(skipped)}")


if __name__ == "__main__":
    main()
