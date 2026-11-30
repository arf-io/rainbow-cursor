#!/usr/bin/env python3
"""Design helper: builds the cat and dog paw cursor shapes and writes paws.py.

The paws are drawn upright in a local frame (toes up, y down), tilted so the leading
toe points up-left like an arrow, scaled into the 256 box, and flattened to absolute
M/C/L/Z path strings. The hotspot is the extreme point of the leading toe (or claw)
towards the top-left. Run:  python3 tools/design_paws.py > paws.py
"""
import math, sys

K = 0.5523

def ellipse(cx, cy, rx, ry, rot=0):
    pts = [("M", (rx, 0)),
           ("C", (rx, K*ry), (K*rx, ry), (0, ry)),
           ("C", (-K*rx, ry), (-rx, K*ry), (-rx, 0)),
           ("C", (-rx, -K*ry), (-K*rx, -ry), (0, -ry)),
           ("C", (K*rx, -ry), (rx, -K*ry), (rx, 0)), ("Z",)]
    r = math.radians(rot)
    c, s = math.cos(r), math.sin(r)
    return [tuple([seg[0]] + [(cx + x*c - y*s, cy + x*s + y*c) for x, y in seg[1:]]) for seg in pts]

def parse(d):
    """Absolute M/C/L/Z path string -> segments."""
    import re
    tok = re.findall(r"[MLCZ]|-?\d*\.?\d+", d)
    out, i = [], 0
    n = {"M": 1, "L": 1, "C": 3, "Z": 0}
    while i < len(tok):
        cmd = tok[i]; i += 1
        pts = []
        for _ in range(n[cmd]):
            pts.append((float(tok[i]), float(tok[i+1]))); i += 2
        out.append(tuple([cmd] + pts))
    return out

def mapp(sub, f):
    return [tuple([seg[0]] + [f(p) for p in seg[1:]]) for seg in sub]

def sample(sub, steps=32):
    cur, pts = None, []
    for seg in sub:
        if seg[0] == "M": cur = seg[1]; pts.append(cur)
        elif seg[0] == "L": cur = seg[1]; pts.append(cur)
        elif seg[0] == "C":
            p0, p1, p2, p3 = cur, seg[1], seg[2], seg[3]
            for k in range(1, steps + 1):
                t = k / steps; u = 1 - t
                pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                            u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
            cur = p3
    return pts

def to_d(subs):
    f = lambda v: f"{v:.1f}".rstrip("0").rstrip(".") if abs(v) >= 0.05 else "0"
    out = []
    for sub in subs:
        for seg in sub:
            out.append(seg[0] + " ".join(f"{f(x)} {f(y)}" for x, y in seg[1:]))
    return " ".join(out)

def rotccw(deg):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t)
    return lambda p: (p[0]*c + p[1]*s, -p[0]*s + p[1]*c)

def finish(subs, tip_sub, tilt, extent=206, margin=22):
    """Tilt, fit to the box anchored top-left; hotspot = top-left-most point of tip_sub."""
    rot = rotccw(tilt)
    subs = [mapp(s, rot) for s in subs]
    allp = [p for s in subs for p in sample(s)]
    x0, x1 = min(p[0] for p in allp), max(p[0] for p in allp)
    y0, y1 = min(p[1] for p in allp), max(p[1] for p in allp)
    sc = extent / max(x1 - x0, y1 - y0)
    fit = lambda p: (margin + (p[0] - x0)*sc, margin + (p[1] - y0)*sc)
    subs = [mapp(s, fit) for s in subs]
    pts = [sample(sub, 48) for sub in subs]
    gap = min(math.dist(p, q) for i, a in enumerate(pts) for b in pts[i + 1:] for p in a for q in b)
    tip = min(sample(subs[tip_sub], 64), key=lambda p: p[0] + p[1])
    allp = [p for s in subs for p in sample(s)]
    cx = (min(p[0] for p in allp) + max(p[0] for p in allp)) / 2
    cy = (min(p[1] for p in allp) + max(p[1] for p in allp)) / 2
    return to_d(subs), tip, (round(cx), round(cy)), (min(p[0] for p in allp), min(p[1] for p in allp),
                                                      max(p[0] for p in allp), max(p[1] for p in allp)), gap

def arc(cx, cy, r, a0, a1):
    """Circular arc as cubics (angles in degrees, y down, increasing = clockwise on screen)."""
    n = max(1, math.ceil(abs(a1 - a0) / 45))
    da = math.radians(a1 - a0) / n
    k = 4 / 3 * math.tan(da / 4)
    segs, a = [], math.radians(a0)
    for _ in range(n):
        p0 = (cx + r*math.cos(a), cy + r*math.sin(a)); p3 = (cx + r*math.cos(a + da), cy + r*math.sin(a + da))
        c1 = (p0[0] - k*r*math.sin(a), p0[1] + k*r*math.cos(a))
        c2 = (p3[0] + k*r*math.sin(a + da), p3[1] - k*r*math.cos(a + da))
        segs.append(("C", c1, c2, p3)); a += da
    return segs

def capsule(cx, cy, w, h, rot=0):
    """Finger: rounded rectangle w x h (long axis vertical), rotated about its centre."""
    r, hh = w / 2, h / 2 - w / 2
    segs = [("M", (-r, -hh))] + arc(0, -hh, r, 180, 360) + [("L", (r, hh))] + arc(0, hh, r, 0, 180) + [("Z",)]
    t = math.radians(rot); c, s = math.cos(t), math.sin(t)
    return mapp(segs, lambda p: (cx + p[0]*c - p[1]*s, cy + p[0]*s + p[1]*c))

