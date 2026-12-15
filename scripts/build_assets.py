"""Builds every SVG in ../assets for the GitHub profile README.

Design language: dark glass surfaces given physical depth -- extruded "keycap" cards with a bevel,
light sheen and ground shadow, extruded 3D lettering, isometric blocks, and a rotating wireframe
icosahedron over a perspective floor in the header. Pure SVG + CSS/SMIL animation (no JS, no
external fonts or images), so it renders inside GitHub's <img> sandbox.

Run:  python scripts/build_assets.py
"""
import json
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets")

FONT = ('.t{font-family:-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,Inter,Helvetica,Arial,sans-serif}'
        '.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}')
BASE_CSS = FONT + """
.in{animation:in .9s cubic-bezier(.2,.8,.2,1) both}
.pulse{animation:pulse 2s ease-in-out infinite}
.bob{animation:bob 6s ease-in-out infinite}
@keyframes in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
@keyframes pulse{0%,100%{opacity:1}50%{opacity:.35}}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}
"""

INK = "#f8fafc"
MUTED = "#94a3b8"
DIM = "#64748b"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---------------------------------------------------------------- text metrics (approx. Helvetica)
_W = {**{c: .28 for c in "iljI.,:;|!'"}, **{c: .34 for c in "frt()[]-"}, **{c: .5 for c in "sczyvxk"},
      **{c: .85 for c in "mwMW"}, " ": .28, "&": .68, "→": .9, "·": .3, "@": .95}


def text_w(s, size, bold=False):
    w = 0.0
    for c in s:
        if c in _W:
            w += _W[c]
        elif c.isdigit():
            w += .556
        elif c.isupper():
            w += .68
        else:
            w += .55
    return w * size * (1.07 if bold else 1.0)


def svg(w, h, label, body, css="", defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}">\n<style>{BASE_CSS}{css}</style>\n<defs>{defs}</defs>\n{body}\n</svg>\n')


def write(name, content):
    with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(f"  {name:28s} {len(content.encode()):>7,d} bytes")


# ---------------------------------------------------------------- shared 3D primitives
def common_defs(p, accent, accent2):
    """Gradients/filters used by card3d. `p` namespaces the ids."""
    return f"""
<linearGradient id="{p}face" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a2046"/><stop offset=".5" stop-color="#11163a"/><stop offset="1" stop-color="#0b0f26"/></linearGradient>
<linearGradient id="{p}side" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{accent}" stop-opacity=".55"/><stop offset="1" stop-color="#05070f"/></linearGradient>
<linearGradient id="{p}sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".11"/><stop offset=".35" stop-color="#ffffff" stop-opacity=".02"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>
<linearGradient id="{p}bevel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".32"/><stop offset=".25" stop-color="#ffffff" stop-opacity=".08"/><stop offset="1" stop-color="#ffffff" stop-opacity=".02"/></linearGradient>
<linearGradient id="{p}ac" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{accent}"/><stop offset="1" stop-color="{accent2}"/></linearGradient>
<linearGradient id="{p}rim" x1="0" x2="1"><stop offset="0" stop-color="{accent}" stop-opacity="0"/><stop offset=".5" stop-color="{accent}"/><stop offset="1" stop-color="{accent2}" stop-opacity="0"/></linearGradient>
<filter id="{p}shadow" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="10"/></filter>
<filter id="{p}glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="40"/></filter>"""


def card3d(p, x, y, w, h, rx=22, depth=10, accent="#a78bfa", glow=None, shadow=True):
    """A raised slab: ground shadow, extruded side, face, sheen and bevel highlight."""
    out = []
    if shadow:
        out.append(f'<rect x="{x + 14}" y="{y + depth + 14}" width="{w - 28}" height="{h - 10}" rx="{rx}" '
                   f'fill="#000000" opacity=".55" filter="url(#{p}shadow)"/>')
    out.append(f'<rect x="{x}" y="{y + depth}" width="{w}" height="{h}" rx="{rx}" fill="url(#{p}side)"/>')
    out.append(f'<rect x="{x + .5}" y="{y + depth + .5}" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="none" '
               f'stroke="{accent}" stroke-opacity=".35"/>')
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{p}face)"/>')
    if glow:
        out.append(glow)
    out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{p}sheen)"/>')
    out.append(f'<rect x="{x + .75}" y="{y + .75}" width="{w - 1.5}" height="{h - 1.5}" rx="{rx - .75}" fill="none" '
               f'stroke="url(#{p}bevel)" stroke-width="1.5"/>')
    out.append(f'<rect x="{x + w * .2}" y="{y}" width="{w * .6}" height="1.5" fill="url(#{p}rim)"/>')
    return "\n".join(out)


def extruded_text(x, y, text, size, front, side="#2e1065", layers=6, cls="t", weight=800, ls="-1", anchor="start"):
    """Lettering with physical depth: stacked offset copies behind a gradient front face."""
    a = f' text-anchor="{anchor}"' if anchor != "start" else ""
    out = []
    for i in range(layers, 0, -1):
        op = .35 + .65 * (1 - i / layers)
        out.append(f'<text class="{cls}" x="{x + i * .6:.1f}" y="{y + i * 1.1:.1f}" fill="{side}" fill-opacity="{op:.2f}" '
                   f'font-size="{size}" font-weight="{weight}" letter-spacing="{ls}"{a}>{esc(text)}</text>')
    out.append(f'<text class="{cls}" x="{x}" y="{y}" fill="{front}" font-size="{size}" font-weight="{weight}" '
               f'letter-spacing="{ls}"{a}>{esc(text)}</text>')
    return "\n".join(out)


def iso_block(cx, cy, a, t, top, left, right, stroke="#ffffff", extra=""):
    """Isometric block; (cx, cy) is the centre of the top face, `a` its half-width, `t` its height."""
    h = a / 2
    return (f'<g{extra}>'
            f'<polygon points="{cx - a},{cy} {cx},{cy + h} {cx},{cy + h + t} {cx - a},{cy + t}" fill="{left}"/>'
            f'<polygon points="{cx + a},{cy} {cx},{cy + h} {cx},{cy + h + t} {cx + a},{cy + t}" fill="{right}"/>'
            f'<polygon points="{cx},{cy - h} {cx + a},{cy} {cx},{cy + h} {cx - a},{cy}" fill="{top}" '
            f'stroke="{stroke}" stroke-opacity=".35" stroke-width="1"/></g>')


def pill(x, y, label, color, size=12.5, h=26, text_fill="#e2e8f0", depth=3, pad=26):
    """3D chip: a small extruded capsule. Returns (svg, width)."""
    w = text_w(label, size, True) + pad
    r = h / 2
    s = (f'<rect x="{x:.1f}" y="{y + depth}" width="{w:.1f}" height="{h}" rx="{r}" fill="{color}" fill-opacity=".28"/>'
         f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{r}" fill="#121735"/>'
         f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h}" rx="{r}" fill="{color}" fill-opacity=".14" '
         f'stroke="{color}" stroke-opacity=".5"/>'
         f'<rect x="{x + r:.1f}" y="{y + 1}" width="{max(w - 2 * r, 0):.1f}" height="1" fill="#ffffff" fill-opacity=".25"/>'
         f'<text class="t" x="{x + w / 2:.1f}" y="{y + h / 2 + size * .36:.1f}" fill="{text_fill}" font-size="{size}" '
         f'font-weight="600" text-anchor="middle">{esc(label)}</text>')
    return s, w


