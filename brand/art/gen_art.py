#!/usr/bin/env python3
"""CODE art set generator. Hand-coded vector art (no AI). Every shape is drawn
by code from jittered paths, in a style inspired by Dylan K's hand-painted work.
Run: venv/bin/python gen_art.py  -> svg/ (web, with grain) and svg-raster/ (no
filters, for cairosvg) and png/."""
import math, random, os, sys

OUT = os.path.dirname(os.path.abspath(__file__))
P = dict(teal="#104A4E", blue="#1E528E", sky="#468BB6", gold="#F4BA1B", mustard="#E5A33A",
         mustard2="#E3A84F", orange="#DD7B3F", red="#A6352F", burg="#823B40", wine="#5B2B37",
         mauve="#CB7F70", umber="#936C5B", cream="#E1CAA5", cream2="#DBC5AA", paper="#F1E6D0",
         brown="#321C1D", brown2="#3F2F23", black="#010108", acid="#99D183")
DASH_COLS = ["gold", "mustard", "orange", "red", "cream", "sky", "teal", "mauve", "burg", "cream2", "blue"]

R = random.Random(777)

def f(v):
    return ("%.1f" % v).rstrip("0").rstrip(".")

def noise1(seed):
    rr = random.Random(seed)
    terms = [(rr.uniform(0.6, 1.0) / k, k, rr.uniform(0, 6.283)) for k in (2, 3, 5, 7)]
    def fn(t):
        return sum(a * math.sin(k * t + ph) for a, k, ph in terms)
    return fn

def densify(pts, step):
    out = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        d = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(d / step))
        for i in range(n):
            t = i / n
            out.append((x1 + (x2 - x1) * t, y1 + (y2 - y1) * t))
    out.append(pts[-1])
    return out

def jitter(pts, amp, seed=None):
    nz = noise1(seed if seed is not None else R.random())
    out = []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        if i == 0 or i == n - 1:
            a = amp * 0.3
        else:
            a = amp
        t = i / max(1, n - 1) * 6.283
        out.append((x + a * nz(t) + R.uniform(-a, a) * 0.25, y + a * nz(t + 2.1) + R.uniform(-a, a) * 0.25))
    return out

def smooth(pts, closed=False):
    """Catmull-Rom through pts as a cubic path."""
    if len(pts) < 3:
        return "M" + " L".join(f(x) + " " + f(y) for x, y in pts)
    ps = pts[:]
    if closed:
        ps = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        ps = [pts[0]] + pts + [pts[-1]]
    d = "M%s %s" % (f(ps[1][0]), f(ps[1][1]))
    for i in range(1, len(ps) - 2):
        p0, p1, p2, p3 = ps[i - 1], ps[i], ps[i + 1], ps[i + 2]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += "C%s %s %s %s %s %s" % (f(c1[0]), f(c1[1]), f(c2[0]), f(c2[1]), f(p2[0]), f(p2[1]))
    if closed:
        d += "Z"
    return d

def wline(pts, amp=2.0, step=14, seed=None):
    return smooth(jitter(densify(pts, step), amp, seed))

def wcircle_pts(cx, cy, r, amp=0.02, n=None, seed=None, rot=0):
    nz = noise1(seed if seed is not None else R.random())
    n = n or max(18, int(r / 4))
    return [(cx + r * (1 + amp * nz(t)) * math.cos(t + rot), cy + r * (1 + amp * nz(t)) * math.sin(t + rot))
            for t in [i / n * 6.283 for i in range(n)]]

def wcircle(cx, cy, r, amp=0.02, n=None, seed=None):
    return smooth(wcircle_pts(cx, cy, r, amp, n, seed), closed=True)

def path(d, stroke=None, fill="none", sw=2, extra=""):
    s = '<path d="%s" fill="%s"' % (d, fill)
    if stroke:
        s += ' stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"' % (stroke, f(sw))
    return s + extra + "/>"

def pen(pts, col, sw, amp=1.6, step=12, double=True):
    """Hand pen stroke: a main wobbly line plus a faint second pass."""
    s = path(wline(pts, amp, step), col, sw=sw)
    if double:
        s += path(wline(pts, amp * 1.3, step), col, sw=sw * 0.45, extra=' opacity="0.55"')
    return s

def pen_circle(cx, cy, r, col, sw, amp=0.015, fill="none", double=True):
    s = path(wcircle(cx, cy, r, amp), col, fill=fill, sw=sw)
    if double:
        s += path(wcircle(cx, cy, r * (1 + R.uniform(-0.01, 0.01)), amp * 1.4), col, sw=sw * 0.4, extra=' opacity="0.5"')
    return s

class Dashes:
    """Collects short painted dashes, grouped by color and width into compact paths."""
    def __init__(self):
        self.g = {}
    def add(self, x1, y1, x2, y2, col, w):
        key = (col, round(w * 2) / 2)
        self.g.setdefault(key, []).append("M%s %sL%s %s" % (f(x1), f(y1), f(x2), f(y2)))
    def svg(self, opacity=1):
        out = []
        for (col, w), segs in self.g.items():
            out.append('<path d="%s" stroke="%s" stroke-width="%s" stroke-linecap="round" fill="none" opacity="%s"/>' % ("".join(segs), P.get(col, col), f(w), opacity))
        return "".join(out)

