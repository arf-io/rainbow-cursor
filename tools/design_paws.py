#!/usr/bin/env python3
"""Design helper: builds the cat and dog paw cursor shapes and writes paws.py.

Each paw is drawn upright in a local frame (toes up, y down) from one data record per animal (ANIMALS):
a lobed pad, four toes on an arc and, for the dog, a small claw ahead of each toe but the first. The first
(leftmost) toe is the leading toe: it is longer, egg shaped, narrowing to a tip. The paw is tilted so that
toe points up-left at 45 degrees, the other toes and the pad fall away behind it, and the whole drawing is
fitted to the 256 box. The hotspot is the extreme top-left point (smallest x + y) of the *visible* outline,
that is of the outer edge of the 12 unit rainbow stroke, which sits 6 units outside the path.

Two looks per animal: "plain" (hotspot on the tip, art fills the box) and "reticle" (a crosshair centred on the
hotspot; the paw is shrunk and moved down-right until its tip is RETICLE_GAP diagonal units clear of the
crosshair centre, so nothing of the paw reaches into the row or column of the crosshair arms).

Run:  python3 tools/design_paws.py > paws.py      (prints the numbers it checks to stderr)
"""
import math, sys, re

RING_HALF = 6                       # half of the 12 unit rainbow stroke
HALO_HALF = 9                       # half of the 18 unit dark halo stroke
BOX, MARGIN = 256, 14               # fit: path bounding box starts MARGIN units from the top-left edges
EXTENT_MAX = 244                    # reticle look: paw path may reach this far right / down
CLAW_MIN_PX = 64                    # below this many pixels the dog's claws are left out
RETICLE_MIN_PX = 48                 # below this many pixels the crosshair uses RETICLE_SMALL
RETICLE_OFF_PX = 32                 # below this many pixels there is no crosshair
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


def egg(cx, cy, rx, ry, rot=0, tau=0.0, n=24):
    """Closed smooth outline of an oval whose tip (local -y) can be drawn out: tau = 0 is an ellipse,
    larger tau narrows the tip end (curvature radius there ~ (rx*(1-tau)/(1+tau))**2 / ry) and widens the base."""
    pts = []
    for i in range(n):
        th = 2 * math.pi * i / n
        g = (1 - tau * math.cos(th)) / (1 + tau)
        pts.append((rx * math.sin(th) * g, -ry * math.cos(th)))
    segs = [("M", pts[0])]
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        segs.append(("C", (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6),
                     (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6), p2))
    segs.append(("Z",))
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    return mapp(segs, lambda p: (cx + p[0] * c - p[1] * s, cy + p[0] * s + p[1] * c))

def claw(cx, cy, rot, w, h):
    """Small tapered claw mark, base centred on (cx,cy), pointing along local -y, rotated."""
    base = parse(f"M{-w} 0 C{-w} {-h*0.45} {-w*0.35} {-h*0.8} 0 {-h} C{w*0.35} {-h*0.8} {w} {-h*0.45} {w} 0 "
                 f"C{w*0.5} {h*0.14} {-w*0.5} {h*0.14} {-w} 0 Z")
    r = math.radians(rot); c, s = math.cos(r), math.sin(r)
    return mapp(base, lambda p: (cx + p[0]*c - p[1]*s, cy + p[0]*s + p[1]*c))

# One record per animal. Toes sit on an arc of radius R around O (y squashed by `squash`); `angles` are measured
# from the paw axis (negative = left) and toe LEAD is the leading one. The paw is tilted until that toe points
# up-left at 45 degrees. lean = how much a toe follows its radial direction. `lead` overrides the leading toe
# (longer, egg shaped, narrowing to the tip, further out along its radius), `pointer` overrides per pose.
LEAD = 1
ANIMALS = {
    "cat": dict(
        pad=lambda: lobed_pad(-10, [(-35, 48, 21), (0, 60, 22), (35, 48, 21)]),
        O=(0, 10), R=86, squash=0.92, angles=(-32, 0, 34, 80), rx=18, ry=21, lean=0.55, tau=0.0,
        lead=dict(R=1.42, rx=17, ry=25, tau=0.45, lean=0.9), others=dict(R=0.82), tweak={0: dict(R=0.80), 3: dict(R=0.93)},
        claw=None,
        pointer=dict(lead=dict(R=1.38, rx=16.5, ry=50, tau=0.55, lean=1.0), others=dict(R=0.92, ry=0.9)),
    ),
    "dog": dict(
        pad=lambda: lobed_pad(-16, [(-43, 64, 23), (0, 80, 25), (43, 64, 23)]),
        O=(0, 2), R=98, squash=0.95, angles=(-34, 0, 36, 86), rx=18.5, ry=28, lean=0.6, tau=0.0,
        lead=dict(R=1.78, rx=17.5, ry=36, tau=0.5, lean=0.9), others=dict(R=0.78), tweak={0: dict(R=0.76), 3: dict(R=0.96)},
        claw=dict(w=6.5, h=15, gap=14),
        pointer=dict(lead=dict(R=1.36, rx=17, ry=56, tau=0.55, lean=1.0), others=dict(R=0.92, ry=0.9)),
    ),
}