def pill_row(x0, y, labels, color, max_x, gap=8, row_gap=34, **kw):
    out, x = [], x0
    for lab in labels:
        w = text_w(lab, kw.get("size", 12.5), True) + kw.get("pad", 26)
        if x + w > max_x:
            x, y = x0, y + row_gap
        s, w = pill(x, y, lab, color, **kw)
        out.append(s)
        x += w + gap
    return "\n".join(out), y


# ---------------------------------------------------------------- header
def icosahedron_frames(n_frames, cx, cy, r):
    phi = (1 + 5 ** .5) / 2
    vs = []
    for a, b in ((1, phi), (-1, phi), (1, -phi), (-1, -phi)):
        vs += [(0, a, b), (a, b, 0), (b, 0, a)]
    norm = math.sqrt(1 + phi * phi)
    vs = [(x / norm, y / norm, z / norm) for x, y, z in vs]
    edges = [(i, j) for i in range(12) for j in range(i + 1, 12)
             if abs(math.dist(vs[i], vs[j]) - 2 / norm) < 1e-6]
    tilt = math.radians(24)
    frames = []
    for f in range(n_frames + 1):
        th = 2 * math.pi * f / n_frames
        pts = []
        for x, y, z in vs:
            x1, z1 = x * math.cos(th) + z * math.sin(th), -x * math.sin(th) + z * math.cos(th)  # spin (Y)
            y1, z2 = y * math.cos(tilt) - z1 * math.sin(tilt), y * math.sin(tilt) + z1 * math.cos(tilt)  # tilt (X)
            s = 3.2 / (3.2 - z2)  # perspective
            pts.append((cx + x1 * r * s, cy + y1 * r * s, z2))
        frames.append(pts)
    return frames, edges


