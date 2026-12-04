#!/usr/bin/env python3
"""Animated README previews: docs/<variant>.gif, the three shapes at 96 px on dark and light, one loop.

    build/.venv/bin/python tools/make_previews.py [VARIANT...]      (needs rsvg-convert, Pillow)
"""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contact_sheet, generate

FRAMES, SIZE, PAD = 12, 96, 10
BG = [(24, 24, 28), (236, 236, 232)]

def preview(variant):
    _, _, shapes = generate.VARIANTS[variant]
    frames = []
    for i in range(FRAMES):
        img = Image.new("RGB", (PAD + len(shapes) * (SIZE + PAD), 2 * (SIZE + PAD) + PAD - PAD), BG[0])
        d = ImageDraw.Draw(img); d.rectangle([0, SIZE + PAD, img.width, img.height], fill=BG[1])
        for row, bg in enumerate(BG):
            for col, name in enumerate(shapes):
                svg = generate.shape_svg(variant, name, i * generate.XLOOP_MS / FRAMES, generate.XFILL_PERIOD, SIZE)
                cell = Image.new("RGBA", (SIZE, SIZE), bg + (255,)); cell.alpha_composite(contact_sheet.render(svg, SIZE))
                img.paste(cell.convert("RGB"), (PAD + col * (SIZE + PAD), PAD // 2 + row * (SIZE + PAD)))
        frames.append(img.quantize(colors=48, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", variant + ".gif")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=round(generate.XLOOP_MS / FRAMES), loop=0, optimize=True)
    print(out, os.path.getsize(out) // 1024, "KiB")

if __name__ == "__main__":
    for v in sys.argv[1:] or ["cat", "dog", "cat-reticle", "dog-reticle"]:
        preview(v)
