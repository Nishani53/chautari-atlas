#!/usr/bin/env python3
"""Draw the header picture (assets/hero.svg): a bar-pipal chautari at Himalayan sunrise.

Generated, not hand-drawn, so it can be re-tuned: change SEED or the palette and run
    python3 scripts/make_hero.py
"""
import math
import random
from pathlib import Path

SEED = 11
W, H = 760, 420
OUT = Path(__file__).resolve().parent.parent / "assets" / "hero.svg"
rnd = random.Random(SEED)
f = lambda v: f"{v:.1f}"


def ridge(y0, amp, step, rough, seed):
    r = random.Random(seed)
    pts, y = [], y0
    for x in range(-20, W + 40, step):
        y = y0 + amp * math.sin(x / 140 + seed) + r.uniform(-rough, rough)
        pts.append((x, y))
    d = f"M-20 {H} " + " ".join(f"L{f(x)} {f(y)}" for x, y in pts) + f" L{W + 40} {H}Z"
    return d


def peaks():
    """Snow range: each mountain is a jagged polygon split into a sunlit and a shaded face."""
    out = []
    mounts = [(-10, 176, 150), (95, 128, 120), (215, 150, 110), (330, 104, 150), (470, 136, 120), (590, 112, 140), (720, 150, 120)]
    for px, py, half in mounts:
        base = 232
        r = random.Random(px)
        left = [(px - half, base)]
        right = [(px + half, base)]
        for t in (0.75, 0.5, 0.25):
            left.append((px - half * t + r.uniform(-8, 8), py + (base - py) * t + r.uniform(-6, 6)))
            right.append((px + half * t + r.uniform(-8, 8), py + (base - py) * t + r.uniform(-6, 6)))
        # crest line wandering down the middle splits light from shade
        crest = [(px, py)]
        for t in (0.25, 0.5, 0.75, 1.0):
            crest.append((px + r.uniform(-10, 18) * t + 10 * t, py + (base - py) * t))
        lit = left + [(px, py)] + crest[1:]
        lit = [left[0]] + left[1:][::1] + crest  # left flank up, then crest down
        lit_d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in [left[0]] + sorted(left[1:], key=lambda q: -q[1]) + crest)
        shade_d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in crest + sorted(right[1:], key=lambda q: q[1])[::-1] + [right[0]])
        whole_d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in [left[0]] + sorted(left[1:], key=lambda q: -q[1]) + [(px, py)] + sorted(right[1:], key=lambda q: q[1]) + [right[0]]) + "Z"
        out.append(f'<path d="{whole_d}" fill="url(#snowShade)"/>')
        out.append(f'<path d="{lit_d}Z" fill="url(#snowLit)"/>')
        # rock streaks
        for k in range(3):
            sx = px + r.uniform(-half * .5, half * .5)
            sy = py + (base - py) * r.uniform(.35, .7)
            out.append(f'<path d="M{f(sx)} {f(sy)} l {f(r.uniform(-6, 6))} {f(r.uniform(10, 22))}" stroke="#9a7c9e" stroke-opacity=".45" stroke-width="1.6" stroke-linecap="round"/>')
    return "\n".join(out)


def crown(cx, cy, rx, ry, n, palette, lit, seed):
    r = random.Random(seed)
    blobs = []
    for _ in range(n):
        a = r.uniform(0, 2 * math.pi)
        d = math.sqrt(r.random())
        x = cx + math.cos(a) * rx * d
        y = cy + math.sin(a) * ry * d * (0.85 if math.sin(a) > 0 else 1)
        rad = r.uniform(6, 14) * (1.15 - 0.35 * d)
        # light from upper left
        t = ((cx - x) / rx * 0.6 + (cy - y) / ry * 0.8 + 1.4) / 2.8
        t = max(0, min(1, t + r.uniform(-0.12, 0.12)))
        col = palette[min(len(palette) - 1, int(t * len(palette)))]
        blobs.append((y, x, rad, col, t))
    blobs.sort()  # back (top) first so lower clusters overlap
    out = [f'<ellipse cx="{f(cx)}" cy="{f(cy + 6)}" rx="{f(rx * .92)}" ry="{f(ry * .9)}" fill="{palette[0]}"/>']
    for y, x, rad, col, t in blobs:
        out.append(f'<ellipse cx="{f(x)}" cy="{f(y)}" rx="{f(rad * 1.12)}" ry="{f(rad)}" fill="{col}"/>')
        if t > 0.72 and r.random() < 0.55:
            out.append(f'<ellipse cx="{f(x - rad * .3)}" cy="{f(y - rad * .35)}" rx="{f(rad * .55)}" ry="{f(rad * .38)}" fill="{lit}" opacity=".55"/>')
    return "\n".join(out)