def dashes_along(D, pts, dash, gap, w, cols, jit=0.6, weights=None):
    """Lay painted dashes along a polyline (list of points)."""
    seg = []
    total = 0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        L = math.hypot(x2 - x1, y2 - y1)
        seg.append((x1, y1, x2, y2, total, L))
        total += L
    def at(s):
        for x1, y1, x2, y2, s0, L in seg:
            if s <= s0 + L or (x2, y2) == pts[-1]:
                t = 0 if L == 0 else min(1, max(0, (s - s0) / L))
                return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        return pts[-1]
    s = R.uniform(0, gap)
    while s < total - 1:
        dl = dash * R.uniform(0.7, 1.3)
        a = at(s); b = at(min(total, s + dl))
        col = R.choices(cols, weights=weights)[0] if weights else R.choice(cols)
        D.add(a[0] + R.uniform(-jit, jit), a[1] + R.uniform(-jit, jit), b[0] + R.uniform(-jit, jit), b[1] + R.uniform(-jit, jit), col, w * R.uniform(0.8, 1.2))
        s += dl + gap * R.uniform(0.6, 1.4)

def grain_defs(fid="grain", freq=0.9, alpha=0.18):
    return ('<filter id="%s" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" baseFrequency="%s" numOctaves="2" stitchTiles="stitch" seed="7"/>'
            '<feColorMatrix values="0 0 0 0 0.2  0 0 0 0 0.12  0 0 0 0 0.1  0 0 0 %s 0"/></filter>') % (fid, freq, alpha)

def doc(w, h, body, defs="", grain=True, raster=False, title=""):
    g = ""
    dd = defs
    if grain and not raster:
        dd += grain_defs()
        g = '<rect width="%d" height="%d" filter="url(#grain)" pointer-events="none"/>' % (w, h)
    t = "<title>%s</title>" % title if title else ""
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d">%s<defs>%s</defs>%s%s</svg>'
            % (w, h, w, h, t, dd, body, g))

# ---------- motifs ----------

def triangle_ring(cx, cy, r1, r2, n, col, sw=0, outline=None):
    out = []
    for i in range(n):
        a0 = i / n * 6.283; a1 = (i + 1) / n * 6.283; am = (a0 + a1) / 2
        j = lambda: R.uniform(-0.6, 0.6)
        pts = [(cx + r1 * math.cos(a0 + 0.02) + j(), cy + r1 * math.sin(a0 + 0.02) + j()),
               (cx + r2 * math.cos(am) + j(), cy + r2 * math.sin(am) + j()),
               (cx + r1 * math.cos(a1 - 0.02) + j(), cy + r1 * math.sin(a1 - 0.02) + j())]
        out.append("M" + " L".join(f(x) + " " + f(y) for x, y in pts) + "Z")
    return '<path d="%s" fill="%s"%s/>' % ("".join(out), col, (' stroke="%s" stroke-width="%s"' % (outline, sw)) if outline else "")

def bolt_pts(x, y, h, w):
    """Classic hand-cut lightning bolt polygon, top at (x, y)."""
    return [(x + 0.18 * w, y), (x + 0.72 * w, y), (x + 0.46 * w, y + 0.38 * h), (x + 0.86 * w, y + 0.38 * h),
            (x + 0.12 * w, y + h), (x + 0.36 * w, y + 0.52 * h), (x - 0.04 * w, y + 0.52 * h)]

def bolt(x, y, h, w, fill, stroke, sw=3):
    pts = jitter(densify(bolt_pts(x, y, h, w) + [bolt_pts(x, y, h, w)[0]], 10), h * 0.006)
    return path("M" + " L".join(f(a) + " " + f(b) for a, b in pts) + "Z", stroke, fill=fill, sw=sw)

def mushroom(cx, base_y, cap_w, cap_h, stem_h, cap_col, stem_col, line, sw=3, gills=True, spots=None):
    """Mushroom standing on base_y; cap center top at base_y - stem_h - cap_h."""
    top_y = base_y - stem_h
    s = ""
    # stem
    sl = [(cx - cap_w * 0.12, top_y + 4), (cx - cap_w * 0.13, top_y + stem_h * 0.5), (cx - cap_w * 0.17, base_y - 6), (cx - cap_w * 0.1, base_y)]
    sr = [(cx + cap_w * 0.1, base_y), (cx + cap_w * 0.17, base_y - 6), (cx + cap_w * 0.13, top_y + stem_h * 0.5), (cx + cap_w * 0.12, top_y + 4)]
    stem = jitter(densify(sl + sr, 10), sw * 0.5)
    s += path(smooth(stem, closed=True), line, fill=stem_col, sw=sw)
    # stem fibres
    for k in (-0.05, 0.04):
        s += path(wline([(cx + cap_w * k, top_y + 10), (cx + cap_w * k * 1.3, base_y - 8)], 1.2), line, sw=sw * 0.4, extra=' opacity="0.6"')
    # cap: dome + slightly curved underside
    dome = [(cx + cap_w / 2 * math.cos(t), top_y - cap_h * math.sin(t)) for t in [i / 24 * math.pi for i in range(25)]]
    dome = dome[::-1]  # left to right
    under = [(cx + cap_w * 0.5 - cap_w * i / 10, top_y + cap_h * 0.12 * math.sin(i / 10 * math.pi)) for i in range(11)]
    cap = jitter(densify(dome, 12), sw * 0.6) + jitter(under, sw * 0.4)
    s += path(smooth(cap, closed=True), line, fill=cap_col, sw=sw)
    if gills:
        for i in range(1, 9):
            xx = cx - cap_w * 0.45 + cap_w * 0.9 * i / 9
            s += path(wline([(xx, top_y + cap_h * 0.1 * math.sin(i / 9 * math.pi)), (cx + (xx - cx) * 0.3, top_y + 6)], 0.8), line, sw=sw * 0.35)
    # cap bands (concentric growth lines)
    for k in (0.62, 0.32):
        band = [(cx + cap_w / 2 * k * math.cos(t), top_y - cap_h * (0.15 + 0.85 * k) * math.sin(t) + cap_h * 0.02) for t in [i / 16 * math.pi for i in range(17)]]
        s += path(smooth(jitter(band, sw * 0.4)), line, sw=sw * 0.45, extra=' opacity="0.7"')
    if spots:
        for _ in range(6):
            t = R.uniform(0.25, 2.9); rr = R.uniform(0.35, 0.85)
            s += path(wcircle(cx + cap_w / 2 * rr * math.cos(t), top_y - cap_h * rr * math.sin(t) * 0.95, cap_w * R.uniform(0.025, 0.045), 0.12), None, fill=spots)
    return s