def build_paw(kind, pose, gap_mul=1.0):
    """-> (parts, lead direction in degrees from the axis); parts = [(name, segs)], name 'pad', 'lead', 'toe' or 'claw'.
    Upright local frame."""
    A = ANIMALS[kind]
    P = A["pointer"] if pose == "pointer" else None
    parts = [("pad", A["pad"]())]
    toes = []
    for i, a in enumerate(A["angles"]):
        s = dict(R=1.0, rx=A["rx"], ry=A["ry"], tau=A["tau"], lean=A["lean"])
        if i == LEAD:
            s.update(A["lead"])
            if P: s.update(P["lead"])
        else:
            o = dict(A["others"])
            if P: o.update(P["others"])
            o.update(A.get("tweak", {}).get(i, {}))
            s["R"] *= o["R"]; s["ry"] *= o.get("ry", 1); s["rx"] *= o.get("rx", 1)
        t = math.radians(a)
        x = A["O"][0] + A["R"] * s["R"] * math.sin(t)
        y = A["O"][1] - A["R"] * s["R"] * math.cos(t) * A["squash"]
        toes.append((x, y, s, a))
        parts.append(("lead" if i == LEAD else "toe", egg(x, y, s["rx"], s["ry"], a * s["lean"], s["tau"])))
    if A["claw"] and not P:
        c = A["claw"]
        for i, (x, y, s, a) in enumerate(toes):
            if i == LEAD: continue
            r = math.radians(a * s["lean"])
            d = s["ry"] + c["gap"] * gap_mul + c["h"] * 0.14          # centre of claw base, gap measured from the toe tip
            parts.append(("claw", claw(x + math.sin(r) * d, y - math.cos(r) * d, a * s["lean"], c["w"], c["h"])))
    return parts, A["angles"][LEAD]

def pts_of(parts, which=None, steps=48):
    return [(n, sample(seg, steps)) for n, seg in parts if which is None or n in which]

