#!/usr/bin/env python3
"""Contact sheets: every shape of a variant at 24..128 px on dark and light, hotspot marked.

    build/.venv/bin/python tools/contact_sheet.py VARIANT OUT.png [--phase SECONDS] [--scale N]
Needs rsvg-convert and Pillow. --scale enlarges the whole sheet (nearest neighbour) to inspect pixels.
"""
import argparse, io, os, subprocess, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import generate

SIZES = (24, 32, 48, 64, 96, 128)

def render(svg, size):
    png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")

def sheet(variant, phase_s, sizes=SIZES):
    theme, _, shapes = generate.VARIANTS[variant]
    pad, label = 14, 0
    colw = [s + pad for s in sizes]
    W = sum(colw) + pad
    rowh = sizes[-1] + pad
    rows = [(role, bg) for role in shapes for bg in ((24, 24, 28), (236, 236, 232))]
    img = Image.new("RGB", (W, rowh * len(rows) + pad), (128, 128, 128))
    d = ImageDraw.Draw(img)
    for r, (role, bg) in enumerate(rows):
        y0 = pad // 2 + r * rowh
        d.rectangle([0, y0, W, y0 + rowh - 1], fill=bg)
        _, hx, hy, _, _ = shapes[role]
        x = pad
        for size in sizes:
            svg = generate.shape_svg(variant, role, phase_s * 1000, generate.XFILL_PERIOD, size)
            cell = Image.new("RGBA", (size, size), bg + (255,))
            cell.alpha_composite(render(svg, size))
            img.paste(cell.convert("RGB"), (x, y0 + (rowh - size) // 2))
            hxp, hyp = round(hx * size), round(hy * size)
            ox, oy = x + hxp, y0 + (rowh - size) // 2 + hyp
            d.line([ox - 4, oy, ox + 4, oy], fill=(255, 0, 0)); d.line([ox, oy - 4, ox, oy + 4], fill=(255, 0, 0))
            x += size + pad
    return img

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("variant", choices=list(generate.VARIANTS))
    ap.add_argument("out")
    ap.add_argument("--phase", type=float, default=0.0)
    ap.add_argument("--sizes", default=",".join(map(str, SIZES)), help="comma list of pixel sizes")
    ap.add_argument("--scale", type=int, default=1)
    a = ap.parse_args()
    im = sheet(a.variant, a.phase, tuple(int(v) for v in a.sizes.split(",")))
    if a.scale > 1: im = im.resize((im.width * a.scale, im.height * a.scale), Image.NEAREST)
    im.save(a.out)
    print(a.out, im.size)