def build_header():
    W, H = 1200, 380
    HZ = 268  # horizon
    rnd = random.Random(7)
    css = """
.fade{animation:in 1s cubic-bezier(.2,.8,.2,1) both}.d1{animation-delay:.15s}.d2{animation-delay:.3s}.d3{animation-delay:.45s}
.orb1{animation:drift1 14s ease-in-out infinite}.orb2{animation:drift2 18s ease-in-out infinite}
@keyframes drift1{0%,100%{transform:translate(0,0)}50%{transform:translate(60px,30px)}}
@keyframes drift2{0%,100%{transform:translate(0,0)}50%{transform:translate(-70px,-20px)}}
.line{opacity:0;animation:cycle 12s infinite}.l1{opacity:1}.l2{animation-delay:3s}.l3{animation-delay:6s}.l4{animation-delay:9s}
@keyframes cycle{0%{opacity:0;transform:translateY(8px)}4%,22%{opacity:1;transform:none}26%,100%{opacity:0;transform:translateY(-8px)}}
.cursor{animation:pulse 1s steps(1) infinite}
.hl{animation:run 4s cubic-bezier(.55,0,1,.45) infinite;opacity:0}
@keyframes run{0%{transform:translateY(0);opacity:0}15%{opacity:.6}100%{transform:translateY(112px);opacity:1}}
.tw{animation:pulse 3s ease-in-out infinite}
.float{animation:bob 7s ease-in-out infinite}
.shadowp{animation:sp 7s ease-in-out infinite;transform-origin:950px 330px}
@keyframes sp{0%,100%{transform:scale(1);opacity:.75}50%{transform:scale(.85);opacity:.5}}
"""
    defs = f"""
<linearGradient id="bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05071a"/><stop offset=".7" stop-color="#140f3a"/><stop offset="1" stop-color="#22104a"/></linearGradient>
<linearGradient id="name" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#c4b5fd"/><stop offset="1" stop-color="#7dd3fc"/></linearGradient>
<linearGradient id="floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7c3aed" stop-opacity=".0"/><stop offset=".25" stop-color="#7c3aed" stop-opacity=".18"/><stop offset="1" stop-color="#0ea5e9" stop-opacity=".12"/></linearGradient>
<linearGradient id="gridfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity="0"/><stop offset=".35" stop-color="#ffffff" stop-opacity=".6"/><stop offset="1" stop-color="#ffffff"/></linearGradient>
<mask id="gm"><rect x="0" y="{HZ}" width="{W}" height="{H - HZ}" fill="url(#gridfade)"/></mask>
<radialGradient id="core" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#a78bfa" stop-opacity=".55"/><stop offset=".6" stop-color="#7c3aed" stop-opacity=".12"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
<radialGradient id="shadow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#7dd3fc" stop-opacity=".55"/><stop offset="1" stop-color="#7dd3fc" stop-opacity="0"/></radialGradient>
<linearGradient id="horizon" x1="0" x2="1"><stop offset="0" stop-color="#7dd3fc" stop-opacity="0"/><stop offset=".5" stop-color="#c4b5fd"/><stop offset="1" stop-color="#7dd3fc" stop-opacity="0"/></linearGradient>
<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="60"/></filter>
<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="2.5"/></filter>
<clipPath id="clip"><rect width="{W}" height="{H}" rx="26"/></clipPath>"""
    b = [f'<g clip-path="url(#clip)">', f'<rect width="{W}" height="{H}" fill="url(#bg)"/>',
         '<circle class="orb1" cx="250" cy="60" r="160" fill="#7c3aed" opacity=".45" filter="url(#blur)"/>',
         '<circle class="orb2" cx="1000" cy="300" r="170" fill="#0ea5e9" opacity=".3" filter="url(#blur)"/>']
    for _ in range(70):  # stars
        x, y = rnd.uniform(0, W), rnd.uniform(0, HZ - 10)
        b.append(f'<circle class="tw" cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice((.6, .8, 1.1)):.1f}" fill="#ffffff" '
                 f'opacity="{rnd.uniform(.2, .7):.2f}" style="animation-delay:{rnd.uniform(0, 3):.1f}s"/>')
    # perspective floor
    b.append(f'<rect x="0" y="{HZ}" width="{W}" height="{H - HZ}" fill="url(#floor)"/>')
    g = []
    vx = 600
    for i in range(-24, 25):
        g.append(f'<line x1="{vx}" y1="{HZ}" x2="{vx + i * 140}" y2="{H + 40}" stroke="#a78bfa" stroke-opacity=".45"/>')
    for i in range(7):
        g.append(f'<line class="hl" x1="0" y1="{HZ}" x2="{W}" y2="{HZ}" stroke="#7dd3fc" stroke-opacity=".5" '
                 f'style="animation-delay:{-i * 4 / 7:.2f}s"/>')
    b.append(f'<g mask="url(#gm)">{"".join(g)}</g>')
    b.append(f'<rect x="0" y="{HZ - 1}" width="{W}" height="2" fill="url(#horizon)" opacity=".8"/>')
    b.append('</g>')
    b.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="26" fill="none" stroke="#ffffff" stroke-opacity=".1"/>')

    # 3D icosahedron
    cx, cy, r = 950, 150, 92
    n = 40
    frames, edges = icosahedron_frames(n, cx, cy, r)
    dur = "20s"
    ico = [f'<ellipse class="shadowp" cx="{cx}" cy="330" rx="120" ry="16" fill="url(#shadow)"/>',
           f'<g class="float">', f'<circle cx="{cx}" cy="{cy}" r="{r * 1.35:.0f}" fill="url(#core)"/>']
    for i, j in edges:
        ds = ";".join(f"M{fr[i][0]:.1f} {fr[i][1]:.1f}L{fr[j][0]:.1f} {fr[j][1]:.1f}" for fr in frames)
        ops = ";".join(f"{.12 + .83 * ((fr[i][2] + fr[j][2]) / 2 + 1) / 2:.2f}" for fr in frames)
        ico.append(f'<path d="{ds.split(";")[0]}" stroke="#c4b5fd" stroke-width="1.6" stroke-linecap="round">'
                   f'<animate attributeName="d" dur="{dur}" repeatCount="indefinite" values="{ds}"/>'
                   f'<animate attributeName="stroke-opacity" dur="{dur}" repeatCount="indefinite" values="{ops}"/></path>')
    for v in range(12):
        xs = ";".join(f"{fr[v][0]:.1f}" for fr in frames)
        ys = ";".join(f"{fr[v][1]:.1f}" for fr in frames)
        rs = ";".join(f"{2 + 2.4 * (fr[v][2] + 1) / 2:.1f}" for fr in frames)
        ico.append(f'<circle cx="{frames[0][v][0]:.1f}" cy="{frames[0][v][1]:.1f}" r="3" fill="#7dd3fc">'
                   f'<animate attributeName="cx" dur="{dur}" repeatCount="indefinite" values="{xs}"/>'
                   f'<animate attributeName="cy" dur="{dur}" repeatCount="indefinite" values="{ys}"/>'
                   f'<animate attributeName="r" dur="{dur}" repeatCount="indefinite" values="{rs}"/></circle>')
    # tilted orbit ring with two satellites
    orbit = f"M{cx - 150} {cy} a150 34 0 1 0 300 0a150 34 0 1 0 -300 0"
    ico.append(f'<g transform="rotate(-14 {cx} {cy})">'
               f'<path d="M{cx - 150} {cy} a150 34 0 0 1 300 0" fill="none" stroke="#7dd3fc" stroke-opacity=".18" stroke-width="1.5"/>'
               f'<path d="M{cx - 150} {cy} a150 34 0 0 0 300 0" fill="none" stroke="#7dd3fc" stroke-opacity=".6" stroke-width="1.5"/>'
               f'<circle r="5" fill="#f472b6"><animateMotion dur="9s" repeatCount="indefinite" path="{orbit}"/></circle>'
               f'<circle r="3.5" fill="#7dd3fc"><animateMotion dur="9s" begin="-4.5s" repeatCount="indefinite" path="{orbit}"/></circle>'
               f'</g>')
    ico.append('</g>')
    b += ico

    # floating isometric cubes
    for (x, y, a, d, c) in ((770, 74, 14, "0s", "#7c3aed"), (1120, 236, 11, "-2s", "#0ea5e9"), (1130, 70, 9, "-4s", "#ec4899")):
        b.append(f'<g class="float" style="animation-delay:{d}">' +
                 iso_block(x, y, a, a, c, "#1e1b4b", "#0b1020") + '</g>')

    # identity
    b.append('<g class="fade">'
             '<rect x="64" y="56" width="318" height="32" rx="16" fill="#ffffff" fill-opacity=".07" stroke="#ffffff" stroke-opacity=".14"/>'
             '<rect x="80" y="57" width="286" height="1" fill="#ffffff" fill-opacity=".3"/>'
             '<circle class="pulse" cx="84" cy="72" r="5" fill="#22c55e"/>'
             '<text class="t" x="98" y="77" fill="#cbd5e1" font-size="13" font-weight="600" letter-spacing="1.2">LEAD SOFTWARE ENGINEER · FINTECH</text></g>')
    b.append('<g class="fade d1">' + extruded_text(62, 150, "Balakrishnan Lingan", 60, "url(#name)", "#3b0764", 7, ls="-1.5") + '</g>')
    b.append(f'<text class="t fade d2" x="64" y="190" fill="{MUTED}" font-size="18">Java · Spring Boot · Angular — banking apps by day, AI by night</text>')
    b.append('<g class="fade d3">'
             '<rect x="62" y="214" width="470" height="44" rx="12" fill="#05071a" fill-opacity=".7" stroke="#ffffff" stroke-opacity=".1"/>'
             '<text class="m" x="80" y="242" fill="#a78bfa" font-size="17" font-weight="700">&gt;</text>'
             '<g class="m" font-size="17" fill="#e2e8f0">'
             '<text class="line l1" x="100" y="242">Full-stack banking apps on Java &amp; Angular</text>'
             '<text class="line l2" x="100" y="242">Side projects: multi-agent AI with Spring AI</text>'
             '<text class="line l3" x="100" y="242">Local LLMs with Ollama &amp; vLLM</text>'
             '<text class="line l4" x="100" y="242">7+ years shipping FinTech software</text></g>'
             '<rect class="cursor" x="512" y="228" width="9" height="17" fill="#7dd3fc"/></g>')
    write("header.svg", svg(W, H, "Balakrishnan Lingan — Lead Software Engineer", "\n".join(b), css, defs))


# ---------------------------------------------------------------- buttons
def build_button(name, label, c1, c2, icon):
    W, H, D = 220, 64, 6
    defs = (f'<linearGradient id="ac" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
            '<linearGradient id="face" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1c2348"/><stop offset="1" stop-color="#0b1020"/></linearGradient>'
            '<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".3"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>')
    body = (f'<rect x="4" y="{D + 3}" width="{W - 8}" height="54" rx="27" fill="#000000" opacity=".35"/>'
            f'<rect x="1" y="{D + 1}" width="{W - 2}" height="54" rx="27" fill="url(#ac)"/>'
            f'<rect x="1" y="{D + 1}" width="{W - 2}" height="54" rx="27" fill="#000000" opacity=".45"/>'
            f'<rect x="1" y="1" width="{W - 2}" height="54" rx="27" fill="url(#face)"/>'
            f'<rect x="1.75" y="1.75" width="{W - 3.5}" height="52.5" rx="26.25" fill="none" stroke="url(#ac)" stroke-width="2"/>'
            f'<rect x="30" y="3" width="{W - 60}" height="18" rx="9" fill="url(#sheen)" opacity=".35"/>'
            f'<circle cx="30" cy="29" r="19" fill="#000000" opacity=".35"/>'
            f'<circle cx="30" cy="28" r="18" fill="url(#ac)"/>'
            f'<ellipse cx="30" cy="20" rx="12" ry="6" fill="#ffffff" opacity=".25"/>'
            f'<g transform="translate(20 18) scale(.8333)">{icon}</g>'
            f'<text class="t" x="60" y="34" fill="#f1f5f9" font-size="16" font-weight="700">{esc(label)}</text>'
            f'<text class="t" x="196" y="34" fill="{DIM}" font-size="16" font-weight="700" text-anchor="end">↗</text>')
    write(name, svg(W, H, label, body, "", defs))


