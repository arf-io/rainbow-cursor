#!/usr/bin/env python3
"""Where does the cursor point? Numeric and visual check of the hotspot against the rendered alpha.

    build/.venv/bin/python tools/hotspot_check.py [VARIANT ...] [--size 128] [--large OUTDIR]

For each variant and shape (default, pointer) the paw is rendered at --size px (without any crosshair) and the
top-most and left-most pixels with alpha >= 250 (the opaque rainbow ring) and with alpha > 0 (including the 45 %
dark halo) are found; the distance from the hotspot is printed (pixel edges; hotspot = hx * size). For the
reticle variants the hotspot is the crosshair centre, the paw tip sits diagonally off it, so the table also gives
the paw tip's offset and checks that no pixel of the paw is in the row or column of the crosshair arms. --large
writes OUTDIR/<variant>-<shape>-512.png (the animated frame at phase 0, hotspot and its row and column marked).
Needs rsvg-convert and Pillow.
"""
import argparse, io, os, subprocess, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import generate

def render(svg, size):
    png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)], input=svg.encode(),
                         capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(png)).convert("RGBA")

def extremes(alpha, size, thr):
    px = alpha.load()
    pts = [(x, y) for y in range(size) for x in range(size) if px[x, y] >= thr]
    ymin = min(y for _, y in pts); xmin = min(x for x, _ in pts)
    return xmin, ymin, [x for x, y in pts if y == ymin], [y for x, y in pts if x == xmin]

def paw_only(variant, role, t=0):
    """The shape's frame without crosshair (same path as the full-detail shape)."""
    path, _, _, centre, _ = generate.VARIANTS[variant][2][role]
    return generate.frame_svg(path, centre, t, generate.XFILL_PERIOD)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variants", nargs="*", default=["cat", "dog", "cat-reticle", "dog-reticle"])
    ap.add_argument("--size", type=int, default=128)
    ap.add_argument("--large", metavar="OUTDIR")
    a = ap.parse_args()
    S = a.size
    print(f"hotspot vs rendered alpha at {S} px (distances in px; + = the pixel edge lies up/left of the hotspot)")
    print(f"{'shape':<22}{'hotspot':>14} | {'ring(a>=250): top  left':>26} | {'incl. halo(a>0): top  left':>28} | note")
    for v in a.variants:
        shapes = generate.VARIANTS[v][2]
        for role in ("default", "pointer"):
            _, hx, hy, _, _ = shapes[role]
            hxp, hyp = hx * S, hy * S
            alpha = render(paw_only(v, role), S).getchannel("A")
            row = []
            for thr in (250, 1):
                xmin, ymin, topx, lefty = extremes(alpha, S, thr)
                row.append((hyp - ymin, hxp - xmin, (min(topx), max(topx)), (min(lefty), max(lefty))))
            note = ""
            if v.endswith("reticle"):
                # tip of the paw relative to the crosshair centre, and clearance of the arms' row/column
                note = f"paw tip {-row[0][1]:.1f},{-row[0][0]:.1f} px from the crosshair centre"
            if v.endswith("reticle"):
                from paws import RETICLE
                ret = render('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">'
                             + generate.reticle_svg(RETICLE, 0) + "</svg>", S).getchannel("A")
                pa = alpha.load(); ra = ret.load()
                both = sum(1 for y in range(S) for x in range(S) if pa[x, y] and ra[x, y])
                rb = ret.getbbox()
                note += f"; crosshair spans px {rb}, pixels where paw and crosshair overlap: {both}, alpha of the four pixels around the centre: {[ra[int(hxp) + i, int(hyp) + j] for i in (-1, 0) for j in (-1, 0)]}"
            print(f"{v + '/' + role:<22}{f'({hxp:.1f},{hyp:.1f})':>14} | {row[0][0]:>12.1f} {row[0][1]:>8.1f} | "
                  f"{row[1][0]:>14.1f} {row[1][1]:>12.1f} | {note}")
            print(f"{'':<22}{'':>14}   top row spans x {row[0][2]}, left column spans y {row[0][3]} (ring)")
            if a.large:
                os.makedirs(a.large, exist_ok=True)
                svg = generate.shape_svg(v, role, 0, generate.XFILL_PERIOD)
                im = Image.new("RGBA", (512, 512), (24, 24, 28, 255)); im.alpha_composite(render(svg, 512))
                d = ImageDraw.Draw(im); k = 512 / 256
                d.line([0, hy * 512, 512, hy * 512], fill=(255, 255, 255, 110)); d.line([hx * 512, 0, hx * 512, 512], fill=(255, 255, 255, 110))
                r = 7; d.ellipse([hx * 512 - r, hy * 512 - r, hx * 512 + r, hy * 512 + r], outline=(255, 40, 40), width=2)
                im.convert("RGB").save(os.path.join(a.large, f"{v}-{role}-512.png"))

if __name__ == "__main__":
    main()