def finish(parts, tilt, reticle=None):
    """Tilt (degrees counter-clockwise), fit into the box.
    -> dict with path strings, hotspot (visible-outline extreme), ring centre, checks."""
    rot = rotccw(tilt)
    parts = [(n, mapp(s, rot)) for n, s in parts]
    core = [p for n, p in pts_of(parts)]
    flat = [q for p in core for q in p]
    x0, x1 = min(q[0] for q in flat), max(q[0] for q in flat)
    y0, y1 = min(q[1] for q in flat), max(q[1] for q in flat)
    if reticle is None:                       # plain: fill the box from MARGIN
        sc = (EXTENT_MAX - MARGIN) / max(x1 - x0, y1 - y0)
        fit = lambda p: (MARGIN + (p[0] - x0) * sc, MARGIN + (p[1] - y0) * sc)
    else:                                     # reticle: path tip placed so its visible extreme is c + (gap, gap)
        tip0 = min(flat, key=lambda q: q[0] + q[1])
        off = RING_HALF / math.sqrt(2)
        T = (reticle["c"][0] + reticle["gap"] + off, reticle["c"][1] + reticle["gap"] + off)
        sc = min((EXTENT_MAX - T[0]) / (x1 - tip0[0]), (EXTENT_MAX - T[1]) / (y1 - tip0[1]))
        fit = lambda p: (T[0] + (p[0] - tip0[0]) * sc, T[1] + (p[1] - tip0[1]) * sc)
    parts = [(n, mapp(s, fit)) for n, s in parts]
    sampled = pts_of(parts, None, 64)
    allp = [q for _, p in sampled for q in p]
    tip = min(allp, key=lambda q: q[0] + q[1])
    lead_tip = min([q for n, p in sampled if n == "lead" for q in p], key=lambda q: q[0] + q[1])
    assert math.dist(tip, lead_tip) < 1e-6, "the leading toe is not the extreme top-left point"
    off = RING_HALF / math.sqrt(2)
    hot = (tip[0] - off, tip[1] - off)         # on the outer edge of the rainbow stroke
    others = [q for n, p in sampled if n != "lead" for q in p]
    per = {f"{n}{k}": (round(min(q[0] for q in p) - tip[0]), round(min(q[1] for q in p) - tip[1]))
           for k, (n, p) in enumerate(sampled) if n != "lead"}
    margin = (min(q[0] for q in others) - tip[0], min(q[1] for q in others) - tip[1])
    # parts must stay a stroke apart; claws are exempt from the pad/toe gap but not from each other
    coarse = pts_of(parts, None, 10)
    gap, gap_pair = min((math.dist(p, q), (i, j)) for i, (_, a) in enumerate(coarse) for j, (_, b) in enumerate(coarse) if j > i
                        for p in a for q in b)
    bb = (min(q[0] for q in allp), min(q[1] for q in allp), max(q[0] for q in allp), max(q[1] for q in allp))
    cx, cy = (bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2
    full = to_d([s for _, s in parts])
    nocl = to_d([s for n, s in parts if n != "claw"])
    return dict(d=full, d_noclaw=nocl if nocl != full else None, tip=tip, hot=hot, centre=(round(cx), round(cy)),
                bbox=bb, gap=gap, gap_pair=[coarse[k][0] + str(k) for k in gap_pair], margin=margin, per=per, scale=sc)

# Crosshair: centre c (also the hotspot), arms from r0 to r1 units out (round caps included), stroke w
# r0 / r1 are the inner and outer ends of an arm, w its width, halo the extra width of the dark halo, alpha its
# opacity; `gap` (not used by the renderer) is how far, diagonally per axis, the paw's visible tip sits from c.
RETICLE = dict(c=(38, 38), r0=9, r1=30, w=7, halo=5, alpha=0.85, gap=13)
RETICLE_SMALL = dict(c=(38, 38), r0=9, r1=30, w=10, halo=4, alpha=0.9, gap=13)   # shown from RETICLE_OFF_PX up to RETICLE_MIN_PX

def build(kind, role, reticle):
    k = 1.0
    for _ in range(3):      # the fit shrinks everything but the strokes: widen the claw gap so it ends up as designed
        parts, lead_dir = build_paw(kind, "pointer" if role == "pointer" else "paw", k)
        r = finish(parts, 45 + lead_dir, RETICLE if reticle else None)
        k = 1 / r["scale"]
    return r

if __name__ == "__main__":
    out = {}
    for kind in ("cat", "dog"):
        for ret in (False, True):
            key = kind + ("-reticle" if ret else "")
            for role in ("default", "pointer"):
                r = build(kind, role, ret)
                out[key, role] = r
                print(f"# {key}/{role}: tip {r['tip'][0]:.1f},{r['tip'][1]:.1f} hotspot-art {r['hot'][0]:.1f},{r['hot'][1]:.1f} "
                      f"scale {r['scale']:.3f} bbox {[round(v) for v in r['bbox']]} "
                      f"lead margin x {r['margin'][0]:.1f} y {r['margin'][1]:.1f} min gap {r['gap']:.1f} {r['gap_pair']} {r['per']}", file=sys.stderr)
    print('"""Cat and dog paw cursor shapes (256x256 box), generated by tools/design_paws.py.\n')
    print("Per look (cat, dog, cat-reticle, dog-reticle) and role: path d, hotspot (fraction of the box), ring centre,")
    print('d_small: the path to use below CLAW_MIN_PX pixels (None = same as d). RETICLE / RETICLE_SMALL: crosshair specs."""\n')
    print(f"CLAW_MIN_PX = {CLAW_MIN_PX}\nRETICLE_MIN_PX = {RETICLE_MIN_PX}\nRETICLE_OFF_PX = {RETICLE_OFF_PX}")
    print(f"RETICLE = {RETICLE!r}")
    print(f"RETICLE_SMALL = {RETICLE_SMALL!r}\n")
    print("PAWS = {")
    for key in ("cat", "dog", "cat-reticle", "dog-reticle"):
        print(f'    "{key}": {{')
        for role in ("default", "pointer"):
            r = out[key, role]
            hx, hy = (RETICLE["c"] if key.endswith("reticle") else r["hot"])
            print(f'        "{role}": dict(\n            d="{r["d"]}",\n            hot=({hx/256:.4f}, {hy/256:.4f}), centre={r["centre"]},')
            print(f'            d_small={None if r["d_noclaw"] is None else chr(34) + r["d_noclaw"] + chr(34)}),')
        print("    },")
    print("}")