ICONS = {
    "in": '<text x="12" y="18" fill="#ffffff" font-family="Arial,Helvetica,sans-serif" font-size="17" font-weight="800" text-anchor="middle">in</text>',
    "mail": '<path fill="#ffffff" d="M24 5.457v13.909c0 .904-.732 1.636-1.636 1.636h-3.819V11.73L12 16.64l-6.545-4.91v9.273H1.636A1.636 1.636 0 0 1 0 19.366V5.457c0-2.023 2.309-3.178 3.927-1.964L5.455 4.64 12 9.548l6.545-4.91 1.528-1.145C21.69 2.28 24 3.434 24 5.457z"/>',
    "gh": '<path fill="#ffffff" d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.042-1.61-4.042-1.61C4.422 18.07 3.633 17.7 3.633 17.7c-1.087-.744.084-.729.084-.729 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.3-5.466-1.332-5.466-5.93 0-1.31.465-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23.96-.267 1.98-.399 3-.405 1.02.006 2.04.138 3 .405 2.28-1.552 3.285-1.23 3.285-1.23.645 1.653.24 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.625-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12"/>',
}


# ---------------------------------------------------------------- section titles
def build_title(name, num, kicker, title, c1, c2):
    W, H = 1200, 120
    defs = (f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'
            f'<linearGradient id="bar" x1="0" x2="1"><stop offset="0" stop-color="#151a3d"/><stop offset=".75" stop-color="#0b1020" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="ln" x1="0" x2="1"><stop offset="0" stop-color="{c1}"/><stop offset=".6" stop-color="{c2}" stop-opacity=".5"/><stop offset="1" stop-color="{c2}" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="sheen" x1="0" x2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".07"/><stop offset=".6" stop-color="#ffffff" stop-opacity="0"/></linearGradient>')
    css = ".line{animation:grow 1.4s cubic-bezier(.2,.8,.2,1) both;transform-origin:left}@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    cube = ('<g class="bob">' + iso_block(64, 40, 34, 30, "url(#g)", "#1e1b4b", "#0b0f26") +
            f'<text class="m" x="64" y="46" fill="#0b1020" font-size="16" font-weight="800" text-anchor="middle" '
            f'transform="matrix(1 -.5 1 .5 64 40) translate(-64 -40)">{num}</text></g>')
    body = (f'<rect x="0" y="10" width="{W}" height="92" rx="20" fill="url(#bar)"/>'
            f'<rect x="0" y="10" width="{W}" height="1.5" fill="url(#sheen)"/>'
            f'<ellipse cx="64" cy="100" rx="36" ry="7" fill="#000000" opacity=".45"/>'
            f'{cube}'
            f'<g class="in"><text class="m" x="124" y="44" fill="{c1}" font-size="13" font-weight="700" letter-spacing="3">{num} ── {esc(kicker)}</text>'
            + extruded_text(122, 86, title, 36, "url(#g)", "#1e1b4b", 5, ls="-.8") +
            '</g>'
            f'<rect class="line" x="124" y="104" width="1072" height="2" rx="1" fill="url(#ln)"/>')
    write(name, svg(W, H, title, body, css, defs))


# ---------------------------------------------------------------- about
def build_about():
    W, H = 1200, 400
    defs = common_defs("a", "#7c3aed", "#0ea5e9") + common_defs("b", "#0ea5e9", "#7dd3fc") + \
        common_defs("c", "#ec4899", "#a78bfa") + common_defs("d", "#f59e0b", "#a78bfa") + """
<linearGradient id="num" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#c4b5fd"/><stop offset="1" stop-color="#7dd3fc"/></linearGradient>
<linearGradient id="hl" x1="0" x2="1"><stop offset="0" stop-color="#a78bfa"/><stop offset="1" stop-color="#7dd3fc"/></linearGradient>
<radialGradient id="glowA" cx=".1" cy="0" r="1"><stop offset="0" stop-color="#7c3aed" stop-opacity=".35"/><stop offset=".6" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
<radialGradient id="glowB" cx="1" cy="0" r="1"><stop offset="0" stop-color="#0ea5e9" stop-opacity=".32"/><stop offset=".6" stop-color="#0ea5e9" stop-opacity="0"/></radialGradient>
<radialGradient id="glowC" cx="1" cy="1" r="1"><stop offset="0" stop-color="#ec4899" stop-opacity=".28"/><stop offset=".6" stop-color="#ec4899" stop-opacity="0"/></radialGradient>"""
    b = []
    # main card
    b.append('<g class="in">' + card3d("a", 8, 8, 588, 360, glow='<rect x="8" y="8" width="588" height="360" rx="22" fill="url(#glowA)"/>', accent="#7c3aed"))
    b.append('<rect x="40" y="40" width="168" height="28" rx="14" fill="#22c55e" fill-opacity=".12" stroke="#22c55e" stroke-opacity=".35"/>'
             '<circle class="pulse" cx="58" cy="54" r="4.5" fill="#22c55e"/>'
             '<text class="t" x="70" y="59" fill="#86efac" font-size="12.5" font-weight="700" letter-spacing=".8">OPEN TO CONNECT</text>')
    b.append(f'<text class="t" x="40" y="118" fill="{INK}" font-size="30" font-weight="800" letter-spacing="-.6">Hi, I\'m Balakrishnan <tspan fill="url(#hl)">— I build</tspan></text>')
    b.append('<text class="t" x="40" y="154" fill="url(#hl)" font-size="30" font-weight="800" letter-spacing="-.6">products that ship.</text>')
    for y, line in ((200, "Lead Software Engineer with 7+ years building enterprise"),
                    (226, "banking software on Java, Spring Boot, Angular and Oracle."),
                    (260, "Outside work, I build my own SaaS products and explore GenAI:"),
                    (286, "multi-agent systems, Spring AI and local LLMs.")):
        b.append(f'<text class="t" x="40" y="{y}" fill="{MUTED}" font-size="16">{line}</text>')
    # isometric stack: one slab per few years
    for i in range(4):
        b.append(f'<g class="bob" style="animation-delay:{-i * .4:.1f}s">' +
                 iso_block(530, 318 - i * 16, 34, 9, "#a78bfa" if i == 3 else "#4c1d95", "#2e1065", "#1e1b4b") + '</g>')
    b.append('</g>')
    # 7+ stat
    b.append('<g class="in" style="animation-delay:.1s">' + card3d("b", 620, 8, 278, 160, glow='<rect x="620" y="8" width="278" height="160" rx="22" fill="url(#glowB)"/>', accent="#0ea5e9"))
    b.append(extruded_text(648, 98, "7+", 64, "url(#num)", "#0c4a6e", 6, ls="-2"))
    b.append('<text class="t" x="648" y="130" fill="#e2e8f0" font-size="16" font-weight="700">years in FinTech</text>'
             f'<text class="t" x="648" y="152" fill="{DIM}" font-size="13">Banking &amp; financial services</text></g>')
    # currently
    b.append('<g class="in" style="animation-delay:.2s">' + card3d("c", 914, 8, 278, 160, glow='<rect x="914" y="8" width="278" height="160" rx="22" fill="url(#glowC)"/>', accent="#ec4899"))
    b.append('<text class="m" x="942" y="48" fill="#f472b6" font-size="12" font-weight="700" letter-spacing="2">CURRENTLY</text>'
             f'<text class="t" x="942" y="90" fill="{INK}" font-size="22" font-weight="800">Lead Software</text>'
             f'<text class="t" x="942" y="118" fill="{INK}" font-size="22" font-weight="800">Engineer</text>'
             f'<text class="t" x="942" y="150" fill="{MUTED}" font-size="13.5">Quinte Financial Technologies</text></g>')
    # work / side
    b.append('<g class="in" style="animation-delay:.3s">' + card3d("d", 620, 192, 572, 176, accent="#f59e0b"))
    b.append('<text class="m" x="648" y="228" fill="#fbbf24" font-size="12" font-weight="700" letter-spacing="2">AT WORK</text>')
    b.append(pill_row(648, 240, ["ACH", "Payments", "Disputes", "Java", "Angular", "Oracle"], "#fbbf24", 1180, gap=6, size=12, pad=18, h=28, text_fill="#fde68a")[0])
    b.append('<text class="m" x="648" y="304" fill="#a78bfa" font-size="12" font-weight="700" letter-spacing="2">SIDE PROJECTS</text>')
    b.append(pill_row(648, 316, ["Multi-agent AI", "Spring AI", "RAG", "MCP", "Ollama", "Playwright", "SaaS"], "#a78bfa", 1180, gap=6, size=12, pad=18, h=28, text_fill="#ddd6fe")[0])
    b.append('<path d="M1060 215a5.5 5.5 0 0 1 5.5 5.5c0 4.1-5.5 9.5-5.5 9.5s-5.5-5.4-5.5-9.5a5.5 5.5 0 0 1 5.5-5.5z" fill="#64748b"/>'
             '<circle cx="1060" cy="220.5" r="2" fill="#0d1126"/>'
             f'<text class="t" x="1166" y="228" fill="{MUTED}" font-size="13" text-anchor="end">Chennai, India</text></g>')
    write("about.svg", svg(W, H, "About Balakrishnan Lingan", "\n".join(b), "", defs))


