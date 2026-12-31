"""Soft headline font from Fraunces (SIL OFL 1.1): soft axis at its end, thinner parts thickened, every corner rounded, calm f, j and J.
usage: build.py   writes ontarget-soft-600.woff2 and .ttf. Name "On Target Soft": not Fraunces, and no other maker's name."""
import os
import numpy as np
from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from shapely.geometry import Polygon
from shapely.ops import unary_union
import pathops

OPSZ, WGHT, GROW, ROUND = 78, 640, 9, 34   # font units of 2000 per em
TRACK, SPACE = 10, 60   # air left and right of every letter, and extra word space: the site sets headlines 0.02em tight
CHARS = "".join(map(chr, range(0x20, 0x7F))) + "\u00a0©®°·×÷ÀÁÂÃÇÈÉÊÍÑÓÔÕÚÜàáâãçèéêíñóôõúü¿¡«»→–—‘’“”•…™"

def flat(gs, name, scale=1.0, steps=14):
    """The glyph's contours as point lists, curves cut into short lines, overlaps already merged."""
    path = pathops.Path(); gs[name].draw(path.getPen(glyphSet=gs)); path.simplify(fix_winding=True, keep_starting_points=False)
    out, cur = [], []
    for verb, pts in path.segments:
        if verb == "moveTo": cur = [pts[0]]
        elif verb == "lineTo": cur.append(pts[0])
        elif verb == "curveTo":
            a, (b, c, d) = cur[-1], pts
            cur += [tuple((1-t)**3*a[i]+3*(1-t)**2*t*b[i]+3*(1-t)*t*t*c[i]+t**3*d[i] for i in (0,1)) for t in (k/steps for k in range(1, steps+1))]
        elif verb == "qCurveTo":
            on = pts[-1]; offs = list(pts[:-1])
            for k, q in enumerate(offs):
                e = on if k == len(offs)-1 else tuple((q[i]+offs[k+1][i])/2 for i in (0,1)); a = cur[-1]
                cur += [tuple((1-t)**2*a[i]+2*(1-t)*t*q[i]+t*t*e[i] for i in (0,1)) for t in (j/steps for j in range(1, steps+1))]
        elif verb in ("closePath", "endPath"): out.append(cur); cur = []
    return [[(x*scale, y*scale) for x, y in c] for c in out if len(c) > 2]

def shape(contours):
    """Even-odd union, so counters stay open."""
    g = Polygon()
    for c in sorted(contours, key=lambda c: -abs(Polygon(c).area)): g = g.symmetric_difference(Polygon(c).buffer(0))
    return g

def soften(g):
    q = dict(quad_segs=24, join_style="round")
    r = ROUND
    # outer corners: shrink then grow, never more than a third of a thin stroke; inner corners: grow then shrink
    while r > 4 and g.buffer(-r, **q).buffer(r, **q).area < 0.985*g.area: r -= 3
    g = g.buffer(-r, **q).buffer(r + GROW, **q)
    return g.buffer(ROUND*0.6, **q).buffer(-ROUND*0.6, **q)

def fit(P, a, b, err):
    """Points -> cubic curves with the given end directions, split where the error is largest (Schneider)."""
    n = len(P)
    if n == 2:
        d = np.linalg.norm(P[1]-P[0])/3; return [(P[0]+a*d, P[1]+b*d, P[1])]
    u = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); u /= u[-1]
    for _ in range(6):
        s = 1-u; B = np.stack([s**3, 3*s*s*u, 3*s*u*u, u**3], 1)
        A1, A2 = a*B[:, 1:2], b*B[:, 2:3]; T = P - (B[:, :1]+B[:, 1:2])*P[0] - (B[:, 2:3]+B[:, 3:])*P[-1]
        C = np.array([[(A1*A1).sum(), (A1*A2).sum()], [(A1*A2).sum(), (A2*A2).sum()]]); X = np.array([(A1*T).sum(), (A2*T).sum()])
        L = np.linalg.norm(P[-1]-P[0]); al = np.linalg.solve(C, X) if abs(np.linalg.det(C)) > 1e-9 else np.array([L/3, L/3])
        if al.min() < 1e-3*L: al = np.array([L/3, L/3])
        c = np.array([P[0], P[0]+a*al[0], P[-1]+b*al[1], P[-1]]); Q = B @ c
        e = np.linalg.norm(Q-P, axis=1); k = int(e[1:-1].argmax())+1
        if e[k] < err: return [tuple(c[1:])]
        d1 = 3*(s[:, None]**2*(c[1]-c[0]) + 2*(s*u)[:, None]*(c[2]-c[1]) + u[:, None]**2*(c[3]-c[2]))
        d2 = 6*(s[:, None]*(c[2]-2*c[1]+c[0]) + u[:, None]*(c[3]-2*c[2]+c[1]))
        den = (d1*d1).sum(1) + ((Q-P)*d2).sum(1); u = np.clip(u - np.where(abs(den) > 1e-9, ((Q-P)*d1).sum(1)/np.where(den == 0, 1, den), 0), 0, 1)
        if (np.diff(u) <= 0).any(): break
    m = P[k-1]-P[k+1]; m = m/(np.linalg.norm(m) or 1)
    return fit(P[:k+1], a, m, err) + fit(P[k:], -m, b, err)

