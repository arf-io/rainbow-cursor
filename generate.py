#!/usr/bin/env python3
"""Generate the 'oklch-halo' animated hyprcursor theme.

Fill: translucent (alpha 0.5) OKLCH hue that walks the wheel once a minute.
Outline: a conic OKLCH rainbow that spins at 6 rpm (one turn every 10 s).
One 60 s loop = FRAMES frames; both motions line up seamlessly at the seam.

Shape sets are variants (arrow, cat, dog): a name plus its shapes, see VARIANTS.
"""
import argparse, math, os, plistlib, shutil, subprocess, sys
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

def _paw_variant(key):
    """cat/dog (+ -reticle): paw `default` and `pointer` from paws.py, the original I-beam as `text`.
    Hotspot, ring centre and alias lists come with the shape; aliases are the arrow's."""
    from paws import PAWS
    shapes = {role: (p["d"], *p["hot"], p["centre"], SHAPES[role][4]) for role, p in PAWS[key].items()}
    shapes["text"] = SHAPES["text"]
    return shapes

# variant -> (theme name, description, shapes). `arrow` is the original theme: its
# outputs keep their original names and bytes; other variants get a "-<variant>" suffix.
# "<animal>-reticle" is the same reshaped paw with a chasing-colour crosshair on the hotspot (--reticle).
DESC = "Translucent OKLCH fill, spinning rainbow halo"
VARIANTS = {
    "arrow": (NAME, DESC, SHAPES),
    "cat": (NAME + "-cat", DESC + " (cat paw)", _paw_variant("cat")),
    "dog": (NAME + "-dog", DESC + " (dog paw)", _paw_variant("dog")),
    "cat-reticle": (NAME + "-cat-reticle", DESC + " (cat paw, crosshair)", _paw_variant("cat-reticle")),
    "dog-reticle": (NAME + "-dog-reticle", DESC + " (dog paw, crosshair)", _paw_variant("dog-reticle")),
}

def shape_svg(variant, role, t, fill_period=FILL_PERIOD, size=None, uid=""):
    """One frame of a shape. size = pixel size it will be shown at (None = full detail): below paws.CLAW_MIN_PX
    the dog drops its claws, below paws.RETICLE_MIN_PX the crosshair switches to its small-size form
    (paws.RETICLE_SMALL) and below paws.RETICLE_OFF_PX it is left out. The hotspot and ring centre never depend on the size."""
    path, _, _, centre, _ = VARIANTS[variant][2][role]
    reticle = None
    if variant != "arrow" and role != "text":
        from paws import PAWS, RETICLE, RETICLE_SMALL, CLAW_MIN_PX, RETICLE_MIN_PX, RETICLE_OFF_PX
        rec = PAWS[variant][role]
        if size is not None and size < CLAW_MIN_PX and rec["d_small"]: path = rec["d_small"]
        if variant.endswith("reticle"):
            reticle = RETICLE if size is None or size >= RETICLE_MIN_PX else RETICLE_SMALL if size >= RETICLE_OFF_PX else None
    return frame_svg(path, centre, t, fill_period, reticle, uid)

def reticle_svg(r, t, uid=""):
    """Crosshair centred on r["c"] (the hotspot): four arms from r0 to r1 units out, a dark halo under each.
    Each arm is a hue gradient that runs outwards (hue falls along the arm while the base hue rises with t) and
    the arms are 90 degrees apart in phase, so the colour travels around the cross and out along every arm. The
    base hue turns once per ring period, so every loop length that holds whole ring turns closes seamlessly."""
    cx, cy = r["c"]; r0, r1, w = r["r0"], r["r1"], r["w"]
    base = 360 * t / RING_PERIOD
    defs, halo, arms = [], [], []
    for k, (dx, dy) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
        p0 = (cx + dx * (r0 + w / 2), cy + dy * (r0 + w / 2))      # cap centres: r0 and r1 are the outer ends
        p1 = (cx + dx * (r1 - w / 2), cy + dy * (r1 - w / 2))
        stops = "".join(f'<stop offset="{s / 4:.2f}" stop-color="{hexcolor(0.80, 0.16, base - 90 * k - 90 * s / 4)}"/>'
                        for s in range(5))
        defs.append(f'<linearGradient id="rg{k}{uid}" gradientUnits="userSpaceOnUse" x1="{p0[0]:.1f}" y1="{p0[1]:.1f}" '
                    f'x2="{p1[0]:.1f}" y2="{p1[1]:.1f}">{stops}</linearGradient>')
        line = f'x1="{p0[0]:.1f}" y1="{p0[1]:.1f}" x2="{p1[0]:.1f}" y2="{p1[1]:.1f}" stroke-linecap="round"'
        halo.append(f'<line {line} stroke="#000" stroke-opacity="0.45" stroke-width="{w + r["halo"]}"/>')
        arms.append(f'<line {line} stroke="url(#rg{k}{uid})" stroke-opacity="{r["alpha"]}" stroke-width="{w}"/>')
    return "<defs>" + "".join(defs) + "</defs>" + "".join(halo) + "".join(arms)