# ---------------------------------------------------------------- tech stack
CATS = [("BACKEND", "#f59e0b"), ("FRONTEND", "#ef4444"), ("DATA, DEVOPS & TESTING", "#38bdf8"), ("AI & LLM · PERSONAL PROJECTS", "#a78bfa")]


def build_tech():
    logos = json.load(open(os.path.join(ROOT, "scripts", "tech_logos.json"), encoding="utf-8"))
    W = 1200
    TW, TH, D, GAP = 140, 128, 12, 16
    css = """.tile{animation:in .7s cubic-bezier(.2,.8,.2,1) both}
.key{animation:press 9s ease-in-out infinite}
@keyframes press{0%,6%,100%{transform:translateY(0)}2%{transform:translateY(7px)}}
.keyshadow{animation:ks 9s ease-in-out infinite}
@keyframes ks{0%,6%,100%{opacity:.55}2%{opacity:.25}}"""
    defs = ('<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#090d1f"/><stop offset="1" stop-color="#160f38"/></linearGradient>'
            '<linearGradient id="face" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#222a52"/><stop offset=".55" stop-color="#151b3c"/><stop offset="1" stop-color="#10152f"/></linearGradient>'
            '<linearGradient id="sheen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".14"/><stop offset=".4" stop-color="#ffffff" stop-opacity=".02"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></linearGradient>'
            '<linearGradient id="bevel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".35"/><stop offset=".3" stop-color="#ffffff" stop-opacity=".06"/><stop offset="1" stop-color="#ffffff" stop-opacity=".02"/></linearGradient>'
            '<filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="7"/></filter>'
            '<filter id="blur" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>'
            '<pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse"><path d="M32 0H0V32" fill="none" stroke="#ffffff" stroke-opacity=".035"/></pattern>'
            '<clipPath id="clip"><rect width="1200" height="HH" rx="24"/></clipPath>')
    for name, col in CATS:
        k = name[:2]
        defs += (f'<linearGradient id="side{k}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{col}" stop-opacity=".75"/>'
                 f'<stop offset="1" stop-color="{col}" stop-opacity=".25"/></linearGradient>'
                 f'<radialGradient id="halo{k}" cx=".5" cy=".38" r=".5"><stop offset="0" stop-color="{col}" stop-opacity=".3"/><stop offset="1" stop-color="{col}" stop-opacity="0"/></radialGradient>')
    b = []
    y = 96
    idx = 0
    for cat, col in CATS:
        items = [l for l in logos if l["category"] == cat]
        k = cat[:2]
        b.append(f'<g class="in">' + iso_block(50, y - 6, 9, 7, col, "#1e1b4b", "#0b1020") +
                 f'<text class="t" x="68" y="{y}" fill="{col}" font-size="13" font-weight="700" letter-spacing="2">{esc(cat)}</text>'
                 f'<rect x="{78 + text_w(cat, 13, True) + len(cat) * 2:.0f}" y="{y - 5}" width="{1150 - 78 - text_w(cat, 13, True) - len(cat) * 2:.0f}" height="1" fill="{col}" fill-opacity=".2"/></g>')
        ty = y + 20
        row_w = len(items) * TW + (len(items) - 1) * GAP
        x0 = (W - row_w) / 2
        for i, it in enumerate(items):
            x = x0 + i * (TW + GAP)
            dl = f"{idx * .05:.2f}s"
            pd = f"{idx * .35:.2f}s"
            b.append(f'<g class="tile" style="animation-delay:{dl}">'
                     f'<rect class="keyshadow" x="{x + 10:.1f}" y="{ty + D + 10}" width="{TW - 20}" height="{TH - 6}" rx="18" fill="#000000" filter="url(#sh)" style="animation-delay:{pd}"/>'
                     f'<rect x="{x:.1f}" y="{ty + D}" width="{TW}" height="{TH}" rx="20" fill="url(#side{k})"/>'
                     f'<rect x="{x:.1f}" y="{ty + D}" width="{TW}" height="{TH}" rx="20" fill="#05070f" fill-opacity=".45"/>'
                     f'<g class="key" style="animation-delay:{pd}">'
                     f'<rect x="{x:.1f}" y="{ty}" width="{TW}" height="{TH}" rx="20" fill="url(#face)"/>'
                     f'<rect x="{x:.1f}" y="{ty}" width="{TW}" height="{TH}" rx="20" fill="url(#halo{k})"/>'
                     f'<rect x="{x:.1f}" y="{ty}" width="{TW}" height="{TH}" rx="20" fill="url(#sheen)"/>'
                     f'<rect x="{x + .75:.1f}" y="{ty + .75}" width="{TW - 1.5}" height="{TH - 1.5}" rx="19.25" fill="none" stroke="url(#bevel)" stroke-width="1.5"/>'
                     f'<rect x="{x + 45:.1f}" y="{ty}" width="50" height="2" rx="1" fill="{col}"/>'
                     f'<g transform="translate({x:.1f} {ty - 2})">{it["logo"]}</g>'
                     f'<text class="t" x="{x + TW / 2:.1f}" y="{ty + 106}" fill="#e2e8f0" font-size="15" font-weight="600" text-anchor="middle">{esc(it["label"])}</text>'
                     f'</g></g>')
            idx += 1
        y = ty + TH + D + 52
    H = y - 22
    head = [f'<g clip-path="url(#clip)"><rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#grid)"/>'
            f'<circle cx="160" cy="80" r="170" fill="#7c3aed" opacity=".22" filter="url(#blur)"/>'
            f'<circle cx="1060" cy="{H - 80}" r="190" fill="#0ea5e9" opacity=".18" filter="url(#blur)"/></g>',
            f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="24" fill="none" stroke="#ffffff" stroke-opacity=".1"/>',
            f'<text class="t" x="40" y="50" fill="#e2e8f0" font-size="20" font-weight="700">Day job + personal projects</text>',
            f'<text class="t" x="1160" y="50" fill="{DIM}" font-size="14" text-anchor="end">{len(logos)} technologies · {len(CATS)} areas</text>']
    write("tech-stack.svg", svg(W, H, "Tech stack", "\n".join(head + b), css, defs.replace("HH", str(H))))