def stones(x0, y0, x1, y1, rows, light, dark, seed):
    r = random.Random(seed)
    out = []
    h = (y1 - y0) / rows
    for i in range(rows):
        y = y0 + i * h
        x = x0 + (r.uniform(0, 14) if i % 2 else 0)
        while x < x1:
            w = r.uniform(16, 34)
            ww = min(w, x1 - x)
            c = light if r.random() < 0.55 else dark
            out.append(f'<rect x="{f(x + .8)}" y="{f(y + .8)}" width="{f(ww - 1.6)}" height="{f(h - 1.6)}" rx="2" fill="{c}"/>')
            x += w
    return "\n".join(out)


pipal = ["#24563a", "#2d6a43", "#3a7d4c", "#4b9156", "#62a660", "#80b86a"]
bar = ["#1d4a33", "#245a3b", "#2e6b42", "#3b7c48", "#4f8f52"]

TX = 560  # tree centre
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMax slice" role="img" aria-label="A bar and pipal tree on a stone chautari, with the Himalaya at sunrise">
<defs>
  <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#3b3f78"/>
    <stop offset=".34" stop-color="#b65a7a"/>
    <stop offset=".62" stop-color="#f28a4b"/>
    <stop offset=".85" stop-color="#ffc27a"/>
    <stop offset="1" stop-color="#ffe0a8"/>
  </linearGradient>
  <radialGradient id="sun" cx="190" cy="120" r="300" gradientUnits="userSpaceOnUse">
    <stop offset="0" stop-color="#fff6d8" stop-opacity="1"/>
    <stop offset=".12" stop-color="#ffe2a0" stop-opacity=".9"/>
    <stop offset=".45" stop-color="#ffb36b" stop-opacity=".35"/>
    <stop offset="1" stop-color="#ff9a5a" stop-opacity="0"/>
  </radialGradient>
  <linearGradient id="snowLit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3e6"/><stop offset="1" stop-color="#ffc9a8"/></linearGradient>
  <linearGradient id="snowShade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c7a0bd"/><stop offset="1" stop-color="#a98bb3"/></linearGradient>
  <linearGradient id="r1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#a57f9f"/><stop offset="1" stop-color="#b98f9c"/></linearGradient>
  <linearGradient id="r2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7d6a8f"/><stop offset="1" stop-color="#8f7790"/></linearGradient>
  <linearGradient id="r3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4f6a74"/><stop offset="1" stop-color="#58706e"/></linearGradient>
  <linearGradient id="r4" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#36614f"/><stop offset="1" stop-color="#2c5444"/></linearGradient>
  <linearGradient id="ground" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a4f33"/><stop offset="1" stop-color="#16301f"/></linearGradient>
  <linearGradient id="haze" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffd2a0" stop-opacity="0"/><stop offset="1" stop-color="#ffcf9e" stop-opacity=".55"/></linearGradient>
  <linearGradient id="trunk" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8a6346"/><stop offset=".45" stop-color="#6b4a33"/><stop offset="1" stop-color="#3f2a1d"/></linearGradient>
  <linearGradient id="top" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1dcc0"/><stop offset="1" stop-color="#d9bf9c"/></linearGradient>
  <filter id="grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" seed="4" result="n"/>
    <feColorMatrix type="saturate" values="0"/>
    <feComponentTransfer><feFuncA type="table" tableValues="0 .09"/></feComponentTransfer>
    <feBlend in2="SourceGraphic" mode="overlay"/>
  </filter>
  <filter id="soft"><feGaussianBlur stdDeviation="1.2"/></filter>
