#!/usr/bin/env python3
"""Check a Mousecape .cape against what Mousecape's reader and applier require, and round-trip it.

    build/.venv/bin/python tools/verify_cape.py FILE.cape [--variant cat] [--structure-only]

Structure checks (keys and types from MCCursor.m / MCDefs.m / apply.m): XML or binary plist, Version and
MinimumVersion 2.0, per-cursor FrameCount 1..24, FrameDuration > 0, hotspot inside 0..31.99 and inside the
frame, every representation an image whose width is PointsWide * scale for scale in 1/2/5/10 and whose
height is PointsHigh * scale * FrameCount. Round trip (needs the generator and rsvg-convert, PNG data only):
every frame sliced out of the strip must equal the same frame rendered on its own from the shape.
"""
import argparse, io, os, plistlib, subprocess, sys
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import generate

TOP = {"Author": str, "CapeName": str, "CapeVersion": float, "Cloud": bool, "HiDPI": bool,
       "Identifier": str, "MinimumVersion": float, "Version": float, "Cursors": dict}
CUR = {"FrameCount": int, "FrameDuration": float, "HotSpotX": float, "HotSpotY": float,
       "PointsWide": float, "PointsHigh": float, "Representations": list}

def check(cond, msg, errs):
    if not cond: errs.append(msg)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cape"); ap.add_argument("--variant", choices=list(generate.VARIANTS))
    ap.add_argument("--structure-only", action="store_true")
    a = ap.parse_args()
    with open(a.cape, "rb") as f: head = f.read(8)
    with open(a.cape, "rb") as f: cape = plistlib.load(f)
    errs, notes = [], []
    notes.append("plist format: " + ("XML" if head.startswith(b"<?xml") else "binary" if head.startswith(b"bplist") else "?"))
    for k, t in TOP.items():
        check(k in cape, f"missing top-level key {k}", errs)
        check(k not in cape or isinstance(cape[k], t), f"{k} should be {t.__name__}, is {type(cape.get(k)).__name__}", errs)
    check(cape.get("Version", 0) >= 2.0 and cape.get("MinimumVersion", 9) <= 2.0, "Version/MinimumVersion must be 2.0", errs)
    shapes = generate.VARIANTS[a.variant][2] if a.variant else None
    for ident, c in cape.get("Cursors", {}).items():
        for k, t in CUR.items():
            check(k in c, f"{ident}: missing {k}", errs)
            check(k not in c or isinstance(c[k], t), f"{ident}: {k} should be {t.__name__}", errs)
        if any(k not in c for k in CUR): continue
        n, w, h = c["FrameCount"], c["PointsWide"], c["PointsHigh"]
        check(1 <= n <= 24, f"{ident}: FrameCount {n} outside 1..24", errs)
        check(n == 1 or c["FrameDuration"] > 0, f"{ident}: animated cursor needs FrameDuration > 0", errs)
        check(0 <= c["HotSpotX"] <= 31.99 and 0 <= c["HotSpotY"] <= 31.99, f"{ident}: hotspot outside 0..31.99", errs)
        check(c["HotSpotX"] < w and c["HotSpotY"] < h, f"{ident}: hotspot outside the frame", errs)
        scales = []
        for blob in c["Representations"]:
            kind = "png" if blob[:8] == b"\x89PNG\r\n\x1a\n" else "other"
            if kind != "png":
                notes.append(f"{ident}: representation is not PNG (not decoded)")
                continue
            im = Image.open(io.BytesIO(blob)).convert("RGBA")
            sc = im.width / w
            scales.append(sc)
            check(sc in (1, 2, 5, 10), f"{ident}: width {im.width} is not PointsWide * (1|2|5|10)", errs)
            check(im.height == round(h * sc * n), f"{ident}: height {im.height} != {h}*{sc}*{n}", errs)
            check(im.getchannel("A").getextrema()[0] < 255, f"{ident}: no transparency at all", errs)
            fh = im.height // n
            frames = [im.crop((0, i * fh, im.width, (i + 1) * fh)) for i in range(n)]
            check(len({f.tobytes() for f in frames}) == n, f"{ident}: frames are not all different", errs)
            if shapes and not a.structure_only:
                role = next((r for r, ids in generate.CAPE_IDS.items() if ident in ids), None)
                path, hx, hy, centre, _ = shapes[role]
                worst = 0
                for i, fr in enumerate(frames):
                    svg = generate.shape_svg(a.variant, role, i * generate.XLOOP_MS / n, generate.XFILL_PERIOD, fh)
                    ref = Image.open(io.BytesIO(subprocess.run(["rsvg-convert", "-w", str(fh), "-h", str(fh)],
                          input=svg.encode(), capture_output=True, check=True).stdout)).convert("RGBA")
                    worst = max(worst, max(abs(p - q) for p, q in zip(fr.tobytes(), ref.tobytes())))
                check(worst <= 3, f"{ident} scale {sc}: strip frame differs from a single render by {worst}/255", errs)
                check(abs(c["HotSpotX"] - round(hx * 32, 2)) < 0.01 and abs(c["HotSpotY"] - round(hy * 32, 2)) < 0.01,
                      f"{ident}: hotspot does not match the shape", errs)
                notes.append(f"{ident}: scale {sc:g} strip {im.width}x{im.height}, {n} frames of {fh}px, max pixel diff vs single render {worst}")
        if not a.structure_only: check(scales, f"{ident}: no decodable PNG representation", errs)
        notes.append(f"{ident}: {n} frames x {c['FrameDuration']*1000:.1f} ms, hotspot ({c['HotSpotX']}, {c['HotSpotY']}) pt, "
                     f"{w:g}x{h:g} pt, scales {sorted(set(scales))}")
    print("\n".join(sorted(set(notes), key=notes.index)))
    print("OK" if not errs else "FAILED:\n  " + "\n  ".join(errs))
    return 1 if errs else 0

if __name__ == "__main__":
    sys.exit(main())