# ---------------------------------------------------------------- projects
PROJECTS = [
    dict(file="project-quoteflow.svg", name="QuoteFlow", mono="QF", size=26, c1="#10b981", c2="#0ea5e9",
         tag="AI-POWERED QUOTE-TO-PAYMENT SAAS", label="QuoteFlow — AI-Powered Quote-to-Payment SaaS",
         desc=["A multi-tenant quotation platform that streamlines the complete", "business quotation lifecycle."],
         section="KEY FEATURES",
         feats=["AI-powered quotation workflows", "Quotation & PDF generation", "Quote-to-invoice conversion",
                "Razorpay payment integration", "Payment receipts & reporting", "Multi-tenant architecture",
                "Secure authentication"],
         tech=["Java 21", "Spring Boot", "Angular", "PostgreSQL", "Spring AI", "Razorpay"],
         status=("LIVE ON GITHUB", "#22c55e"), cta="View on GitHub  →"),
    dict(file="project-banking.svg", name="Enterprise AI Banking Assistant", mono="AI", size=22, c1="#f59e0b", c2="#ef4444",
         tag="AI-POWERED BANKING & DISPUTE AUTOMATION", label="Enterprise AI Banking Assistant",
         desc=["An intelligent banking assistant that simplifies customer", "banking operations and automates dispute workflows."],
         section="KEY FEATURES",
         feats=["Customer & account information", "Transaction retrieval", "ATM & debit card disputes",
                "ACH & Zelle dispute workflows", "Fraud & complaint management", "Multi-LLM integration",
                "AI guardrails, backend-controlled"],
         tech=["Java 21", "Spring Boot 3", "Spring AI", "Angular", "Oracle", "OpenAI", "Ollama"],
         status=("LIVE ON GITHUB", "#22c55e"), cta="View on GitHub  →"),
    dict(file="project-publishos.svg", name="PublishOS", mono="PO", size=26, c1="#a78bfa", c2="#ec4899",
         tag="AI CONTENT INTELLIGENCE & PUBLISHING", label="PublishOS — AI Content Intelligence & Publishing",
         desc=["An AI-powered content operating system helping creators and", "businesses run content intelligence and publishing."],
         section="KEY FEATURES",
         feats=["AI-assisted content intelligence", "Brand & audience intelligence", "Platform-specific adaptation",
                "OAuth account connections", "Publishing & scheduling", "Provider-neutral connectors",
                "Multi-tenant design"],
         tech=["Java 21", "Spring Boot", "Angular", "PostgreSQL", "Docker", "AI Integration"],
         status=("LIVE ON GITHUB", "#22c55e"), cta="View repository  →"),
    dict(file="project-docflow.svg", name="DocFlow", mono="DF", size=26, c1="#38bdf8", c2="#6366f1",
         tag="DOCUMENT INTELLIGENCE & PROCESSING", label="DocFlow — Document Intelligence & Processing",
         desc=["A document-processing product focused on simplifying PDF and", "Word document workflows."],
         section="PRODUCT SCOPE",
         feats=["PDF generation & processing", "PDF-to-Word conversion", "Document management",
                "Digital signature workflows", "AI-assisted processing", "Local-first architecture"],
         tech=["Java 21", "Spring Boot", "Angular", "PostgreSQL"],
         status=("IN DEVELOPMENT", "#f59e0b"), cta=None),
]