def mycelium(x0, y0, ang, length, col, sw, rng, depth=0, step=9, spread=0.35, branch=0.06, out=None, nodes=None):
    out = out if out is not None else []
    pts = [(x0, y0)]
    a = ang
    x, y = x0, y0
    for i in range(int(length / step)):
        a += rng.uniform(-spread, spread) * 0.6
        x += step * math.cos(a); y += step * math.sin(a)
        pts.append((x, y))
        if depth < 4 and rng.random() < branch:
            sub = rng.choice([-1, 1]) * rng.uniform(0.4, 1.0)
            mycelium(x, y, a + sub, length * rng.uniform(0.3, 0.6), col, sw * 0.7, rng, depth + 1, step, spread, branch, out, nodes)
            if nodes is not None and rng.random() < 0.5:
                nodes.append((x, y, sw))
    out.append((smooth(pts), col, sw))
    return out

def rays(cx, cy, r1, r2, n, col, sw, amp=1.2, rot=0):
    s = ""
    for i in range(n):
        a = rot + i / n * 6.283 + R.uniform(-0.02, 0.02)
        rr2 = r2 * R.uniform(0.9, 1.05)
        s += path(wline([(cx + r1 * math.cos(a), cy + r1 * math.sin(a)), (cx + rr2 * math.cos(a), cy + rr2 * math.sin(a))], amp, 16), col, sw=sw * R.uniform(0.8, 1.2))
    return s

def fern(x, y, ang, L, col, sw, leaflets=14):
    s = ""
    spine = [(x + L * t * math.cos(ang) + 8 * math.sin(t * 3) , y + L * t * math.sin(ang)) for t in [i / 12 for i in range(13)]]
    s += path(smooth(jitter(spine, 1.0)), col, sw=sw)
    for i in range(1, leaflets):
        t = i / leaflets
        px, py = x + L * t * math.cos(ang) + 8 * math.sin(t * 3), y + L * t * math.sin(ang)
        ll = L * 0.32 * (1 - t) ** 0.8 + 6
        for side in (-1, 1):
            a2 = ang + side * 1.0
            tip = (px + ll * math.cos(a2), py + ll * math.sin(a2))
            mid = ((px + tip[0]) / 2 + side * 3 * math.cos(ang), (py + tip[1]) / 2 + side * 3 * math.sin(ang))
            s += path(smooth(jitter([(px, py), mid, tip], 0.8)), col, sw=sw * 0.7)
    return s

def arch_pts(cx, by, w, h, n=60):
    """Arch (tunnel) outline: up left side, round top, down right side."""
    r = w / 2
    pts = [(cx - r, by), (cx - r, by - (h - r))]
    for i in range(1, n):
        t = math.pi + i / n * math.pi
        pts.append((cx + r * math.cos(t), by - (h - r) + r * math.sin(t)))
    pts += [(cx + r, by - (h - r)), (cx + r, by)]
    return densify(pts, 6)

# ---------- pieces ----------

def hero_portal(raster=False):
    W, H = 1200, 1600
    vx, vy = 600, 820
    D = Dashes()
    body = ('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="%s"/><stop offset="0.45" stop-color="%s"/>'
            '<stop offset="0.72" stop-color="%s"/><stop offset="1" stop-color="%s"/></linearGradient>'
            '<radialGradient id="core" cx="0.5" cy="0.51" r="0.28"><stop offset="0" stop-color="%s" stop-opacity="0.9"/><stop offset="1" stop-color="%s" stop-opacity="0"/></radialGradient>') % (P["black"], P["brown"], P["burg"], P["gold"], P["cream"], P["gold"])
    s = '<rect width="%d" height="%d" fill="url(#sky)"/>' % (W, H)
    # concentric arches shrinking toward the vanishing point
    for k in range(38):
        sc = 0.93 ** k
        w = 1500 * sc; h = 1900 * sc
        by = vy + (H + 120 - vy) * sc
        cx = vx
        pts = [(vx + (x - vx), y) for x, y in arch_pts(cx, by, w, h)]
        # shift so arches converge on (vx, vy)
        pts = [(vx + (x - vx), vy + (y - vy)) for x, y in pts]
        pts = pts + [pts[0]]  # floor edge closes the arch
        depth = k / 38
        dash = 22 * sc + 3; gap = 14 * sc + 3; wdt = 9 * sc + 1.6
        cols = DASH_COLS
        weights = [3, 2, 2, 2, 3, 1.5, 1.5, 1.5, 1.2, 1.5, 1]
        dashes_along(D, pts, dash, gap, wdt, cols, jit=0.8 * sc + 0.2, weights=weights)
    s += D.svg(0.95)
    s += '<ellipse cx="%d" cy="%d" rx="330" ry="330" fill="url(#core)"/>' % (vx, vy)
    # starburst of pen rays from the portal heart
    for i in range(30):
        a = i / 30 * 6.283 + R.uniform(-0.05, 0.05)
        L = R.uniform(120, 260)
        s += path(wline([(vx, vy), (vx + L * math.cos(a), vy + L * math.sin(a))], 2.2, 18), P["paper"], sw=R.uniform(1.4, 2.6))
    # lightning made of acid-green dashes, forking down from the heart
    D2 = Dashes()
    for side, pts in ((1, [(vx, vy), (vx + 40, vy + 120), (vx - 10, vy + 170), (vx + 60, vy + 320), (vx + 20, vy + 360), (vx + 90, vy + 520)]),
                      (-1, [(vx, vy), (vx - 50, vy - 110), (vx - 10, vy - 150), (vx - 80, vy - 300), (vx - 40, vy - 330), (vx - 110, vy - 480)])):
        dpts = densify(pts, 4)
        dashes_along(D2, dpts, 16, 7, 7, ["acid", "acid", "paper"], jit=0.4)
        fk = pts[3]
        dashes_along(D2, densify([fk, (fk[0] + side * 90, fk[1] + side * 70), (fk[0] + side * 130, fk[1] + side * 150)], 4), 12, 7, 5, ["acid", "paper"], jit=0.4)
    s += D2.svg(1)
    s += path(wcircle(vx, vy, 16, 0.08), P["paper"], fill=P["paper"], sw=2)
    return doc(W, H, s, body, raster=raster, title="Portal of living current: a hand-painted-style tunnel of dashes")