def frame_svg(path, centre, t, fill_period=FILL_PERIOD, reticle=None, uid=""):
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
<defs><mask id="ring{uid}" maskUnits="userSpaceOnUse" x="0" y="0" width="256" height="256">
<path d="{path}" fill="none" stroke="#fff" stroke-width="12" stroke-linejoin="round"/></mask></defs>
<path d="{path}" fill="none" stroke="#000" stroke-opacity="0.45" stroke-width="18" stroke-linejoin="round"/>
<path d="{path}" fill="{fill}" fill-opacity="0.5"/>
<g mask="url(#ring{uid})"><g transform="rotate({spin:.2f} {cx} {cy})">{"".join(wedges)}</g></g>{reticle_svg(reticle, t, uid) if reticle else ""}
</svg>
'''

def build_xcursor(out, variant="arrow"):
    """Write <out>/xcursor[-variant]/{cursors/,index.theme} (needs rsvg-convert and xcursorgen)."""
    theme, desc, SHAPES = VARIANTS[variant]
    root = os.path.join(out, "xcursor" if variant == "arrow" else f"xcursor-{variant}")
    shutil.rmtree(root, ignore_errors=True)
    cdir, tmp = os.path.join(root, "cursors"), os.path.join(root, ".png")
    os.makedirs(cdir); os.makedirs(tmp)
    jobs = []
    for name, (_, hx, hy, _, _) in SHAPES.items():
        cfg = []
        for size, frames in XSIZES.items():
            delay = round(XLOOP_MS / frames)
            for i in range(frames):
                base = os.path.join(tmp, f"{name}-{size}-{i:03d}")
                with open(base + ".svg", "w") as f:
                    f.write(shape_svg(variant, name, i * XLOOP_MS / frames, XFILL_PERIOD, size))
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
        f.write(f"[Icon Theme]\nName={theme}\nComment={desc}\nInherits=Adwaita\n")
    print("xcursor theme written under", root)

# macOS target: a Mousecape .cape (see README). Limits come from Mousecape's source:
# at most 24 frames per cursor, hotspot clamped to 0..31.99 points, frames stacked
# vertically in one PNG per scale (width = points * scale, height = that * frames).
CAPE_FRAMES, CAPE_POINTS, CAPE_SCALES = 24, 32, (1, 2)
CAPE_IDS = {   # shape -> macOS cursor identifiers (ArrowS / IBeamS are the macOS 26+ names)
    "default": ["com.apple.coregraphics.Arrow", "com.apple.coregraphics.ArrowS", "com.apple.coregraphics.ArrowCtx"],
    "pointer": ["com.apple.cursor.13"],
    "text": ["com.apple.coregraphics.IBeam", "com.apple.coregraphics.IBeamS"],
}

def cape_strip(variant, name, size_px):
    """One PNG: the CAPE_FRAMES frames of a shape stacked top to bottom, each size_px square."""
    frames = []
    for i in range(CAPE_FRAMES):
        svg = shape_svg(variant, name, i * XLOOP_MS / CAPE_FRAMES, XFILL_PERIOD, size_px, uid=str(i))
        frames.append(svg.replace('<svg xmlns="http://www.w3.org/2000/svg" ', f'<svg x="0" y="{256 * i}" ', 1))
    H = 256 * CAPE_FRAMES
    sheet = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 {H}" width="256" height="{H}">'
             + "".join(frames) + "</svg>")
    return subprocess.run(["rsvg-convert", "-w", str(size_px), "-h", str(size_px * CAPE_FRAMES)],
                          input=sheet.encode(), capture_output=True, check=True).stdout

def build_cape(out, variant="arrow"):
    """Write <out>/cape[-variant]/<theme>.cape for Mousecape (needs rsvg-convert)."""
    theme, desc, shapes = VARIANTS[variant]
    root = os.path.join(out, "cape" if variant == "arrow" else f"cape-{variant}")
    shutil.rmtree(root, ignore_errors=True); os.makedirs(root)
    jobs = {(name, sc): (variant, name, CAPE_POINTS * sc) for name in CAPE_IDS for sc in CAPE_SCALES}
    with ThreadPoolExecutor() as ex:
        pngs = dict(zip(jobs, ex.map(lambda a: cape_strip(*a), jobs.values())))
    cursors = {}
    for name, idents in CAPE_IDS.items():
        _, hx, hy, _, _ = shapes[name]
        entry = {"FrameCount": CAPE_FRAMES, "FrameDuration": XLOOP_MS / 1000 / CAPE_FRAMES,
                 "HotSpotX": min(round(hx * CAPE_POINTS, 2), 31.99), "HotSpotY": min(round(hy * CAPE_POINTS, 2), 31.99),
                 "PointsWide": float(CAPE_POINTS), "PointsHigh": float(CAPE_POINTS),
                 "Representations": [pngs[name, sc] for sc in CAPE_SCALES]}
        for ident in idents: cursors[ident] = dict(entry)
    cape = {"Author": "oklch-halo generator", "CapeName": theme, "CapeVersion": 1.0, "Cloud": False,
            "HiDPI": True, "Identifier": f"local.oklch-halo.{theme}", "MinimumVersion": 2.0,
            "Version": 2.0, "Cursors": cursors}
    dest = os.path.join(root, theme + ".cape")
    with open(dest, "wb") as f: plistlib.dump(cape, f, fmt=plistlib.FMT_XML)
    print(f"cape written: {dest} ({os.path.getsize(dest) // 1024} KiB)")

def main(out, variant="arrow"):
    theme, desc, SHAPES = VARIANTS[variant]
    work = os.path.join(out, "src" if variant == "arrow" else f"src-{variant}")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(os.path.join(work, "hyprcursors"))
    with open(os.path.join(work, "manifest.hl"), "w") as f:
        f.write(f"name = {theme}\ndescription = {desc}\n"
                "version = 1.0\ncursors_directory = hyprcursors\n")
    delay = round(LOOP_MS / FRAMES)
    for name, (_, hx, hy, _, overrides) in SHAPES.items():
        d = os.path.join(work, "hyprcursors", name)
        os.makedirs(d)
        meta = [f"resize_algorithm = bilinear", f"hotspot_x = {hx:.4f}", f"hotspot_y = {hy:.4f}"]
        meta += [f"define_override = {o}" for o in overrides if o != name]
        for i in range(FRAMES):
            fn = f"f{i:04d}.svg"
            with open(os.path.join(d, fn), "w") as f:
                f.write(shape_svg(variant, name, i * LOOP_MS / FRAMES))
            meta.append(f"define_size = 0, {fn}, {delay}")
        with open(os.path.join(d, "meta.hl"), "w") as f:
            f.write("\n".join(meta) + "\n")
    shutil.rmtree(os.path.join(out, "theme_" + theme), ignore_errors=True)   # else hyprcursor-util asks
    subprocess.run(["hyprcursor-util", "--create", work, "--output", out], check=True)
    print(f"theme {theme} written under", out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", nargs="?", default="build", help="output directory (default: build)")
    ap.add_argument("--format", choices=["hypr", "xcursor", "both", "cape"], default="hypr",
                    help="hyprcursor (default), XCursor for GNOME/X11, both of those, or a macOS Mousecape .cape")
    ap.add_argument("--variant", choices=[*VARIANTS, "all"], default="arrow",
                    help="shape set: arrow (the original oklch-halo, default), cat, dog, or all (the paws)")
    ap.add_argument("--reticle", action="store_true",
                    help="cat/dog: add the chasing-colour crosshair on the hotspot (theme oklch-halo-<variant>-reticle)")
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    if a.reticle and a.variant == "arrow": ap.error("--reticle goes with the paw variants (cat, dog, all)")
    pick = [v for v in VARIANTS if v.endswith("reticle") == a.reticle and (v != "arrow" or not a.reticle)] if a.variant == "all" else [
        a.variant + ("-reticle" if a.reticle and not a.variant.endswith("reticle") else "")]
    for v in pick:
        if a.format in ("hypr", "both"): main(out, v)
        if a.format in ("xcursor", "both"): build_xcursor(out, v)
        if a.format == "cape": build_cape(out, v)
