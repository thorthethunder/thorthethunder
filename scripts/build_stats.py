"""Builds the "GitHub at a glance" SVGs from live GitHub data, in the same 3D style as build_assets.py.

  assets/stats-skyline.svg    isometric 3D skyline of the last year's contribution calendar
  assets/stats-overview.svg   headline numbers as raised keycaps
  assets/stats-languages.svg  top languages (public repos, by code size) as isometric bars

Needs a token in GITHUB_TOKEN (the Actions token is enough; it sees public data).
Run:  GITHUB_TOKEN=... python scripts/build_stats.py   (user defaults to GITHUB_USER or thorthethunder)
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_assets import DIM, INK, MUTED, card3d, common_defs, esc, extruded_text, svg, write  # noqa: E402

USER = os.environ.get("GITHUB_USER", "thorthethunder")
# Notebook sizes are dominated by embedded outputs, not code, so they would swamp the language chart.
EXCLUDE_LANGS = {"Jupyter Notebook"}

QUERY = """query($login: String!) {
  user(login: $login) {
    createdAt
    pullRequests { totalCount }
    repositories(ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, first: 100) {
      totalCount
      nodes { languages(first: 10, orderBy: {field: SIZE, direction: DESC}) { edges { size node { name color } } } }
    }
    contributionsCollection {
      totalCommitContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar { totalContributions weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch(token, attempts=3):
    body = json.dumps({"query": QUERY, "variables": {"login": USER}}).encode()
    for i in range(attempts):
        req = urllib.request.Request("https://api.github.com/graphql", data=body, method="POST", headers={
            "Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "profile-stats-builder"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
            if data.get("errors"):
                raise RuntimeError(f"GraphQL errors: {data['errors']}")
            return data["data"]["user"]
        except (urllib.error.URLError, TimeoutError) as e:
            status = getattr(e, "code", None)
            if (status is not None and status < 500) or i == attempts - 1:
                raise
            time.sleep(2 ** (i + 1))


def summarize(u):
    cc = u["contributionsCollection"]
    days = [(dt.date.fromisoformat(d["date"]), d["contributionCount"])
            for w in cc["contributionCalendar"]["weeks"] for d in w["contributionDays"]]
    longest = run = 0
    for _, c in days:
        run = run + 1 if c else 0
        longest = max(longest, run)
    current = 0
    tail = days[:-1] if days and days[-1][1] == 0 else days  # today may simply not have activity yet
    for _, c in reversed(tail):
        if not c:
            break
        current += 1
    langs = {}
    for repo in u["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            n = e["node"]["name"]
            if n in EXCLUDE_LANGS:
                continue
            size, _ = langs.get(n, (0, None))
            langs[n] = (size + e["size"], e["node"]["color"] or "#94a3b8")
    return dict(days=days, total=cc["contributionCalendar"]["totalContributions"],
                commits=cc["totalCommitContributions"], repos_contrib=cc["totalRepositoriesWithContributedCommits"],
                prs=u["pullRequests"]["totalCount"], public_repos=u["repositories"]["totalCount"],
                active=sum(1 for _, c in days if c), longest=longest, current=current,
                since=u["createdAt"][:4], langs=sorted(langs.items(), key=lambda kv: -kv[1][0]))


# ---------------------------------------------------------------- skyline
LEVELS = ["#4c1d95", "#7c3aed", "#a78bfa", "#7dd3fc"]


def shade(hex_color, f):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v * f))) for v in (r, g, b))


def build_skyline(s):
    W, H = 1200, 460
    days = s["days"]
    start = days[0][0] - dt.timedelta(days=(days[0][0].weekday() + 1) % 7)  # Sunday on/before first day
    mx = max([c for _, c in days] + [1])
    U, V = (17.2, 2.0), (-9.0, 5.4)  # one week step, one weekday step
    cu, cv = .84, .84  # footprint fraction (gap between columns)
    nweeks = (days[-1][0] - start).days // 7 + 1
    ox = W / 2 - (nweeks * U[0] + 7 * V[0]) / 2
    oy = 250
    MAXH = 110

    def P(w, d, z=0):
        return ox + w * U[0] + d * V[0], oy + w * U[1] + d * V[1] - z

    cells = []
    for date, c in days:
        w = (date - start).days // 7
        d = (date - start).days % 7
        cells.append((w, d, c, date))
    cells.sort(key=lambda t: (t[0] + t[1], t[0]))

    css = """.bar{animation:grow 1s cubic-bezier(.2,.8,.2,1) both;transform-box:fill-box;transform-origin:50% 100%}
@keyframes grow{from{transform:scaleY(0);opacity:0}to{transform:scaleY(1);opacity:1}}
.scan{animation:scan 7s ease-in-out infinite}@keyframes scan{0%{transform:translateX(-200px);opacity:0}15%,85%{opacity:.5}100%{transform:translateX(1100px);opacity:0}}"""
    defs = common_defs("k", "#7c3aed", "#0ea5e9") + """
<radialGradient id="gl" cx=".5" cy=".6" r=".6"><stop offset="0" stop-color="#7c3aed" stop-opacity=".28"/><stop offset="1" stop-color="#7c3aed" stop-opacity="0"/></radialGradient>
<linearGradient id="num" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#c4b5fd"/><stop offset="1" stop-color="#7dd3fc"/></linearGradient>
<linearGradient id="beam" x1="0" x2="1"><stop offset="0" stop-color="#7dd3fc" stop-opacity="0"/><stop offset=".5" stop-color="#7dd3fc" stop-opacity=".35"/><stop offset="1" stop-color="#7dd3fc" stop-opacity="0"/></linearGradient>"""
    X, Y, CW, CH = 6, 6, 1188, 430
    b = [card3d("k", X, Y, CW, CH, rx=24, depth=12, accent="#7c3aed",
                glow=f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#gl)"/>')]
    # heading
    first, last = days[0][0], days[-1][0]
    b.append('<g class="in">' + extruded_text(40, 82, f"{s['total']:,}", 52, "url(#num)", "#3b0764", 6, ls="-1.5"))
    nx = 40 + len(f"{s['total']:,}") * 31 + 14
    b.append(f'<text class="t" x="{nx}" y="62" fill="{INK}" font-size="20" font-weight="800">contributions</text>'
             f'<text class="t" x="{nx}" y="84" fill="{MUTED}" font-size="14">{first:%b %Y} – {last:%b %Y}</text></g>')
    # legend
    lx = 1000
    b.append(f'<text class="t" x="{lx - 10}" y="66" fill="{DIM}" font-size="12" text-anchor="end">Less</text>')
    for i, col in enumerate(["#1e1b4b"] + LEVELS):
        b.append(f'<rect x="{lx + i * 22}" y="54" width="16" height="16" rx="4" fill="{col}"/>'
                 f'<rect x="{lx + i * 22}" y="54" width="16" height="3" rx="1.5" fill="#ffffff" fill-opacity=".25"/>')
    b.append(f'<text class="t" x="{lx + 5 * 22 + 4}" y="66" fill="{DIM}" font-size="12">More</text>')

    # floor plate
    a, bb, c2, d2 = P(-.6, -.6), P(nweeks - .2, -.6), P(nweeks - .2, 7 - .2), P(-.6, 7 - .2)
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in (a, bb, c2, d2))
    side = " ".join(f"{x:.1f},{y:.1f}" for x, y in (d2, c2, (c2[0], c2[1] + 10), (d2[0], d2[1] + 10)))
    side2 = " ".join(f"{x:.1f},{y:.1f}" for x, y in (bb, c2, (c2[0], c2[1] + 10), (bb[0], bb[1] + 10)))
    b.append(f'<polygon points="{side}" fill="#1e1b4b"/><polygon points="{side2}" fill="#0b0f26"/>'
             f'<polygon points="{pts}" fill="#0d1230" stroke="#a78bfa" stroke-opacity=".3"/>')
    # month labels along the front edge
    seen = set()
    for w, d, c, date in sorted(cells):
        if d == 6 and date.day <= 7 and (date.year, date.month) not in seen:
            seen.add((date.year, date.month))
            x, y = P(w + .4, 7.6)
            b.append(f'<text class="t" x="{x:.0f}" y="{y + 16:.0f}" fill="{DIM}" font-size="11.5" '
                     f'transform="rotate(12 {x:.0f} {y + 16:.0f})">{date:%b}</text>')

    f = lambda ps: " ".join(f"{x:.1f},{y:.1f}" for x, y in ps)
    flat = []
    for w, d, c, date in cells:
        if c == 0:
            p0 = P(w, d)
            flat.append("M" + f([p0, (p0[0] + U[0] * cu, p0[1] + U[1] * cu),
                                 (p0[0] + (U[0] + V[0]) * cu, p0[1] + (U[1] + V[1]) * cu), (p0[0] + V[0] * cv, p0[1] + V[1] * cv)]) + "Z")
    b.append(f'<path d="{"".join(flat)}" fill="#1e1b4b"/>')
    for w, d, c, date in cells:
        if c == 0:
            continue
        else:
            q = c / mx
            col = LEVELS[min(3, int(q * 4 - 1e-9)) if q < 1 else 3]
            h = 8 + MAXH * math.sqrt(q)
        p0 = P(w, d)
        p1 = (p0[0] + U[0] * cu, p0[1] + U[1] * cu)
        p3 = (p0[0] + V[0] * cv, p0[1] + V[1] * cv)
        p2 = (p1[0] + V[0] * cv, p1[1] + V[1] * cv)
        top = [(x, y - h) for x, y in (p0, p1, p2, p3)]
        right = [p1, p2, (p2[0], p2[1] - h), (p1[0], p1[1] - h)]   # faces +U
        front = [p3, p2, (p2[0], p2[1] - h), (p3[0], p3[1] - h)]   # faces +V
        tip = f'<title>{date:%b %d, %Y}: {c} contribution{"s" if c != 1 else ""}</title>'
        delay = f"{.3 + w * .025:.2f}s"
        b.append(f'<g class="bar" style="animation-delay:{delay}">{tip}'
                 f'<polygon points="{f(front)}" fill="{shade(col, .55)}"/>'
                 f'<polygon points="{f(right)}" fill="{shade(col, .35)}"/>'
                 f'<polygon points="{f(top)}" fill="{col}"' + ' stroke="#ffffff" stroke-opacity=".25" stroke-width=".6"/></g>')
    b.append(f'<g class="scan"><polygon points="{P(0, -1)[0]:.0f},{P(0, -1)[1] - 140:.0f} {P(0, -1)[0] + 60:.0f},{P(0, -1)[1] - 140:.0f} '
             f'{P(0, 8)[0] + 60:.0f},{P(0, 8)[1] + 10:.0f} {P(0, 8)[0]:.0f},{P(0, 8)[1] + 10:.0f}" fill="url(#beam)"/></g>')
    b.append(f'<text class="m" x="{lx + 5 * 22 + 34}" y="96" fill="{DIM}" font-size="11" text-anchor="end" letter-spacing="1">'
             f'BEST DAY · {mx} CONTRIBUTIONS</text>')
    write("stats-skyline.svg", svg(W, H, f"{s['total']} contributions in the last year, shown as a 3D skyline", "\n".join(b), css, defs))


# ---------------------------------------------------------------- overview
def build_overview(s):
    W, H = 600, 420
    X, Y, CW, CH = 6, 6, 588, 390
    tiles = [(f"{s['total']:,}", "Contributions", "last 12 months", "#a78bfa"),
             (f"{s['commits']:,}", "Commits", "last 12 months", "#7dd3fc"),
             (f"{s['prs']:,}", "Pull requests", "all time", "#f472b6"),
             (f"{s['repos_contrib']:,}", "Repos committed to", "last 12 months", "#10b981"),
             (f"{s['active']:,}", "Active days", "last 12 months", "#f59e0b"),
             (f"{s['longest']:,}", "Longest streak", "days in a row", "#38bdf8")]
    css = ".tile{animation:in .7s cubic-bezier(.2,.8,.2,1) both}"
    defs = common_defs("o", "#7dd3fc", "#a78bfa") + \
        '<radialGradient id="gl" cx="0" cy="0" r="1"><stop offset="0" stop-color="#0ea5e9" stop-opacity=".22"/><stop offset=".55" stop-color="#0ea5e9" stop-opacity="0"/></radialGradient>' + \
        '<linearGradient id="face" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#222a52"/><stop offset="1" stop-color="#10152f"/></linearGradient>' + \
        '<linearGradient id="bev" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".3"/><stop offset=".3" stop-color="#ffffff" stop-opacity=".05"/><stop offset="1" stop-color="#ffffff" stop-opacity=".02"/></linearGradient>'
    b = [card3d("o", X, Y, CW, CH, rx=24, depth=12, accent="#38bdf8",
                glow=f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#gl)"/>')]
    b.append(f'<text class="m in" x="32" y="46" fill="#7dd3fc" font-size="12" font-weight="700" letter-spacing="2">AT A GLANCE</text>'
             f'<text class="t in" x="568" y="46" fill="{DIM}" font-size="12.5" text-anchor="end">on GitHub since {s["since"]}</text>')
    tw, th, gx, gy = 168, 116, 12, 22
    for i, (num, lab, sub, col) in enumerate(tiles):
        x = 32 + (i % 3) * (tw + gx)
        y = 66 + (i // 3) * (th + gy)
        b.append(f'<g class="tile" style="animation-delay:{.1 + i * .07:.2f}s">'
                 f'<rect x="{x + 6}" y="{y + 16}" width="{tw - 12}" height="{th - 8}" rx="16" fill="#000" opacity=".5" filter="url(#oshadow)"/>'
                 f'<rect x="{x}" y="{y + 8}" width="{tw}" height="{th}" rx="16" fill="{col}" fill-opacity=".35"/>'
                 f'<rect x="{x}" y="{y + 8}" width="{tw}" height="{th}" rx="16" fill="#05070f" fill-opacity=".4"/>'
                 f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="16" fill="url(#face)"/>'
                 f'<rect x="{x + .75}" y="{y + .75}" width="{tw - 1.5}" height="{th - 1.5}" rx="15.25" fill="none" stroke="url(#bev)" stroke-width="1.5"/>'
                 f'<rect x="{x + 20}" y="{y}" width="36" height="2" rx="1" fill="{col}"/>'
                 + extruded_text(x + 18, y + 54, num, 36, col, shade(col, .35), 4, ls="-1") +
                 f'<text class="t" x="{x + 18}" y="{y + 82}" fill="#e2e8f0" font-size="14" font-weight="700">{esc(lab)}</text>'
                 f'<text class="t" x="{x + 18}" y="{y + 100}" fill="{DIM}" font-size="12">{esc(sub)}</text></g>')
    cur = s["current"]
    fy = 66 + 2 * (th + gy) + 6
    dot = "#22c55e" if cur else DIM
    b.append(f'<g class="in"><rect x="32" y="{fy}" width="528" height="34" rx="17" fill="#ffffff" fill-opacity=".05" stroke="#ffffff" stroke-opacity=".1"/>'
             f'<circle class="pulse" cx="52" cy="{fy + 17}" r="5" fill="{dot}"/>'
             f'<text class="t" x="66" y="{fy + 22}" fill="#cbd5e1" font-size="13.5"><tspan font-weight="700" fill="{INK}">Current streak: {cur} day{"s" if cur != 1 else ""}</tspan>'
             f'  ·  {s["public_repos"]} public repositories</text></g>')
    write("stats-overview.svg", svg(W, H, "GitHub stats overview", "\n".join(b), css, defs))


# ---------------------------------------------------------------- languages
def build_languages(s):
    W, H = 600, 420
    X, Y, CW, CH = 6, 6, 588, 390
    top = s["langs"][:6]
    total = sum(v for _, (v, _) in s["langs"]) or 1
    css = ".beam{animation:stretch 1.1s cubic-bezier(.2,.8,.2,1) both;transform-box:fill-box;transform-origin:0 50%}" \
          "@keyframes stretch{from{transform:scaleX(0)}to{transform:scaleX(1)}}"
    defs = common_defs("l", "#f472b6", "#a78bfa") + \
        '<radialGradient id="gl" cx="1" cy="0" r="1"><stop offset="0" stop-color="#ec4899" stop-opacity=".2"/><stop offset=".55" stop-color="#ec4899" stop-opacity="0"/></radialGradient>'
    b = [card3d("l", X, Y, CW, CH, rx=24, depth=12, accent="#f472b6",
                glow=f'<rect x="{X}" y="{Y}" width="{CW}" height="{CH}" rx="24" fill="url(#gl)"/>')]
    b.append(f'<text class="m in" x="32" y="46" fill="#f472b6" font-size="12" font-weight="700" letter-spacing="2">TOP LANGUAGES</text>'
             f'<text class="t in" x="568" y="46" fill="{DIM}" font-size="12.5" text-anchor="end">public repos · by code size</text>')
    BX, BW, BH, DX, DY = 170, 330, 20, 10, -8  # beam origin, max length, height, depth offset
    for i, (name, (size, col)) in enumerate(top):
        pct = size / total * 100
        y = 92 + i * 47
        ln = max(6, BW * size / top[0][1][0])
        b.append(f'<g class="in" style="animation-delay:{.1 + i * .08:.2f}s">'
                 f'<circle cx="40" cy="{y + 10}" r="5" fill="{col}"/>'
                 f'<text class="t" x="54" y="{y + 15}" fill="#e2e8f0" font-size="14" font-weight="700">{esc(name)}</text>'
                 # track
                 f'<polygon points="{BX},{y} {BX + BW},{y} {BX + BW + DX},{y + DY} {BX + DX},{y + DY}" fill="#ffffff" fill-opacity=".04"/>'
                 f'<rect x="{BX}" y="{y}" width="{BW}" height="{BH}" fill="#ffffff" fill-opacity=".03"/>'
                 f'<g class="beam" style="animation-delay:{.2 + i * .08:.2f}s">'
                 f'<rect x="{BX}" y="{y}" width="{ln:.1f}" height="{BH}" fill="{shade(col, .8)}"/>'
                 f'<polygon points="{BX},{y} {BX + ln:.1f},{y} {BX + ln + DX:.1f},{y + DY} {BX + DX},{y + DY}" fill="{shade(col, 1.25)}"/>'
                 f'<polygon points="{BX + ln:.1f},{y} {BX + ln + DX:.1f},{y + DY} {BX + ln + DX:.1f},{y + DY + BH} {BX + ln:.1f},{y + BH}" fill="{shade(col, .5)}"/>'
                 f'<rect x="{BX}" y="{y}" width="{ln:.1f}" height="1.2" fill="#ffffff" fill-opacity=".4"/></g>'
                 f'<text class="t" x="{BX + BW + DX + 48}" y="{y + 15}" fill="{MUTED}" font-size="13.5" font-weight="700" text-anchor="end">{pct:.1f}%</text></g>')
    if not top:
        b.append(f'<text class="t" x="300" y="210" fill="{MUTED}" font-size="15" text-anchor="middle">No public code yet</text>')
    write("stats-languages.svg", svg(W, H, "Top languages: " + ", ".join(f"{n} {v / total * 100:.0f}%" for n, (v, _) in top),
                                     "\n".join(b), css, defs))


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    s = summarize(fetch(token))
    print(f"{USER}: {s['total']} contributions, {s['commits']} commits, {s['prs']} PRs, {len(s['langs'])} languages")
    build_skyline(s)
    build_overview(s)
    build_languages(s)


if __name__ == "__main__":
    main()