def code_mark(raster=False, mono=False):
    W = H = 1000
    c = 500
    if mono:
        ink = P["cream"]; bg = "none"
    s = ""
    if not mono:
        s += path(wcircle(c, c, 480, 0.006), None, fill=P["black"])
        s += triangle_ring(c, c, 392, 470, 56, P["cream"])
        s += path(wcircle(c, c, 388, 0.008), P["cream"], sw=4)
        # concentric painted rings
        ring_cols = [P["teal"], P["gold"], P["red"], P["cream"], P["blue"], P["mustard"], P["burg"], P["teal"]]
        rr = 370
        for i, col in enumerate(ring_cols):
            s += path(wcircle(c, c, rr, 0.01), None, fill=col)
            rr -= 26 if i < len(ring_cols) - 1 else 0
        s += path(wcircle(c, c, rr - 6, 0.01), None, fill=P["black"])
        D = Dashes()
        for k, r in enumerate((357, 305, 253)):
            dashes_along(D, wcircle_pts(c, c, r, 0.006, n=160) + [wcircle_pts(c, c, r, 0.006, n=160)[0]], 14, 10, 5, ["cream", "black", "acid" if k == 1 else "gold"], jit=0.3)
        s += D.svg(0.9)
        inner = rr - 6
        s += rays(c, c - 40, 70, inner - 8, 36, P["gold"], 2.6)
        s += mushroom(c, 720, 400, 190, 170, P["red"], P["cream"], P["black"], sw=7, spots=P["cream"])
        s += bolt(c - 34, 560, 150, 80, P["gold"], P["black"], sw=5)
        s += path(wline([(c - 150, 722), (c + 150, 722)], 2), P["cream"], sw=5)
        for i in range(-3, 4):
            s += path(wline([(c + i * 38, 726), (c + i * 52 + R.uniform(-10, 10), 790)], 2), P["acid"] if i % 3 == 0 else P["cream"], sw=2.5)
        return doc(W, H, s, raster=raster, grain=False, title="CODE mark: mushroom and lightning inside concentric rings with a triangle border")
    # mono merch version: single color line art
    s += triangle_ring(c, c, 400, 476, 48, ink)
    s += pen_circle(c, c, 388, ink, 10, double=False)
    for r in (340, 300):
        s += pen_circle(c, c, r, ink, 8, double=False)
    D = Dashes()
    dashes_along(D, wcircle_pts(c, c, 320, 0.006, n=160) + [wcircle_pts(c, c, 320, 0.006, n=160)[0]], 18, 12, 8, ["cream"], jit=0.3)
    s += D.svg(1)
    s += rays(c, c - 40, 70, 270, 28, ink, 5)
    s += mushroom(c, 700, 380, 180, 160, P["black"], P["black"], ink, sw=11, spots=None)
    s += bolt(c - 32, 548, 140, 76, ink, ink, sw=4)
    s += path(wline([(c - 160, 702), (c + 160, 702)], 2), ink, sw=10)
    return doc(W, H, s, raster=raster, grain=False, title="CODE mark, single-color line version")