def build_project(p):
    W, H = 600, 540
    X, Y, CW, CH, D = 6, 6, 588, 508, 12
    c1, c2 = p["c1"], p["c2"]
    css = ".f{animation:in .6s cubic-bezier(.2,.8,.2,1) both}"
    defs = common_defs("p", c1, c2) + \
        f'<radialGradient id="glow" cx="1" cy="0" r="1"><stop offset="0" stop-color="{c1}" stop-opacity=".3"/><stop offset=".55" stop-color="{c1}" stop-opacity="0"/></radialGradient>' \
        f'<radialGradient id="glow2" cx="0" cy="1" r="1"><stop offset="0" stop-color="{c2}" stop-opacity=".16"/><stop offset=".5" stop-color="{c2}" stop-opacity="0"/></radialGradient>'
    b = [card3d("p", X, Y, CW, CH, rx=24, depth=D, accent=c1,
                glow=f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#glow)"/>'
                     f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#glow2)"/>')]
    ox, oy = X + 26, Y + 26  # content origin
    # isometric monogram block
    b.append('<g class="in">')
    b.append(f'<ellipse cx="{ox + 32}" cy="{oy + 70}" rx="30" ry="6" fill="#000000" opacity=".5"/>')
    b.append(iso_block(ox + 32, oy + 20, 32, 22, "url(#pac)", c1 + "99", "#0b1020"))
    b.append(f'<text class="t" x="{ox + 32}" y="{oy + 27}" fill="#ffffff" font-size="20" font-weight="800" text-anchor="middle" '
             f'transform="matrix(1 -.5 1 .5 {ox + 32} {oy + 20}) translate({-(ox + 32)} {-(oy + 20)})">{p["mono"]}</text>')
    b.append(f'<text class="t" x="{ox + 80}" y="{oy + 32}" fill="{INK}" font-size="{p["size"]}" font-weight="800" letter-spacing="-.5">{esc(p["name"])}</text>')
    b.append(f'<text class="m" x="{ox + 80}" y="{oy + 58}" fill="{c1}" font-size="12" font-weight="700" letter-spacing="1">{esc(p["tag"])}</text>')
    b.append('</g>')
    # floating isometric stack (top right)
    sx, sy = X + CW - 56, Y + 40
    for i, (top, op) in enumerate(((c2, .9), (c1, .95), ("url(#pac)", 1))):
        b.append(f'<g class="bob" style="animation-delay:{-i * .5:.1f}s;opacity:{op}">' +
                 iso_block(sx, sy + 34 - i * 16, 26, 6, top, "#1e1b4b", "#0b1020") + '</g>')
    ty = oy + 98
    for i, line in enumerate(p["desc"]):
        b.append(f'<text class="t in" x="{ox}" y="{ty + i * 24}" fill="#a3b0c4" font-size="15.5">{esc(line)}</text>')
    sy0 = ty + 62
    b.append(f'<text class="m" x="{ox}" y="{sy0}" fill="{DIM}" font-size="11.5" font-weight="700" letter-spacing="2">{p["section"]}</text>')
    cw = (CW - 52 - 10) / 2
    for i, ft in enumerate(p["feats"]):
        fx = ox + (i % 2) * (cw + 10)
        fy = sy0 + 18 + (i // 2) * 34
        b.append(f'<g class="f" style="animation-delay:{.1 + i * .06:.2f}s">'
                 f'<rect x="{fx:.1f}" y="{fy + 2}" width="{cw:.1f}" height="26" rx="9" fill="#000000" fill-opacity=".35"/>'
                 f'<rect x="{fx:.1f}" y="{fy}" width="{cw:.1f}" height="26" rx="9" fill="#ffffff" fill-opacity=".045" stroke="#ffffff" stroke-opacity=".07"/>'
                 f'<circle cx="{fx + 14:.1f}" cy="{fy + 13}" r="7.5" fill="{c1}" fill-opacity=".2"/>'
                 f'<path d="M{fx + 10.5:.1f} {fy + 13.2} l2.4 2.4 l4.3 -4.6" fill="none" stroke="{c1}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'
                 f'<text class="t" x="{fx + 28:.1f}" y="{fy + 17.5}" fill="#dbe2ee" font-size="13.5">{esc(ft)}</text></g>')
    rows = (len(p["feats"]) + 1) // 2
    ly = sy0 + 18 + rows * 34 + 10
    b.append(f'<rect x="{ox}" y="{ly}" width="{CW - 52}" height="1" fill="#ffffff" fill-opacity=".08"/>')
    b.append(pill_row(ox, ly + 16, p["tech"], c1, X + CW - 26)[0])
    # footer row
    fy = Y + CH - 46
    lab, col = p["status"]
    b.append(f'<circle class="pulse" cx="{ox + 8}" cy="{fy + 14}" r="4.5" fill="{col}"/>'
             f'<text class="m" x="{ox + 20}" y="{fy + 18.5}" fill="{col}" font-size="12" font-weight="700" letter-spacing="1.5">{lab}</text>')
    if p["cta"]:
        w = text_w(p["cta"], 13.5, True) + 34
        bx = X + CW - 26 - w
        b.append(f'<rect x="{bx:.1f}" y="{fy + 4}" width="{w:.1f}" height="30" rx="15" fill="{c2}" fill-opacity=".6"/>'
                 f'<rect x="{bx:.1f}" y="{fy}" width="{w:.1f}" height="30" rx="15" fill="url(#pac)"/>'
                 f'<rect x="{bx + 14:.1f}" y="{fy + 1}" width="{w - 28:.1f}" height="10" rx="5" fill="#ffffff" fill-opacity=".22"/>'
                 f'<text class="t" x="{bx + w / 2:.1f}" y="{fy + 20}" fill="#ffffff" font-size="13.5" font-weight="700" text-anchor="middle">{esc(p["cta"])}</text>')
    write(p["file"], svg(W, H, p["label"], "\n".join(b), css, defs))


# ---------------------------------------------------------------- initiative
def build_initiative():
    W, H = 1200, 600
    X, Y, CW, CH, D = 6, 6, 1188, 570, 14
    c1, c2 = "#f472b6", "#a78bfa"
    agents = [("Requirements", "analysis"), ("Architecture", "design"), ("Coding", "agents"), ("Code review", "automated"),
              ("Testing", "gen + run"), ("Merge", "controlled"), ("Deploy", "automated")]
    css = """.flow{stroke-dasharray:6 8;animation:dash 1.2s linear infinite}@keyframes dash{to{stroke-dashoffset:-14}}
.pkt{animation:travel 7s cubic-bezier(.6,0,.4,1) infinite}
@keyframes travel{0%{transform:translateX(0);opacity:0}5%{opacity:1}95%{opacity:1}100%{transform:translateX(972px);opacity:0}}
.node{animation:in .7s cubic-bezier(.2,.8,.2,1) both}
.hot{animation:hot 7s linear infinite}@keyframes hot{0%,100%{opacity:.12}50%{opacity:.55}}
.lift{animation:lift 7s ease-in-out infinite}@keyframes lift{0%,30%,100%{transform:translateY(0)}50%{transform:translateY(-6px)}}"""
    defs = common_defs("i", c1, c2) + \
        f'<radialGradient id="glow" cx="0" cy="0" r="1"><stop offset="0" stop-color="{c1}" stop-opacity=".28"/><stop offset=".5" stop-color="{c1}" stop-opacity="0"/></radialGradient>' \
        f'<radialGradient id="glow2" cx="1" cy="1" r="1"><stop offset="0" stop-color="{c2}" stop-opacity=".2"/><stop offset=".5" stop-color="{c2}" stop-opacity="0"/></radialGradient>' \
        '<linearGradient id="tube" x1="0" x2="1"><stop offset="0" stop-color="#f472b6"/><stop offset="1" stop-color="#7dd3fc"/></linearGradient>' \
        '<linearGradient id="nface" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#20264f"/><stop offset="1" stop-color="#0e1330"/></linearGradient>'
    b = [card3d("i", X, Y, CW, CH, rx=24, depth=D, accent=c1,
                glow=f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#glow)"/>'
                     f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#glow2)"/>')]
    b.append('<g class="in">'
             f'<rect x="40" y="40" width="128" height="28" rx="14" fill="{c1}" fill-opacity=".12" stroke="{c1}" stroke-opacity=".4"/>'
             f'<circle class="pulse" cx="58" cy="54" r="4.5" fill="{c1}"/>'
             f'<text class="m" x="70" y="58.5" fill="{c1}" font-size="12" font-weight="700" letter-spacing="1.5">IN DESIGN</text>'
             + extruded_text(40, 116, "Autonomous AI Software Engineering Platform", 32, INK, "#4a044e", 4, ls="-.8") +
             f'<text class="t" x="40" y="150" fill="{MUTED}" font-size="17">A multi-agent system of specialised AI engineers that takes work from requirement to deployment.</text>'
             '</g>')
    # 3D tube rail
    ry = 318
    b.append(f'<rect x="114" y="{ry + 3}" width="972" height="6" rx="3" fill="#000000" opacity=".45"/>'
             f'<rect x="114" y="{ry - 3}" width="972" height="6" rx="3" fill="url(#tube)" opacity=".35"/>'
             f'<rect x="114" y="{ry - 3}" width="972" height="2" rx="1" fill="#ffffff" opacity=".25"/>'
             f'<line x1="114" y1="{ry}" x2="1086" y2="{ry}" stroke="url(#tube)" stroke-width="2" class="flow"/>')
    for i, (t, sub) in enumerate(agents):
        cx = 114 + i * 162
        x = cx - 70
        ny = 192
        b.append(f'<line x1="{cx}" y1="{ny + 100}" x2="{cx}" y2="{ry - 6}" stroke="#ffffff" stroke-opacity=".18" stroke-dasharray="2 4"/>'
                 f'<ellipse cx="{cx}" cy="{ry}" rx="10" ry="4" fill="#000" opacity=".5"/>'
                 f'<circle cx="{cx}" cy="{ry}" r="6" fill="#0b1020" stroke="{c1}" stroke-width="2"/>')
        b.append(f'<g class="node" style="animation-delay:{i * .08:.2f}s"><g class="lift" style="animation-delay:{i - 3.5:.1f}s">'
                 f'<rect x="{x + 8}" y="{ny + 22}" width="124" height="88" rx="18" fill="#000" opacity=".5" filter="url(#ishadow)"/>'
                 f'<rect x="{x}" y="{ny + 9}" width="140" height="92" rx="18" fill="url(#iside)"/>'
                 f'<rect x="{x}" y="{ny}" width="140" height="92" rx="18" fill="url(#nface)"/>'
                 f'<rect x="{x}" y="{ny}" width="140" height="92" rx="18" fill="url(#iac)" class="hot" style="animation-delay:{i}s"/>'
                 f'<rect x="{x}" y="{ny}" width="140" height="92" rx="18" fill="url(#isheen)"/>'
                 f'<rect x="{x + .75}" y="{ny + .75}" width="138.5" height="90.5" rx="17.25" fill="none" stroke="url(#ibevel)" stroke-width="1.5"/>'
                 f'<text class="m" x="{x + 16}" y="{ny + 26}" fill="#ffffff" fill-opacity=".55" font-size="11" font-weight="700" letter-spacing="1">AGENT {i + 1:02d}</text>'
                 f'<text class="t" x="{x + 16}" y="{ny + 56}" fill="#ffffff" font-size="16" font-weight="800">{esc(t)}</text>'
                 f'<text class="t" x="{x + 16}" y="{ny + 76}" fill="#ffffff" fill-opacity=".6" font-size="12.5">{esc(sub)}</text>'
                 '</g></g>')
    b.append(f'<g class="pkt"><circle cx="114" cy="{ry}" r="16" fill="#7dd3fc" opacity=".2"/><circle cx="114" cy="{ry}" r="7" fill="#7dd3fc"/>'
             f'<circle cx="112" cy="{ry - 2}" r="2.5" fill="#ffffff"/></g>')
    b.append(f'<rect x="40" y="366" width="1120" height="1" fill="#ffffff" fill-opacity=".08"/>')
    b.append(f'<text class="m" x="40" y="402" fill="{DIM}" font-size="11.5" font-weight="700" letter-spacing="2">VISION</text>')
    vis, _ = pill_row(40, 414, ["Specialized AI engineering agents", "Requirements → architecture", "Automated coding & code reviews",
                                "Test generation & execution", "Controlled code merging", "Deployment automation"],
                      "#cbd5e1", 1160, size=13, h=28, row_gap=38)
    b.append(vis)
    b.append(f'<text class="m" x="40" y="512" fill="{DIM}" font-size="11.5" font-weight="700" letter-spacing="2">TECHNOLOGY DIRECTION</text>')
    b.append(pill_row(40, 524, ["Java 21", "Spring Boot", "PostgreSQL", "Docker", "AI Agents", "LLMs"], c1, 1160, text_fill="#fbcfe8")[0])
    write("initiative.svg", svg(W, H, "Autonomous AI Software Engineering Platform", "\n".join(b), css, defs))


# ---------------------------------------------------------------- footer
def build_footer():
    W, H, HZ = 1200, 150, 40
    css = """.hl{animation:run 3s cubic-bezier(.55,0,1,.45) infinite;opacity:0}
@keyframes run{0%{transform:translateY(0);opacity:0}20%{opacity:.6}100%{transform:translateY(110px);opacity:1}}
.bar{animation:slide 6s linear infinite}@keyframes slide{from{transform:translateX(-1200px)}to{transform:translateX(1200px)}}"""
    defs = (f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".5"/><stop offset="1" stop-color="#fff" stop-opacity=".9"/></linearGradient>'
            f'<radialGradient id="vig" cx=".5" cy="0" r=".9"><stop offset="0" stop-color="#fff"/><stop offset=".55" stop-color="#fff" stop-opacity=".6"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
            f'<mask id="m"><rect x="0" y="{HZ}" width="{W}" height="{H - HZ}" fill="url(#fade)"/></mask>'
            f'<mask id="m2"><rect width="{W}" height="{H}" fill="url(#vig)"/></mask>'
            f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#7c3aed" stop-opacity="0"/><stop offset=".5" stop-color="#7dd3fc"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="fl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7c3aed" stop-opacity=".25"/><stop offset="1" stop-color="#0b1020" stop-opacity="0"/></linearGradient>'
            f'<clipPath id="c"><rect width="{W}" height="{H}"/></clipPath>')
    g = [f'<line x1="600" y1="{HZ}" x2="{600 + i * 90}" y2="{H + 20}" stroke="#a78bfa" stroke-opacity=".5"/>' for i in range(-24, 25)]
    g += [f'<line class="hl" x1="0" y1="{HZ}" x2="{W}" y2="{HZ}" stroke="#7dd3fc" stroke-opacity=".6" style="animation-delay:{-i * .5:.1f}s"/>' for i in range(6)]
    body = (f'<g mask="url(#m2)"><rect x="0" y="{HZ}" width="{W}" height="{H - HZ}" fill="url(#fl)"/>'
            f'<g mask="url(#m)" clip-path="url(#c)">{"".join(g)}</g>'
            f'<rect x="0" y="{HZ - 1}" width="{W}" height="1" fill="#7c3aed" opacity=".5"/>'
            f'<g clip-path="url(#c)"><rect class="bar" x="0" y="{HZ - 2}" width="400" height="3" fill="url(#g)"/></g></g>'
            f'<rect x="420" y="84" width="360" height="40" rx="20" fill="#0b1020" fill-opacity=".85" stroke="#ffffff" stroke-opacity=".12"/>'
            f'<text class="t" x="600" y="110" text-anchor="middle" fill="#cbd5e1" font-size="16">Make it work · make it right · make it smart ⚡</text>')
    write("footer.svg", svg(W, H, "Make it work · make it right · make it smart", body, css, defs))


def main():
    print("Building assets ->", OUT)
    build_header()
    build_button("btn-linkedin.svg", "LinkedIn", "#0a66c2", "#38bdf8", ICONS["in"])
    build_button("btn-email.svg", "Email me", "#ef4444", "#f59e0b", ICONS["mail"])
    build_button("btn-github.svg", "Repositories", "#7c3aed", "#ec4899", ICONS["gh"])
    build_title("title-about.svg", "01", "WHO I AM", "About me", "#a78bfa", "#7dd3fc")
    build_title("title-stack.svg", "02", "WHAT I BUILD WITH", "Tech stack", "#f59e0b", "#f472b6")
    build_title("title-portfolio.svg", "03", "WHAT I'VE BUILT", "Products & Engineering Portfolio", "#10b981", "#38bdf8")
    build_title("title-initiative.svg", "04", "WHAT I'M BUILDING NOW", "Current engineering initiative", "#f472b6", "#a78bfa")
    build_title("title-stats.svg", "05", "ACTIVITY", "GitHub at a glance", "#38bdf8", "#a78bfa")
    build_about()
    build_tech()
    for p in PROJECTS:
        build_project(p)
    build_initiative()
    build_footer()


if __name__ == "__main__":
    main()
