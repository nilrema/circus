#!/usr/bin/env python3
"""Build the browser-tab icon from a seal.

    python3 scripts/make_icons.py                      # from assets/CircusSeals/star-4.svg
    python3 scripts/make_icons.py --seal assets/CircusSeals/star-10.svg
    python3 scripts/make_icons.py --preview seal-icons.png

Writes three files from one piece of artwork:

    assets/favicon.svg          the seal, inset, with a heavier outline than the
                                edition seals, because this is drawn at 16-32px
    assets/favicon.ico          16, 32 and 48px entries, for browsers that ignore
                                an SVG icon
    assets/apple-touch-icon.png 180px on an opaque background, for iOS home screens

The seal in assets/CircusSeals/ is 1000 units wide with a 12-unit outline — at
16px that is 0.19px, i.e. invisible. That one proportion is what this script
fixes: the outline is thickened to land near a device pixel at 16px, the artwork
is inset 8% so its points don't touch the edge of the tab, and the fill uses the
site accent bold enough to survive the size.

build.py hashes favicon.svg into the asset version, so a new icon busts the
browser cache on its own.
"""

import argparse
import re
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

import add_seal
import preview_seals

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
DEFAULT_SEAL = ASSETS / "CircusSeals" / "star-4.svg"

INSET = 0.92              # artwork spans 84% of the icon box
HAIRLINE = 6              # path units: invisible at 16px, gives definition when large
# An outline helps at 48px and up, and ruins 16px: there the stroke eats the gaps
# between the star's points and the tab icon becomes a dark speck instead of a rosette.
RASTER_OUTLINE = {16: 0, 32: 0, 48: 1}   # px, per icon size
APPLE_OUTLINE = 3


def read_seal(path):
    """Path data, rotation and scale out of a standalone seal SVG."""
    text = Path(path).read_text()
    d = re.search(r' d="([^"]+)"', text).group(1)
    rotations = [float(v) for v in re.findall(r"rotate\(([-\d.]+)\)", text)]
    scales = [float(v) for v in re.findall(r"scale\(([-\d.]+)\)", text)]
    if not rotations or not scales:
        raise SystemExit(f"{path}: no rotate()/scale() transform found")
    return d, rotations[0], scales[0]


def outline_points(path_data, rotation):
    """The seal outline in a 0..1000 box, inset, with the scale that produced it."""
    raw = add_seal.path_points(path_data)
    scale = (500 * INSET) / add_seal.max_radius(raw, rotation)
    return [preview_seals.place(p, 1.0, rotation, scale) for p in raw], scale


def write_svg(path, path_data, rotation, scale, stroke, accent):
    body = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">\n'
        "    <style>\n"
        "        .outline { stroke: #000000; }\n"
        "        @media (prefers-color-scheme: dark) { .outline { stroke: #f0f0f0; } }\n"
        "    </style>\n"
        f'    <g transform="translate(500 500) rotate({rotation}) scale({scale:.4f})">\n'
        f'        <path class="outline" d="{path_data}" fill="{accent}" '
        f'stroke-width="{stroke:.1f}" stroke-linejoin="round"/>\n'
        "    </g>\n"
        "</svg>\n"
    )
    Path(path).write_text(body)
    return len(body)


def render(outline, size, stroke_px, fill, stroke, background, supersample=4):
    """One raster icon: non-zero fill, then a stroked outline, at `size` px."""
    big = size * supersample
    box = [(x * big / 1000, y * big / 1000) for x, y in outline]
    mask = preview_seals.fill_mask(box, big)

    layer = np.zeros((big, big, 4), dtype=np.uint8)
    layer[:, :, :3] = background
    layer[:, :, 3] = 255
    layer[mask, :3] = fill

    image = Image.fromarray(layer, mode="RGBA").resize((size, size), Image.LANCZOS)
    if stroke_px > 0:
        points = [(x * size / 1000, y * size / 1000) for x, y in outline]
        ImageDraw.Draw(image).line(
            points + [points[0]],
            fill=stroke + (255,),
            width=max(1, round(stroke_px)),
            joint="curve",
        )
    return image


def write_ico(path, images):
    """A .ico holding PNG-compressed entries — no BMP packing needed."""
    blobs = []
    for index, image in enumerate(images):
        temp = Path(path).with_suffix(f".{index}.tmp.png")
        image.save(temp, format="PNG", optimize=True)
        blobs.append(temp.read_bytes())
        temp.unlink()

    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    entries = b""
    for image, blob in zip(images, blobs):
        side = image.width if image.width < 256 else 0
        entries += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(blob), offset)
        offset += len(blob)
    Path(path).write_bytes(header + entries + b"".join(blobs))
    return [f"{image.width}x{image.height}" for image in images]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seal", default=str(DEFAULT_SEAL), help="standalone seal SVG to use")
    parser.add_argument("--accent", default="#d32f2f", help="fill colour (the site accent)")
    parser.add_argument("--background", default="#ffffff", help="background behind the raster icons")
    parser.add_argument("--preview", default="", help="also write a strip of the rendered sizes here")
    args = parser.parse_args()

    path_data, rotation, _ = read_seal(args.seal)
    outline, scale = outline_points(path_data, rotation)

    accent = tuple(int(args.accent.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    background = tuple(int(args.background.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    black = (0, 0, 0)
    sizes = sorted(RASTER_OUTLINE)

    def raster(side, width=None):
        return render(outline, side, RASTER_OUTLINE[side] if width is None else width,
                      accent, black, background)

    written = write_svg(ASSETS / "favicon.svg", path_data, rotation, scale, HAIRLINE, args.accent)
    print(f"wrote assets/favicon.svg ({written} bytes; {HAIRLINE}-unit hairline = "
          f"{HAIRLINE * 16 / 1000:.2f}px at 16px; artwork scaled {scale:.2f}x, "
          f"inset {round((1 - INSET) * 100)}%)")

    print("wrote assets/favicon.ico (" + ", ".join(
        write_ico(ASSETS / "favicon.ico", [raster(side) for side in sizes])) + ")")

    raster(180, APPLE_OUTLINE).save(ASSETS / "apple-touch-icon.png", optimize=True)
    print("wrote assets/apple-touch-icon.png (180x180, opaque)")

    if args.preview:
        strip = [raster(side) for side in sizes] + [raster(180, APPLE_OUTLINE)]
        gap, pad = 12, 12
        width = sum(i.width for i in strip) + gap * (len(strip) - 1) + pad * 2
        height = max(i.height for i in strip) + pad * 2
        sheet = Image.new("RGB", (width, height), (238, 238, 238))
        left = pad
        for image in strip:
            sheet.paste(image, (left, pad), image)
            left += image.width + gap
        sheet.resize((width * 2, height * 2), Image.NEAREST).save(args.preview)
        print(f"wrote {args.preview} (16, 32, 48, 180 — shown at 2x)")

    return 0


if __name__ == "__main__":
    sys.exit(main())