def tree_of_life(raster=False):
    W, H = 900, 1300
    s = ""
    # arched window panel
    win = arch_pts(450, 1270, 860, 1250, 70)
    s += path(smooth(jitter(win, 1.5)) + "Z", None, fill=P["teal"])
    s += path(smooth(jitter(arch_pts(450, 1250, 820, 1210, 70), 1.5)), P["cream"], sw=3)
    # triangle trim along the arch top
    tri = []
    top = arch_pts(450, 1250, 820, 1210, 70)
    for i in range(0, len(top) - 4, 4):
        (x1, y1), (x2, y2) = top[i], top[i + 4]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        nx, ny = -(y2 - y1), (x2 - x1)
        L = math.hypot(nx, ny) or 1
        tri.append("M%s %sL%s %sL%s %sZ" % (f(x1), f(y1), f(mx + nx / L * 22), f(my + ny / L * 22), f(x2), f(y2)))
    s += '<path d="%s" fill="%s" opacity="0.9"/>' % ("".join(tri), P["gold"])
    # sacred geometry: seed-of-life circles behind the tree
    gc = (450, 610)
    for k in range(7):
        if k == 0:
            x, y = gc
        else:
            a = k / 6 * 6.283 + math.pi / 6
            x, y = gc[0] + 170 * math.cos(a), gc[1] + 170 * math.sin(a)
        s += path(wcircle(x, y, 170, 0.008), P["sky"], sw=1.8, extra=' opacity="0.55"')
    s += path(wcircle(gc[0], gc[1], 340, 0.006), P["sky"], sw=2, extra=' opacity="0.6"')
    nodes = [(450, 150), (300, 300), (600, 300), (300, 520), (600, 520), (450, 640), (300, 860), (600, 860), (450, 990), (450, 1130)]
    sun = nodes[0]
    s += rays(sun[0], sun[1], 70, 135, 40, P["gold"], 2.6)
    edges = [(0, 1), (0, 2), (0, 5), (1, 2), (1, 3), (2, 4), (1, 5), (2, 5), (3, 4), (3, 5), (4, 5), (3, 6), (4, 7), (5, 6), (5, 7), (6, 7), (6, 8), (7, 8), (5, 8), (8, 9), (6, 9), (7, 9)]
    D = Dashes()
    for a, b in edges:
        (x1, y1), (x2, y2) = nodes[a], nodes[b]
        s += pen([(x1, y1), (x2, y2)], P["cream"], 3.2, amp=2.2, step=18)
        dashes_along(D, densify([(x1, y1), (x2, y2)], 5), 9, 9, 4, ["gold", "mauve", "acid", "orange"], jit=0.6, weights=[4, 2, 1, 2])
    s += D.svg(0.9)
    cols = [(P["gold"], P["red"], P["cream"]), (P["sky"], P["cream"], P["blue"]), (P["burg"], P["mustard"], P["cream"]),
            (P["orange"], P["cream"], P["teal"]), (P["red"], P["gold"], P["cream"]), (P["gold"], P["burg"], P["acid"]),
            (P["mauve"], P["cream"], P["wine"]), (P["mustard"], P["teal"], P["cream"]), (P["blue"], P["gold"], P["cream"]), (P["umber"], P["mustard"], P["cream"])]
    for (x, y), (c1, c2, c3) in zip(nodes, cols):
        r = 62 if (x, y) in (nodes[0], nodes[5], nodes[9]) else 54
        s += path(wcircle(x, y, r, 0.03), P["black"], fill=c1, sw=4)
        s += path(wcircle(x, y, r * 0.68, 0.04), None, fill=c2)
        s += path(wcircle(x, y, r * 0.38, 0.05), None, fill=c3)
        Dn = Dashes()
        dashes_along(Dn, wcircle_pts(x, y, r * 0.84, 0.02, n=60) + [wcircle_pts(x, y, r * 0.84, 0.02, n=60)[0]], 7, 6, 3.5, ["cream", "black"], jit=0.3)
        s += Dn.svg(0.85)
    # mycelium roots under Malkuth
    rng = random.Random(11)
    out = []
    for a in (1.2, 1.57, 1.9, 2.3, 0.85):
        mycelium(450, 1170, a, 140, P["cream"], 2.4, rng, out=out, step=8, spread=0.5, branch=0.08)
    for d, col, sw in out:
        s += path(d, col, sw=sw, extra=' opacity="0.8"')
    return doc(W, H, s, raster=raster, title="Tree of Life: ten spheres in an arched window with sacred geometry and mycelium roots")

def mycelium_bg(raster=False):
    W, H = 1600, 900
    rng = random.Random(5)
    out = []; nodes = []
    for i in range(14):
        x0 = rng.uniform(-50, W + 50); y0 = rng.choice([H + 10, -10, rng.uniform(0, H)])
        a = rng.uniform(0, 6.283)
        mycelium(x0, y0, a, rng.uniform(500, 900), P["cream"], 2.0, rng, out=out, nodes=nodes, step=10, spread=0.45, branch=0.05)
    s = ""
    for d, col, sw in out:
        s += path(d, col, sw=sw)
    for (x, y, sw) in nodes[:40]:
        s += '<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (f(x), f(y), f(2.5 + sw), P["acid"] if rng.random() < 0.3 else P["gold"])
    return doc(W, H, '<g opacity="0.38">' + s + '</g>', grain=False, raster=raster, title="Mycelium threads")

def vortex(raster=False):
    W = H = 1200
    c = 600
    s = '<rect width="1200" height="1200" fill="%s"/>' % P["brown"]
    D = Dashes()
    for k in range(30):
        r = 560 * 0.92 ** k + 10
        n = 18
        rot = k * 0.11
        pts = []
        for i in range(n * 2 + 1):
            a = rot + i / (n * 2) * 6.283
            rr = r if i % 2 == 0 else r * 0.86
            pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
        dashes_along(D, densify(pts, 4), 18 * (r / 560) + 4, 9 * (r / 560) + 3, 8 * (r / 560) + 2, DASH_COLS, jit=0.5)
    s += D.svg(0.95)
    s += path(wcircle(c, c, 26, 0.1), P["paper"], fill=P["gold"], sw=3)
    s += rays(c, c, 34, 110, 18, P["paper"], 2)
    return doc(W, H, s, raster=raster, title="Vortex mandala of zig-zag dash rings")

