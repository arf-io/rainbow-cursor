#!/usr/bin/env python3
"""Parse built Xcursor files back and check sizes, frame counts, delays and hotspots against the shapes.

    python3 tools/verify_xcursor.py VARIANT [BUILD_DIR]      (stdlib only)
"""
import os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import generate

def read(path):
    """-> {nominal size: [(width, height, xhot, yhot, delay_ms, argb_bytes), ...]}"""
    d = open(path, "rb").read()
    magic, hdr, ver, ntoc = struct.unpack_from("<4sIII", d, 0)
    assert magic == b"Xcur", "not an Xcursor file"
    out = {}
    for i in range(ntoc):
        typ, sub, pos = struct.unpack_from("<III", d, 16 + 12 * i)
        if typ != 0xFFFD0002: continue
        _, _, _, _, w, h, xh, yh, delay = struct.unpack_from("<9I", d, pos)
        px = d[pos + 36: pos + 36 + 4 * w * h]
        assert len(px) == 4 * w * h and sub == w, "truncated image or nominal size != width"
        out.setdefault(sub, []).append((w, h, xh, yh, delay, px))
    return out

if __name__ == "__main__":
    variant = sys.argv[1]
    build = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else "build")
    theme, _, shapes = generate.VARIANTS[variant]
    cdir = os.path.join(build, "xcursor" if variant == "arrow" else f"xcursor-{variant}", "cursors")
    bad = 0
    for name, (path, hx, hy, centre, aliases) in shapes.items():
        cur = read(os.path.join(cdir, name))
        for size, frames in generate.XSIZES.items():
            fr = cur.get(size, [])
            ok = (len(fr) == frames and all(f[0] == f[1] == size and f[2:4] == (round(hx * size), round(hy * size))
                  and f[4] == round(generate.XLOOP_MS / frames) for f in fr)
                  and len({f[5] for f in fr}) == frames and any(f[5][3::4] != b"\xff" * (size * size) for f in fr[:1]))
            bad += not ok
            if size in (24, 128) or not ok:
                print(f"{variant}/{name} {size}px: {len(fr)} frames, delay {fr[0][4]} ms, hotspot ({fr[0][2]},{fr[0][3]}) "
                      f"expected ({round(hx*size)},{round(hy*size)}) {'OK' if ok else 'MISMATCH'}")
    links = [l for l in os.listdir(cdir) if os.path.islink(os.path.join(cdir, l))]
    dangling = [l for l in links if not os.path.exists(os.path.join(cdir, l))]
    print(f"{len(links)} symlinks, {len(dangling)} dangling")
    sys.exit(1 if bad or dangling else 0)