def smooth(ring):
    """Closed ring -> few smooth curves, never more than about 1/2000 em off the line."""
    P = np.array(ring.simplify(0.1).segmentize(12).coords)
    m = P[1]-P[-2]; m = m/np.linalg.norm(m)
    return tuple(P[0]), [tuple(tuple(q) for q in s) for s in fit(P, m, -m, 0.7)]

def draw(g, dx=0):
    tt = TTGlyphPen(None); pen = Cu2QuPen(tt, max_err=0.5, reverse_direction=False)
    for poly in getattr(g, "geoms", [g]):
        if poly.is_empty: continue
        for ring, ccw in [(poly.exterior, False)] + [(h, True) for h in poly.interiors]:
            if ring.is_ccw != ccw: ring = type(ring)(list(ring.coords)[::-1])
            start, segs = smooth(ring); m = lambda p: (p[0]+dx, p[1])
            pen.moveTo(m(start))
            for a, b, c in segs: pen.curveTo(m(a), m(b), m(c))
            pen.closePath()
    return tt.glyph()

f = TTFont("src/Fraunces-VF.ttf")
o = subset.Options(); o.layout_features = ["kern", "mark", "mkmk", "ccmp"]; o.glyph_names = True; o.hinting = False; o.name_IDs = ["*"]
s = subset.Subsetter(o); s.populate(text=CHARS); s.subset(f)
f = instantiateVariableFont(f, {"opsz": OPSZ, "wght": WGHT, "SOFT": 100, "WONK": 0})
gs, cmap, new = f.getGlyphSet(), f.getBestCmap(), {}
# Fraunces curls its f, j and J; all three come from Literata, scaled so that bar and height match
lit = instantiateVariableFont(TTFont("src/Literata-VF.ttf"), {"opsz": 36, "wght": WGHT}); lgs, lcmap = lit.getGlyphSet(), lit.getBestCmap()
k = 0.91*f["head"].unitsPerEm/lit["head"].unitsPerEm
CALM = {cmap[ord(ch)]: lcmap[ord(ch)] for ch in "fjJ&"}
top = lambda s, n: max(y for c in flat(s, n) for _, y in c)
kJ = top(gs, cmap[ord("H")])/top(lgs, lcmap[ord("H")])  # capitals have their own height
for g in f.getGlyphOrder():
    own = CALM.get(g)
    kk = kJ if g in (cmap[ord("J")], cmap[ord("&")]) else k; c = flat(lgs, own, kk) if own else flat(gs, g)
    if not c: continue
    new[g] = draw(soften(shape(c)), GROW)
    if own: f["hmtx"][g] = (round(lit["hmtx"][own][0]*kk), 0)
for g, gl in new.items():
    f["glyf"][g] = gl; gl.recalcBounds(f["glyf"]); f["hmtx"][g] = (f["hmtx"][g][0] + 2*GROW, gl.xMin)
for g, (w, l) in list(f["hmtx"].metrics.items()):
    if g in new:
        f["glyf"][g].coordinates.translate((TRACK, 0)); f["glyf"][g].recalcBounds(f["glyf"]); f["hmtx"][g] = (w + 2*TRACK, l + TRACK)
    elif w: f["hmtx"][g] = (w + SPACE + (0 if g in (cmap[0x20], cmap[0xA0]) else -SPACE), l)
for r in f["name"].names[:]:
    if r.nameID in (0, 13, 14): continue
    f["name"].removeNames(nameID=r.nameID)
for i, v in {1: "On Target Soft", 2: "Regular", 3: "On Target Soft 1.5 2026-12-31", 4: "On Target Soft", 5: "Version 1.500", 6: "OnTargetSoft",
             10: "Changed from Fraunces by The Fraunces Project Authors (SIL OFL 1.1); the letters f, j, J and the & from Literata (SIL OFL 1.1)."}.items(): f["name"].setName(v, i, 3, 1, 0x409)
for t in ("STAT", "avar", "gasp", "fpgm", "prep", "cvt ", "DSIG", "MVAR", "HVAR"): 
    if t in f: del f[t]
f["OS/2"].usWeightClass = 600; f.save("ontarget-soft-600.ttf"); f.flavor = "woff2"; f.save("ontarget-soft-600.woff2")
print("glyphs", len(new), "points", sum(len(f["glyf"][g].coordinates) for g in new), "woff2 KB", os.path.getsize("ontarget-soft-600.woff2")//1024)