def reishi_sun(raster=False):
    W, H = 1600, 900
    s = '<rect width="800" height="900" fill="%s"/><rect x="800" width="800" height="900" fill="%s"/>' % (P["teal"], P["mustard"])
    # night half: moon rings + stars of dashes
    for i, col in enumerate((P["blue"], P["sky"], P["cream"], P["teal"], P["cream"])):
        s += path(wcircle(400, 260, 200 - i * 34, 0.015), None, fill=col)
    D = Dashes()
    rr = random.Random(3)
    for _ in range(110):
        x, y = rr.uniform(20, 780), rr.uniform(20, 560)
        if math.hypot(x - 400, y - 260) < 230: continue
        a = rr.uniform(0, 3.14)
        D.add(x, y, x + 8 * math.cos(a), y + 8 * math.sin(a), rr.choice(["cream", "gold", "sky"]), 4)
    # day half: sun with radiating lines
    s += D.svg(0.9)
    s += rays(1200, 260, 150, 360, 48, P["red"], 4)
    s += rays(1200, 260, 150, 300, 48, P["brown"], 2, rot=0.065)
    for i, col in enumerate((P["red"], P["gold"], P["orange"], P["gold"])):
        s += path(wcircle(1200, 260, 140 - i * 30, 0.02), P["brown"] if i == 0 else None, fill=col, sw=3)
    # split seam: zig-zag
    zz = [(800 + (14 if i % 2 else -14), i * 30) for i in range(31)]
    s += path(wline(zz, 1, 30), P["cream"], sw=5)
    # ground and mycelium
    ground = [(0, 640)] + [(x, 640 + 14 * math.sin(x / 140) + R.uniform(-4, 4)) for x in range(40, 1600, 40)] + [(1600, 640)]
    s += path(smooth(ground) + "L1600 900L0 900Z", None, fill=P["brown"])
    rng = random.Random(9); out = []; nodes = []
    for x0 in range(120, 1600, 220):
        mycelium(x0, 650, rng.uniform(1.0, 2.1), 260, P["cream"], 2.2, rng, out=out, nodes=nodes, step=8, spread=0.5, branch=0.09)
    for d, col, sw in out:
        s += path(d, col, sw=sw, extra=' opacity="0.85"')
    for (x, y, sw) in nodes[:30]:
        s += '<circle cx="%s" cy="%s" r="4" fill="%s"/>' % (f(x), f(y), P["acid"] if rng.random() < 0.4 else P["gold"])
    # log
    logp = jitter(densify([(380, 600), (1220, 585), (1240, 650), (370, 668)], 18), 3)
    s += path(smooth(logp, closed=True), P["black"], fill=P["umber"], sw=4)
    for y in (612, 628, 645):
        s += path(wline([(400, y), (1210, y - 8)], 2.5, 30), P["brown2"], sw=2)
    s += path(wcircle(1230, 618, 32, 0.06), P["black"], fill=P["cream2"], sw=4)
    for r in (22, 12):
        s += path(wcircle(1230, 618, r, 0.08), P["umber"], sw=2)
    # reishi shelves (kidney fans with growth bands)
    for (x, y, w, c1, c2) in ((520, 590, 170, P["red"], P["orange"]), (690, 585, 120, P["burg"], P["mustard"]), (960, 580, 150, P["red"], P["gold"]), (835, 590, 90, P["wine"], P["orange"])):
        for i, col in enumerate((c1, c2, c1, P["gold"])):
            k = 1 - i * 0.22
            fan = [(x + w / 2 * k * math.cos(t), y - w * 0.55 * k * math.sin(t)) for t in [j / 20 * math.pi for j in range(21)]]
            s += path(smooth(jitter(fan, 2)) + "Z", P["black"] if i == 0 else None, fill=col, sw=3)
    # coral fungi (branching) on the right
    def coral(x, y, a, L, d):
        out = ""
        if d == 0 or L < 10:
            return out + path(wcircle(x, y, 5, 0.1), None, fill=P["cream"])
        x2, y2 = x + L * math.cos(a), y + L * math.sin(a)
        out += path(wline([(x, y), (x2, y2)], 1.5, 10), P["orange"], sw=d * 2.4 + 2)
        for da in (-0.45, 0.4):
            out += coral(x2, y2, a + da + R.uniform(-0.1, 0.1), L * 0.72, d - 1)
        return out
    s += coral(1110, 590, -1.57, 60, 5)
    s += coral(1080, 595, -1.9, 44, 4)
    # mushrooms on the left, ferns between
    s += mushroom(250, 655, 130, 70, 90, P["gold"], P["cream"], P["black"], sw=4, spots=P["cream"])
    s += mushroom(160, 660, 80, 46, 60, P["mauve"], P["cream"], P["black"], sw=3)
    s += fern(1380, 650, -1.35, 220, P["acid"], 3)
    s += fern(1460, 655, -1.85, 180, P["cream"], 2.6)
    return doc(W, H, s, raster=raster, title="Split composition: night and day over a log with reishi, coral fungi and mycelium")