</defs>
<g filter="url(#grain)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<rect width="{W}" height="{H}" fill="url(#sun)"/>
<circle cx="190" cy="120" r="22" fill="#fff7de"/>
{peaks()}
<path d="{ridge(226, 10, 24, 6, 1)}" fill="url(#r1)"/>
<rect y="200" width="{W}" height="60" fill="url(#haze)"/>
<path d="{ridge(252, 14, 22, 7, 2)}" fill="url(#r2)"/>
<path d="{ridge(282, 16, 20, 6, 3)}" fill="url(#r3)"/>
<rect y="250" width="{W}" height="60" fill="url(#haze)" opacity=".6"/>
'''
# terraced hillside on the near ridge
terr = []
for i in range(9):
    y = 300 + i * 9
    terr.append(f'<path d="M-20 {y + 14} C 120 {y - 6}, 260 {y + 10}, 420 {y - 2} S 640 {y + 8}, 780 {y - 4}" stroke="#7fa063" stroke-opacity="{.35 - i * .03:.2f}" stroke-width="1.4" fill="none"/>')
svg += f'<path d="{ridge(306, 12, 18, 4, 4)}" fill="url(#r4)"/>\n' + "\n".join(terr) + "\n"
# birds
for bx, by, s in [(270, 92, 1), (292, 102, .8), (252, 108, .7)]:
    svg += f'<path d="M{bx} {by} q {4*s} {-4*s} {8*s} 0 q {4*s} {-4*s} {8*s} 0" stroke="#5a3a4a" stroke-width="1.3" fill="none" stroke-linecap="round"/>\n'
# foreground ground
svg += f'<path d="M-20 {H} L-20 352 C 160 336, 320 350, 470 344 C 600 338, 690 346, 780 340 L780 {H}Z" fill="url(#ground)"/>\n'
# trail curving to the chautari
svg += f'<path d="M120 {H} C 220 400, 360 388, {TX - 90} 374 L {TX - 70} 380 C 380 396, 260 410, 200 {H}Z" fill="#c9a77e" opacity=".55"/>\n'
# shadow under tree
svg += f'<ellipse cx="{TX + 10}" cy="382" rx="150" ry="14" fill="#0d1f14" opacity=".45" filter="url(#soft)"/>\n'
# platform: two tiers of dressed stone
svg += f'<path d="M{TX-120} 380 L{TX+130} 380 L{TX+124} 360 L{TX-114} 360Z" fill="#8c7558"/>\n'
svg += stones(TX - 114, 360, TX + 124, 380, 2, "#c9b08c", "#a98f6c", 5) + "\n"
svg += f'<rect x="{TX-118}" y="355" width="246" height="6" rx="2" fill="url(#top)"/>\n'
svg += f'<path d="M{TX-86} 356 L{TX+96} 356 L{TX+90} 338 L{TX-80} 338Z" fill="#8c7558"/>\n'
svg += stones(TX - 80, 338, TX + 90, 356, 2, "#d3bb96", "#b29a75", 6) + "\n"
svg += f'<rect x="{TX-84}" y="333" width="178" height="6" rx="2" fill="url(#top)"/>\n'
# trunks (bar on left, pipal on right), with buttress roots
svg += f'<path d="M{TX-40} 336 C {TX-30} 300, {TX-40} 262, {TX-50} 214 L {TX-16} 214 C {TX-8} 262, {TX-2} 300, {TX+4} 336 C {TX-8} 328, {TX-26} 328, {TX-40} 336Z" fill="url(#trunk)"/>\n'
svg += f'<path d="M{TX+2} 336 C {TX+8} 296, {TX+14} 258, {TX+26} 206 L {TX+54} 210 C {TX+42} 258, {TX+38} 300, {TX+44} 336Z" fill="url(#trunk)"/>\n'
svg += f'<path d="M{TX-40} 336 C {TX-30} 326, {TX-24} 326, {TX-22} 318 M{TX+40} 336 C {TX+32} 326, {TX+30} 322, {TX+30} 314" stroke="#4a3222" stroke-width="5" stroke-linecap="round" fill="none"/>\n'
# branches
for d in [f"M{TX-30} 236 C {TX-70} 214, {TX-110} 206, {TX-150} 196",
          f"M{TX+36} 232 C {TX+80} 210, {TX+120} 206, {TX+160} 188",
          f"M{TX-20} 250 C {TX-40} 226, {TX-30} 190, {TX-10} 160",
          f"M{TX+30} 244 C {TX+30} 210, {TX+50} 180, {TX+70} 158"]:
    svg += f'<path d="{d}" stroke="#4f3524" stroke-width="7" stroke-linecap="round" fill="none"/>\n'
# aerial roots of the bar tree
for k in range(7):
    x = TX - 140 + k * 14 + rnd.uniform(-4, 4)
    svg += f'<path d="M{f(x)} {f(205 + rnd.uniform(0, 8))} q {f(rnd.uniform(-3, 3))} 40 {f(rnd.uniform(-2, 2))} {f(rnd.uniform(60, 120))}" stroke="#5b3f2b" stroke-opacity=".7" stroke-width="1.4" fill="none"/>\n'
# crowns: bar (darker, wide, left) behind pipal (lighter, right)
svg += crown(TX - 70, 170, 118, 60, 420, bar, "#a9c97f", 21) + "\n"
svg += crown(TX + 72, 150, 116, 70, 460, pipal, "#e2ec9f", 22) + "\n"
# a doko (carrying basket) resting on the platform
dx = TX - 104
svg += f'<path d="M{dx} 355 L{dx-10} 328 L{dx+20} 328 L{dx+12} 355Z" fill="#a8743f"/>\n'
for j in range(5):
    y = 331 + j * 5
    svg += f'<path d="M{dx-9+j*0.4} {y} L{dx+19-j*0.4} {y}" stroke="#7a5128" stroke-width="1"/>\n'
svg += f'<path d="M{dx-11} 328 L{dx+21} 328" stroke="#6b4623" stroke-width="2.4" stroke-linecap="round"/>\n'
svg += f'<path d="M{dx+16} 330 C {dx+30} 316, {dx+34} 340, {dx+22} 350" stroke="#6b4623" stroke-width="1.2" fill="none"/>\n'
# grass tufts
for k in range(40):
    x = rnd.uniform(0, W)
    y = rnd.uniform(370, H)
    h = rnd.uniform(4, 10)
    svg += f'<path d="M{f(x)} {f(y)} l -2 {f(-h)} M{f(x)} {f(y)} l 1 {f(-h * 1.1)} M{f(x)} {f(y)} l 3 {f(-h * .8)}" stroke="#4d7a45" stroke-opacity=".7" stroke-width="1"/>\n'
svg += "</g>\n</svg>\n"
OUT.write_text(svg)
print(f"Wrote {OUT} ({len(svg) // 1024} KB)")