def circle_hit(c0, r0, c1, r1, lower=True):
    """Intersection of two circles, the point with the larger y (lower on screen) if lower."""
    dx, dy = c1[0] - c0[0], c1[1] - c0[1]
    d = math.hypot(dx, dy)
    a = (r0*r0 - r1*r1 + d*d) / (2*d)
    h = math.sqrt(r0*r0 - a*a)
    mx, my = c0[0] + a*dx/d, c0[1] + a*dy/d
    pts = [(mx + h*dy/d, my - h*dx/d), (mx - h*dy/d, my + h*dx/d)]
    return max(pts, key=lambda p: p[1]) if lower else min(pts, key=lambda p: p[1])

def ang(c, p):
    return math.degrees(math.atan2(p[1] - c[1], p[0] - c[0]))

def lobed_pad(top, lobes):
    """Dome over three lobe circles [(cx, cy, r) left, centre, right]; clean notches between."""
    (lx, ly, lr), (mx, my, mr), (rx, ry, rr) = lobes
    pl = circle_hit((lx, ly), lr, (mx, my), mr); pr = circle_hit((mx, my), mr, (rx, ry), rr)
    W = rx + rr
    segs = [("M", (-W, ly)), ("C", (-W, ly - 0.7*(ly - top)), (-0.6*W, top), (0, top)),
            ("C", (0.6*W, top), (W, ry - 0.7*(ry - top)), (W, ry))]
    segs += arc(rx, ry, rr, 0, ang((rx, ry), pr))
    am0, am1 = ang((mx, my), pr), ang((mx, my), pl)
    segs += arc(mx, my, mr, am0, am1 if am1 > am0 else am1 + 360)
    al = ang((lx, ly), pl)
    segs += arc(lx, ly, lr, al, 180) + [("Z",)]
    return segs

# ---------------------------------------------------------------- cat
def cat(pose):
    pad = lobed_pad(-10, [(-35, 48, 21), (0, 60, 22), (35, 48, 21)])
    O, Rt = (0, 28), 86
    toes = []
    for a in (-60, -21, 21, 60):                       # tight arc, round beans leaning along the radius
        t = math.radians(a)
        toes.append((O[0] + Rt*math.sin(t) * 1.0, O[1] - Rt*math.cos(t) * 0.92, a))
    subs = [pad] + [ellipse(x, y, 18, 21, a*0.55) for x, y, a in toes]
    if pose == "pointer":     # leading toe stretched out like a pointing finger
        x, y, a = toes[1]
        subs[2] = capsule(x - 4, y - 26, 34, 86, -10)
    return subs, 2

# ---------------------------------------------------------------- dog
def claw(cx, cy, rot, w=9, h=26):
    """Short tapered claw mark, base centred on (cx,cy), pointing along local -y, rotated."""
    base = parse(f"M{-w} 0 C{-w} {-h*0.45} {-w*0.35} {-h*0.8} 0 {-h} C{w*0.35} {-h*0.8} {w} {-h*0.45} {w} 0 "
                 f"C{w*0.5} {h*0.14} {-w*0.5} {h*0.14} {-w} 0 Z")
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    return mapp(base, lambda p: (cx + p[0]*c - p[1]*s, cy + p[0]*s + p[1]*c))

DOG_PAD = parse("M0 -6 C18 -6 34 20 56 50 C70 70 64 98 44 102 C22 108 -22 108 -44 102 C-64 98 -70 70 -56 50 "
                "C-34 20 -18 -6 0 -6 Z")

def dog(pose):
    O, Rt = (0, 37), 92       # toes spread on a wide arc with room above the pad
    geo = []
    for a in (-62, -22, 22, 62):
        t = math.radians(a)
        geo.append((O[0] + Rt*math.sin(t), O[1] - Rt*math.cos(t), 20, 28, a * 0.6))
    subs = [DOG_PAD]
    if pose == "pointer":
        x, y, rx, ry, lean = geo[1]
        geo[1] = (x - 6, y - 22, 20, 47, lean)
    for cx, cy, rx, ry, lean in geo:
        subs.append(ellipse(cx, cy, rx, ry, lean))
    for cx, cy, rx, ry, lean in geo:
        r = math.radians(lean)
        d = ry + 23                               # gap between toe tip and claw base
        subs.append(claw(cx + math.sin(r)*d, cy - math.cos(r)*d, lean))
    return subs, 6

def build(kind, pose, tilt):
    subs, tip = (cat if kind == "cat" else dog)(pose)
    return finish(subs, tip, tilt)

if __name__ == "__main__":
    out = {}
    for kind in ("cat", "dog"):
        for role, pose, tilt in (("default", "paw", 28), ("pointer", "pointer", 12)):
            d, tip, centre, bb, gap = build(kind, pose, tilt)
            out[(kind, role)] = (d, tip[0]/256, tip[1]/256, centre)
            print(f"# {kind}/{role}: bbox {[round(v) for v in bb]} hotspot {tip[0]:.1f},{tip[1]:.1f} smallest gap between parts {gap:.1f}", file=sys.stderr)
    print('"""Cat and dog paw cursor shapes (256x256 box), generated by tools/design_paws.py."""\n')
    print("PAWS = {")
    for kind in ("cat", "dog"):
        print(f'    "{kind}": {{')
        for role in ("default", "pointer"):
            d, hx, hy, c = out[(kind, role)]
            print(f'        "{role}": (\n            "{d}",\n            {hx:.4f}, {hy:.4f}, {c}),')
        print("    },")
    print("}")