def face(cx, cy, w, h, skin, shade, line, sw=4, tilt=0):
    s = ""
    def rot(px, py):
        ca, sa = math.cos(tilt), math.sin(tilt)
        dx, dy = px - cx, py - cy
        return (cx + dx * ca - dy * sa, cy + dx * sa + dy * ca)
    oval = [rot(cx + w / 2 * math.cos(t) * (1 - 0.12 * max(0, math.sin(t))), cy + h / 2 * math.sin(t)) for t in [i / 40 * 6.283 for i in range(40)]]
    s += path(smooth(jitter(oval, 2), closed=True), line, fill=skin, sw=sw)
    # cheek shade
    sh = [rot(cx + w * 0.05 + w * 0.42 * math.cos(t), cy + h * 0.1 + h * 0.38 * math.sin(t)) for t in [i / 24 * 6.283 for i in range(24)]]
    s += path(smooth(jitter(sh, 2), closed=True), None, fill=shade, extra=' opacity="0.45"')
    # almond eyes, no pupils
    for ex in (-0.2, 0.2):
        ecx, ecy = cx + ex * w, cy - h * 0.08
        eye = [rot(ecx + w * 0.11 * math.cos(t), ecy + h * 0.045 * math.sin(t) * (1.2 if math.sin(t) < 0 else 0.8)) for t in [i / 20 * 6.283 for i in range(20)]]
        s += path(smooth(jitter(eye, 0.6), closed=True), line, fill=P["paper"], sw=sw * 0.7)
        brow = [rot(ecx - w * 0.13, ecy - h * 0.07), rot(ecx, ecy - h * 0.11), rot(ecx + w * 0.13, ecy - h * 0.07)]
        s += path(smooth(jitter(brow, 0.6)), line, sw=sw * 0.6)
    nose = [rot(cx - w * 0.02, cy - h * 0.06), rot(cx - w * 0.04, cy + h * 0.1), rot(cx + w * 0.05, cy + h * 0.12)]
    s += path(smooth(jitter(nose, 0.5)), line, sw=sw * 0.6)
    lip_t = [rot(cx - w * 0.15, cy + h * 0.23), rot(cx - w * 0.05, cy + h * 0.2), rot(cx, cy + h * 0.215), rot(cx + w * 0.05, cy + h * 0.2), rot(cx + w * 0.15, cy + h * 0.23)]
    lip_b = [rot(cx + w * 0.15, cy + h * 0.23), rot(cx, cy + h * 0.3), rot(cx - w * 0.15, cy + h * 0.23)]
    s += path(smooth(jitter(lip_t + lip_b, 0.5), closed=True), line, fill=P["red"], sw=sw * 0.6)
    # halo with tick marks
    halo = [rot(cx + w * 0.62 * math.cos(t), cy + h * 0.6 * math.sin(t)) for t in [math.pi * 1.05 + i / 16 * math.pi * 0.9 for i in range(17)]]
    s += path(smooth(jitter(halo, 1)), line, sw=sw * 0.6)
    for i in range(14):
        t = math.pi * 1.1 + i / 13 * math.pi * 0.8
        a = rot(cx + w * 0.66 * math.cos(t), cy + h * 0.64 * math.sin(t)); b = rot(cx + w * 0.74 * math.cos(t), cy + h * 0.72 * math.sin(t))
        s += path(wline([a, b], 0.4, 10), line, sw=sw * 0.5)
    return s

def circle_of_faces(raster=False):
    W = H = 1000
    c = 500
    s = path(wcircle(c, c, 490, 0.006), None, fill=P["brown"])
    D = Dashes()
    for r in (470, 445):
        pts = wcircle_pts(c, c, r, 0.004, n=200)
        dashes_along(D, pts + [pts[0]], 14, 9, 6, DASH_COLS, jit=0.3)
    s += D.svg(0.95)
    skins = [(P["gold"], P["orange"]), (P["mauve"], P["burg"]), (P["mustard"], P["red"]), (P["orange"], P["burg"]), (P["cream"], P["mauve"]), (P["mustard2"], P["umber"])]
    # translucent overlapping color fields, like layered paint
    for i in range(6):
        a = i / 6 * 6.283 - math.pi / 2
        s += path(wcircle(c + 150 * math.cos(a + 0.5), c + 150 * math.sin(a + 0.5), 150, 0.05), None, fill=skins[i][1], extra=' opacity="0.35"')
    for i in range(6):
        a = i / 6 * 6.283 - math.pi / 2
        x, y = c + 285 * math.cos(a), c + 285 * math.sin(a)
        s += face(x, y, 150, 190, skins[i][0], skins[i][1], P["black"], sw=4, tilt=a + math.pi / 2)
    # the lamp in the middle
    s += path(wcircle(c, c, 120, 0.03), None, fill=P["acid"], extra=' opacity="0.25"')
    s += path(wcircle(c, c, 80, 0.03), None, fill=P["gold"], extra=' opacity="0.45"')
    s += rays(c, c, 60, 120, 24, P["acid"], 2.5)
    s += path(wcircle(c, c - 10, 42, 0.04), P["black"], fill=P["paper"], sw=4)
    s += path(wline([(c - 18, c - 6), (c - 6, c - 6), (c, c - 22), (c + 6, c - 6), (c + 18, c - 6)], 0.5, 6), P["orange"], sw=3.5)
    s += path(smooth(jitter(densify([(c - 20, c + 28), (c + 20, c + 28), (c + 16, c + 50), (c - 16, c + 50), (c - 20, c + 28)], 8), 1)), P["black"], fill=P["umber"], sw=3)
    return doc(W, H, s, raster=raster, title="A circle of six faces around a small lamp")

def divider_triangles(raster=False):
    W, H = 1600, 64
    s = ""
    n = 64
    up, dn = [], []
    for i in range(n):
        x0 = i * W / n; x1 = (i + 1) * W / n; xm = (x0 + x1) / 2
        j = lambda: R.uniform(-0.8, 0.8)
        up.append("M%s %sL%s %sL%s %sZ" % (f(x0 + j()), f(44 + j()), f(xm + j()), f(8 + j()), f(x1 + j()), f(44 + j())))
    s += '<path d="%s" fill="%s"/>' % ("".join(up), P["black"])
    D = Dashes()
    dashes_along(D, densify([(0, 54), (W, 54)], 8), 16, 10, 5, ["gold", "red", "teal", "cream", "orange", "sky"], jit=0.8)
    s += D.svg(1)
    return doc(W, H, s, grain=False, raster=raster, title="Triangle and dash divider")

