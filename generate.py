#!/usr/bin/env python3
"""Generate the 'oklch-halo' animated hyprcursor theme.

Fill: translucent (alpha 0.5) OKLCH hue that walks the wheel once a minute.
Outline: a conic OKLCH rainbow that spins at 6 rpm (one turn every 10 s).
One 60 s loop = FRAMES frames; both motions line up seamlessly at the seam.
"""
import argparse, math, os, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

FRAMES = int(os.environ.get("FRAMES", 360))   # 6 fps over 60 s
LOOP_MS = 60_000
FILL_PERIOD, RING_PERIOD = 60_000, 10_000      # ms per revolution
WEDGES = 90
NAME = "oklch-halo"

def oklch_to_srgb(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    r = 4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_
    g = -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_
    bl = -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_
    return r, g, bl

def hexcolor(L, C, h):
    # Reduce chroma until the colour fits sRGB, keeping hue and lightness.
    for _ in range(40):
        rgb = oklch_to_srgb(L, C, h)
        if all(-1e-4 <= c <= 1 + 1e-4 for c in rgb): break
        C *= 0.95
    enc = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
    return "#" + "".join(f"{round(max(0, min(1, enc(c))) * 255):02x}" for c in rgb)

SHAPES = {
    # name: (path, hotspot_x, hotspot_y, ring centre, overrides)
    "default": ("M28 18 L28 214 L76 168 L108 240 L146 224 L114 154 L182 154 Z", 28/256, 18/256, (90, 140),
        ["left_ptr", "arrow", "top_left_arrow", "context-menu", "help", "progress", "wait", "watch",
         "left_ptr_watch", "half-busy", "copy", "alias", "no-drop", "not-allowed", "crossed_circle",
         "move", "all-scroll", "fleur", "grab", "grabbing", "dnd-move", "dnd-copy", "dnd-link",
         "cell", "crosshair", "cross", "tcross", "vertical-text", "zoom-in", "zoom-out",
         "col-resize", "row-resize", "e-resize", "w-resize", "n-resize", "s-resize", "ne-resize",
         "nw-resize", "se-resize", "sw-resize", "ew-resize", "ns-resize", "nesw-resize", "nwse-resize",
         "sb_h_double_arrow", "sb_v_double_arrow", "size_hor", "size_ver", "size_bdiag", "size_fdiag",
         "top_side", "bottom_side", "left_side", "right_side", "top_left_corner", "top_right_corner",
         "bottom_left_corner", "bottom_right_corner", "X_cursor", "right_ptr", "center_ptr"]),
    "pointer": ("M98 30 C98 14 128 14 128 30 L128 112 C128 98 156 98 156 112 L156 120 C156 106 182 106 182 120 "
                "L182 128 C182 116 208 116 208 130 L208 180 C208 220 184 244 144 244 L126 244 C102 244 86 232 74 212 "
                "L36 150 C28 134 48 120 62 134 L98 170 Z", 113/256, 18/256, (140, 160),
        ["hand", "hand1", "hand2", "pointing_hand", "openhand", "link"]),
    "text": ("M84 22 H118 L128 32 L138 22 H172 V46 H142 V210 H172 V234 H138 L128 224 L118 234 H84 V210 H114 V46 H84 Z",
             0.5, 0.5, (128, 128), ["xterm", "ibeam", "vertical-text"]),
}

# XCursor target. Xcursor files are uncompressed and each client loads the whole
# nominal size, so the 60 s / 360 frame hyprcursor loop (23 MB at 128 px) is replaced
# by a 10 s loop = one ring turn. The fill hue then also turns once per loop (10 s
# instead of 60 s). 60 frames per ring turn is the same 6 degrees/frame as the
# hyprcursor build; the small sizes use 30 (12 degrees/frame).
XLOOP_MS = 10_000
XFILL_PERIOD = 10_000
XSIZES = {128: 60, 96: 30, 64: 30, 48: 30, 32: 30, 24: 30}   # nominal size: frames
# Extra names (all in Adwaita's cursors/) that hyprcursor does not override.
XEXTRA = {"default": ["all-resize", "bd_double_arrow", "fd_double_arrow", "cross_reverse",
                      "diamond_cross", "dnd-ask", "question_arrow", "left_ptr_help", "dnd-none"],
          "pointer": [], "text": []}
# Names listed under two shapes: the later shape wins.

def frame_svg(path, centre, t, fill_period=FILL_PERIOD):
    fill_h = 360 * t / fill_period
    spin = 360 * t / RING_PERIOD
    cx, cy = centre
    R = 400
    wedges = []
    step = 360 / WEDGES
    for i in range(WEDGES):
        a0, a1 = math.radians(i * step - 0.6), math.radians((i + 1) * step + 0.6)
        col = hexcolor(0.78, 0.17, i * step)
        wedges.append(f'<path d="M{cx} {cy} L{cx + R*math.cos(a0):.1f} {cy + R*math.sin(a0):.1f} '
                      f'L{cx + R*math.cos(a1):.1f} {cy + R*math.sin(a1):.1f} Z" fill="{col}"/>')
    fill = hexcolor(0.72, 0.16, fill_h)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
<defs><mask id="ring" maskUnits="userSpaceOnUse" x="0" y="0" width="256" height="256">
<path d="{path}" fill="none" stroke="#fff" stroke-width="12" stroke-linejoin="round"/></mask></defs>
<path d="{path}" fill="none" stroke="#000" stroke-opacity="0.45" stroke-width="18" stroke-linejoin="round"/>
<path d="{path}" fill="{fill}" fill-opacity="0.5"/>
<g mask="url(#ring)"><g transform="rotate({spin:.2f} {cx} {cy})">{"".join(wedges)}</g></g>
</svg>
'''

def build_xcursor(out):
    """Write <out>/xcursor/{cursors/,index.theme} (needs rsvg-convert and xcursorgen)."""
    root = os.path.join(out, "xcursor")
    shutil.rmtree(root, ignore_errors=True)
    cdir, tmp = os.path.join(root, "cursors"), os.path.join(root, ".png")
    os.makedirs(cdir); os.makedirs(tmp)
    jobs = []
    for name, (path, hx, hy, centre, _) in SHAPES.items():
        cfg = []
        for size, frames in XSIZES.items():
            delay = round(XLOOP_MS / frames)
            for i in range(frames):
                base = os.path.join(tmp, f"{name}-{size}-{i:03d}")
                with open(base + ".svg", "w") as f:
                    f.write(frame_svg(path, centre, i * XLOOP_MS / frames, XFILL_PERIOD))
                jobs.append(["rsvg-convert", "-w", str(size), "-h", str(size), "-o", base + ".png", base + ".svg"])
                cfg.append(f"{size} {round(hx * size)} {round(hy * size)} {base}.png {delay}")
        with open(os.path.join(tmp, name + ".cfg"), "w") as f:
            f.write("\n".join(cfg) + "\n")
    with ThreadPoolExecutor() as ex:
        for _ in ex.map(lambda c: subprocess.run(c, check=True), jobs): pass
    for name in SHAPES:
        subprocess.run(["xcursorgen", os.path.join(tmp, name + ".cfg"), os.path.join(cdir, name)], check=True)
    for name, (_, _, _, _, overrides) in SHAPES.items():
        for alias in overrides + XEXTRA[name]:
            if alias in SHAPES: continue
            link = os.path.join(cdir, alias)
            if os.path.islink(link): os.remove(link)   # later shape wins
            os.symlink(name, link)
    shutil.rmtree(tmp)
    with open(os.path.join(root, "index.theme"), "w") as f:
        f.write(f"[Icon Theme]\nName={NAME}\nComment=Translucent OKLCH fill, spinning rainbow halo\nInherits=Adwaita\n")
    print("xcursor theme written under", root)

def main(out):
    work = os.path.join(out, "src")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.join(work, "hyprcursors"))
    with open(os.path.join(work, "manifest.hl"), "w") as f:
        f.write(f"name = {NAME}\ndescription = Translucent OKLCH fill, spinning rainbow halo\n"
                "version = 1.0\ncursors_directory = hyprcursors\n")
    delay = round(LOOP_MS / FRAMES)
    for name, (path, hx, hy, centre, overrides) in SHAPES.items():
        d = os.path.join(work, "hyprcursors", name)
        os.makedirs(d)
        meta = [f"resize_algorithm = bilinear", f"hotspot_x = {hx:.4f}", f"hotspot_y = {hy:.4f}"]
        meta += [f"define_override = {o}" for o in overrides if o != name]
        for i in range(FRAMES):
            fn = f"f{i:04d}.svg"
            with open(os.path.join(d, fn), "w") as f:
                f.write(frame_svg(path, centre, i * LOOP_MS / FRAMES))
            meta.append(f"define_size = 0, {fn}, {delay}")
        with open(os.path.join(d, "meta.hl"), "w") as f:
            f.write("\n".join(meta) + "\n")
    subprocess.run(["hyprcursor-util", "--create", work, "--output", out], check=True)
    print("theme written under", out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", nargs="?", default="build", help="output directory (default: build)")
    ap.add_argument("--format", choices=["hypr", "xcursor", "both"], default="hypr",
                    help="hyprcursor (default), XCursor for GNOME/X11, or both")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if a.format in ("hypr", "both"): main(out)
    if a.format in ("xcursor", "both"): build_xcursor(out)