def divider_mycelium(raster=False):
    W, H = 1600, 90
    s = ""
    base = [(x, 45 + 10 * math.sin(x / 90)) for x in range(0, 1601, 40)]
    s += path(smooth(jitter(base, 2)), P["brown"], sw=3)
    rng = random.Random(21)
    for x in range(30, 1600, 70):
        y = 45 + 10 * math.sin(x / 90)
        a = rng.choice([-1, 1]) * rng.uniform(0.6, 1.3) + (-1.57 if rng.random() < 0.5 else 1.57)
        L = rng.uniform(14, 34)
        s += path(wline([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], 1.2, 8), P["brown"], sw=1.6)
        if rng.random() < 0.35:
            s += '<circle cx="%s" cy="%s" r="4" fill="%s"/>' % (f(x + L * math.cos(a)), f(y + L * math.sin(a)), rng.choice([P["gold"], P["acid"], P["red"], P["teal"]]))
    for x in (400, 800, 1200):
        s += mushroom(x, 50 + 10 * math.sin(x / 90), 46, 22, 26, P["red"] if x == 800 else P["gold"], P["cream"], P["brown"], sw=2.4, gills=False)
    return doc(W, H, s, grain=False, raster=raster, title="Mycelium thread divider")

# ---------- icons ----------
def icon_frame(bg, inner):
    s = path(wcircle(100, 100, 92, 0.02), P["black"], fill=bg, sw=4)
    s += path(wcircle(100, 100, 80, 0.025), P["cream"], sw=2, extra=' stroke-dasharray="6 7"')
    return s + inner

def icons(raster=False):
    ink = P["black"]
    out = {}
    out["icon-bolt"] = icon_frame(P["teal"], bolt(86, 42, 116, 56, P["gold"], ink, sw=4))
    out["icon-mushroom"] = icon_frame(P["gold"], mushroom(100, 150, 110, 56, 50, P["red"], P["cream"], ink, sw=4, spots=P["cream"]))
    out["icon-fern"] = icon_frame(P["burg"], fern(100, 168, -1.57, 130, P["acid"], 3.5, 11))
    out["icon-sun"] = icon_frame(P["blue"], rays(100, 100, 34, 70, 22, P["gold"], 3.5) + path(wcircle(100, 100, 30, 0.04), ink, fill=P["orange"], sw=4))
    # geometric beetle
    b = ""
    b += path(smooth(jitter([(100, 56), (128, 76), (130, 132), (100, 152), (70, 132), (72, 76)], 1), closed=True), ink, fill=P["orange"], sw=4)
    b += path("M72 80L128 80L100 104Z", ink, fill=P["cream"], sw=3)
    b += path(wline([(100, 104), (100, 150)], 0.5), ink, sw=3)
    b += path(smooth(jitter([(86, 46), (114, 46), (118, 60), (82, 60)], 0.6), closed=True), ink, fill=P["brown"], sw=3)
    for side in (-1, 1):
        for yy, dy in ((86, -14), (110, 0), (132, 14)):
            b += path(wline([(100 + side * 30, yy), (100 + side * 48, yy + dy), (100 + side * 52, yy + dy + 12)], 0.6, 8), ink, sw=4)
        b += path(wline([(100 + side * 8, 46), (100 + side * 18, 30)], 0.5), ink, sw=3)
    out["icon-beetle"] = icon_frame(P["mustard"], b)
    # lamp between hands
    l = path(wcircle(100, 86, 30, 0.04), ink, fill=P["paper"], sw=4)
    l += path(wline([(86, 90), (94, 90), (100, 76), (106, 90), (114, 90)], 0.4, 6), P["orange"], sw=3)
    l += path("M88 116L112 116L110 128L90 128Z", ink, fill=P["umber"], sw=3)
    l += path(wline([(44, 120), (66, 136), (90, 134)], 1, 8), P["cream"], sw=5) + path(wline([(156, 120), (134, 136), (110, 134)], 1, 8), P["cream"], sw=5)
    l += rays(100, 86, 38, 56, 14, P["acid"], 2.5)
    out["icon-lamp"] = icon_frame(P["teal"], l)
    # skateboard
    k = path(smooth(jitter([(46, 100), (62, 88), (138, 88), (154, 100), (138, 112), (62, 112)], 1), closed=True), ink, fill=P["red"], sw=4)
    for x in (72, 128):
        k += path(wcircle(x, 124, 10, 0.06), ink, fill=P["cream"], sw=3)
    k += path(wline([(70, 100), (130, 100)], 0.6), P["gold"], sw=4, extra=' stroke-dasharray="8 6"')
    out["icon-skate"] = icon_frame(P["sky"], k)
    # mask face
    out["icon-face"] = icon_frame(P["burg"], face(100, 104, 74, 96, P["gold"], P["orange"], ink, sw=3))
    # ring (circle of people): concentric rings
    rg = ""
    for i, col in enumerate((P["cream"], P["red"], P["gold"], P["teal"])):
        rg += path(wcircle(100, 100, 56 - i * 13, 0.04), ink, fill=col, sw=3)
    out["icon-ring"] = icon_frame(P["mauve"], rg)
    return {k: doc(200, 200, v, grain=False, raster=raster, title=k.replace("icon-", "") + " icon") for k, v in out.items()}

PIECES = [("hero-portal", hero_portal), ("code-mark", code_mark), ("code-mark-mono", lambda raster=False: code_mark(raster, mono=True)),
          ("tree-of-life", tree_of_life), ("mycelium-bg", mycelium_bg), ("vortex-mandala", vortex), ("reishi-sun", reishi_sun),
          ("circle-of-faces", circle_of_faces), ("divider-triangles", divider_triangles), ("divider-mycelium", divider_mycelium)]

def main():
    for d in ("svg", "svg-raster"):
        os.makedirs(os.path.join(OUT, d), exist_ok=True)
    for raster, d in ((False, "svg"), (True, "svg-raster")):
        R.seed(777)
        for name, fn in PIECES:
            open(os.path.join(OUT, d, name + ".svg"), "w").write(fn(raster=raster))
        for name, svg in icons(raster).items():
            open(os.path.join(OUT, d, name + ".svg"), "w").write(svg)
    print("ok")

if __name__ == "__main__":
    main()
