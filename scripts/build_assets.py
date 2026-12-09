#!/usr/bin/env python3
"""
Builds every SVG in ../assets from the data block below (and data/stats.json for the three stat cards).

    pip install fonttools brotli
    python scripts/build_assets.py

Why a generator: GitHub renders README images through <img>, so SVGs cannot load
fonts, scripts or anything external. This script embeds a per-file *subset* of two
open-license fonts (Unbounded, Martian Mono) as base64 and measures real glyph
widths so layouts are exact. All motion is plain CSS and honours
prefers-reduced-motion. Edit the data, re-run, commit.
"""
from __future__ import annotations

import base64
import io
import math
import pathlib

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
FONTS = HERE / "fonts"

# ───────────────────────────── profile data ─────────────────────────────────
NAME = "Al Marzan"
LINKS = [  # slug, label, value
    ("portfolio", "Portfolio", "almarzan-com.vercel.app"),
    ("email", "Email", "almarzanffxy@gmail.com"),
    ("x", "X", "@md_al_marzan"),
    ("instagram", "Instagram", "@md.almarzan"),
    ("tiktok", "TikTok", "@md.al.marzan"),
]
HERO_ROLES = [
    "Building end-to-end web software",
    "Exploring practical AI systems",
    "Working toward full-stack architecture and applied AI",
]
ROADMAP = [  # track, scope, stage label, stage key
    ("Web Core", "HTML, CSS, JavaScript, React", "Foundation", "water"),
    ("Full Stack", "Next.js, TypeScript, Node.js, SQL/NoSQL", "Active focus", "jade"),
    ("AI Engineering", "Generative AI, RAG, Agents, MCP", "Learning", "lamp"),
    ("Linux & Security", "Linux, Kali Linux, Networking", "Exploring", "slate"),
]
STACK = [  # title, glyph, chips
    ("Frontend", "</>", ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Next.js", "Tailwind CSS"]),
    ("Backend and databases", "{ }", ["Node.js", "Python", "PostgreSQL", "MongoDB"]),
    ("Systems and platforms", ">_", ["Linux", "Kali Linux", "Windows"]),
    ("Developer tools", "./", ["Git", "GitHub", "Visual Studio Code", "Vercel"]),
]
BUILD = [  # title, body, glyph
    ("Full-stack web development",
     "Building end-to-end applications with TypeScript, React, Next.js, Node.js, and SQL/NoSQL databases.", "stack"),
    ("AI engineering",
     "Exploring LLMs, retrieval-augmented generation (RAG), tool-using agents, Model Context Protocol (MCP), "
     "and local models through Ollama.", "net"),
    ("Systems and security",
     "Learning Linux, Kali Linux, networking, and ethical hacking in authorized lab environments.", "shell"),
    ("Engineering philosophy",
     "Understand fundamentals first, build practical software, experiment, debug, and improve continuously.", "loop"),
]
AI = [  # title, body
    ("Generative AI", "Large language models and AI-powered web applications."),
    ("Prompt engineering", "Structured outputs, with techniques for improving reliability and evaluation."),
    ("RAG", "Retrieval-augmented generation connects language models to external knowledge sources and databases."),
    ("AI agents", "Tool-using agents and multi-step automated workflows."),
    ("MCP", "Model Context Protocol: standard ways to connect AI models with tools and external systems."),
    ("Local AI", "Locally hosted models with Ollama, plus workflow automation."),
]
SYSTEMS = [
    "Linux fundamentals, shell scripting, and terminal workflows",
    "Kali Linux tools and system administration",
    "Networking diagnostics, protocols, and troubleshooting",
    "Cybersecurity fundamentals and authorized ethical-hacking labs",
]
LOOP = ["Learn", "Build", "Experiment", "Debug", "Understand", "Improve"]
STATEMENT = ["Building with the web.", "Exploring AI.", "Learning every day."]
SECTIONS = [  # slug, title
    ("about", "About"), ("build", "What I build"), ("roadmap", "Roadmap"), ("stack", "Stack"),
    ("ai", "AI engineering"), ("systems", "Linux and security"), ("loop", "How I work"),
    ("links", "Elsewhere"), ("activity", "GitHub activity"),
]

# ───────────────────────────── design tokens ────────────────────────────────
C = dict(
    ink="#05201A", deep="#031813", panel="#082B23", raised="#0D3A2F", line="#1C5A49",
    paper="#E8F5EE", soft="#B7D3C5", mist="#8CB3A3",
    jade="#3BE8A8", sun="#F42A41", lamp="#F6B445", water="#78CFFF", slate="#9DB4C0",
)

# ───────────────────────────── font handling ────────────────────────────────
FONT_FILES = {
    ("d", 7): "unbounded-latin-700-normal.woff2", ("d", 8): "unbounded-latin-800-normal.woff2",
    ("m", 4): "martian-mono-latin-400-normal.woff2", ("m", 6): "martian-mono-latin-600-normal.woff2",
}
FAMILY = {"d": "Unbounded", "m": "Martian Mono"}
_fonts: dict = {}


def _font(fam, wt):
    key = (fam, wt)
    if key not in _fonts:
        f = TTFont(FONTS / FONT_FILES[key])
        _fonts[key] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    return _fonts[key]


def adv(ch, fam, wt):
    cmap, hmtx, upm = _font(fam, wt)
    g = cmap.get(ord(ch))
    return hmtx[g][0] / upm if g else 0.6


def tw(text, fam, wt, size):
    return sum(adv(c, fam, wt) for c in text) * size


def fit(text, fam, wt, maxw, start):
    size = start
    while tw(text, fam, wt, size) > maxw:
        size -= 0.5
    return size


def wrap(text, fam, wt, size, maxw):
    lines, cur = [], ""
    for w in text.split():
        trial = f"{cur} {w}".strip()
        if tw(trial, fam, wt, size) <= maxw or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def subset_b64(fam, wt, chars):
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = []
    opts.hinting = False
    opts.notdef_outline = True
    opts.name_IDs = [1, 2]
    font = subset.load_font(str(FONTS / FONT_FILES[(fam, wt)]), opts)
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    sub.subset(font)
    buf = io.BytesIO()
    subset.save_font(font, buf, opts)
    return base64.b64encode(buf.getvalue()).decode()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cham(x, y, w, h, c=14):
    """Panel outline with two cut corners (top-right, bottom-left)."""
    return f"M{x:g} {y:g}H{x+w-c:g}L{x+w:g} {y+c:g}V{y+h:g}H{x+c:g}L{x:g} {y+h-c:g}Z"


BASE_CSS = (
    ".d7,.d8{font-family:'Unbounded','Arial Black',system-ui,sans-serif}.d7{font-weight:700}.d8{font-weight:800}"
    ".m4,.m6{font-family:'Martian Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono',monospace}"
    ".m4{font-weight:400}.m6{font-weight:600}"
    "@keyframes blink{0%{opacity:1}50%{opacity:0}}.bl{animation:blink 1.1s steps(1,end) infinite}"
    "@keyframes pls{0%,100%{opacity:.2}50%{opacity:1}}@keyframes pls3{0%,100%{opacity:.12}50%{opacity:.36}}"
    "@keyframes march{to{stroke-dashoffset:-20}}@keyframes twk{0%,100%{opacity:.1}50%{opacity:.95}}"
)
REDUCE = ("@media (prefers-reduced-motion:reduce){*{animation:none!important}"
          ".cv{transform:translateX(6000px)}.cg{display:none}.gt{opacity:1!important}.alt{display:none}}")
FILTERS = (
    '<filter id="gl" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="3" result="b"/>'
    '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
    '<filter id="bl" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="18"/></filter>'
    '<filter id="bl2" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9"/></filter>'
    '<filter id="bl6" x="-20%" y="-300%" width="140%" height="700%"><feGaussianBlur stdDeviation="6"/></filter>'
)


class Svg:
    def __init__(self, name, w, h, title, desc=""):
        self.name, self.w, self.h, self.title, self.desc = name, w, h, title, desc
        self.defs, self.css, self.body, self.used, self.n = [FILTERS], [], [], {}, 0

    def uid(self, p="k"):
        self.n += 1
        return f"{p}{self.n}"

    def add(self, *parts):
        self.body.extend(parts)

    def use(self, fam, wt, txt):
        self.used.setdefault((fam, wt), set()).update(txt)

    def t(self, x, y, txt, fam, wt, size, fill, anchor="start", extra=""):
        self.use(fam, wt, txt)
        return (f'<text x="{x:g}" y="{y:g}" class="{fam}{wt}" font-size="{size:g}" fill="{fill}" '
                f'text-anchor="{anchor}" {extra}>{esc(txt)}</text>')

    def rich(self, x, y, segs, size, anchor="start", extra=""):
        """segs: (text, fam, wt, fill)"""
        for t, f, w, _ in segs:
            self.use(f, w, t)
        inner = "".join(f'<tspan class="{f}{w}" fill="{fl}">{esc(t)}</tspan>' for t, f, w, fl in segs)
        return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" text-anchor="{anchor}" '
                f'xml:space="preserve" {extra}>{inner}</text>')

    def typed(self, x, y, segs, size, bg, T, t0, cps, erase=None, cursor_until=None, clip=None, gate=None, alt=False):
        """Typewriter line: text sits under a cover that steps right (and back, if erase=(start, dur))."""
        text = "".join(g[0] for g in segs)
        n = len(text)
        fam, wt = segs[0][1], segs[0][2]
        cw = adv("0", fam, wt) * size
        dur, steps = n / cps, n + 3
        wend, cover_w = round(steps * cw, 2), round((n + 6) * cw, 2)
        k, g = self.uid("ty"), self.uid("cg")
        P = lambda t: f"{t / T * 100:.3f}"
        a, b = t0, t0 + dur
        fr = (f"0%{{transform:translateX(0)}}{P(a)}%{{transform:translateX(0);"
              f"animation-timing-function:steps({steps},end)}}{P(b)}%{{transform:translateX({wend}px)}}")
        if erase:
            es, ed = erase
            fr += (f"{P(es)}%{{transform:translateX({wend}px);animation-timing-function:steps({steps},end)}}"
                   f"{P(es + ed)}%{{transform:translateX(0)}}100%{{transform:translateX(0)}}")
            cend = es + ed
        else:
            fr += f"100%{{transform:translateX({wend}px)}}"
            cend = cursor_until if cursor_until is not None else T
        self.css.append(f"@keyframes {k}{{{fr}}}")
        cur_kf = f"0%,{P(a - 0.02)}%{{opacity:0}}{P(a)}%,{P(min(cend, T))}%{{opacity:1}}"
        if cend < T:
            cur_kf += f"{P(cend + 0.02)}%,100%{{opacity:0}}"
        self.css.append(f"@keyframes {g}{{{cur_kf}}}")
        inner = (
            f'<g class="cv" style="animation:{k} {T}s linear infinite">'
            f'<rect x="{x:g}" y="{y - size * 0.95:g}" width="{cover_w}" height="{size * 1.45:g}" fill="{bg}"/>'
            f'<g class="cg" style="opacity:0;animation:{g} {T}s linear infinite">'
            f'<rect class="bl" x="{x:g}" y="{y - size * 0.82:g}" width="{cw * 0.8:g}" height="{size * 1.02:g}" '
            f'fill="{C["jade"]}" filter="url(#gl)"/></g></g>'
        )
        body = self.rich(x, y, segs, size) + (f'<g clip-path="url(#{clip})">{inner}</g>' if clip else inner)
        if gate:  # lines that share a position exist only during their own slot, so covers never stack
            gn = self.uid("gt")
            on, off = gate
            self.css.append(f"@keyframes {gn}{{0%,{P(on - 0.05)}%{{opacity:0}}{P(on)}%,{P(off)}%{{opacity:1}}"
                            f"{P(off + 0.05)}%,100%{{opacity:0}}}}")
            body = (f'<g class="gt{" alt" if alt else ""}" style="opacity:0;animation:{gn} {T}s linear infinite">'
                    f'{body}</g>')
        self.add(body)
        return b

    def render(self):
        faces = []
        for (fam, wt), chars in sorted(self.used.items()):
            b64 = subset_b64(fam, wt, "".join(sorted(chars)))
            faces.append(f"@font-face{{font-family:'{FAMILY[fam]}';font-weight:{wt * 100};"
                         f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}")
        style = "".join(faces) + BASE_CSS + "".join(self.css) + REDUCE
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
               f'height="{self.h}" role="img" aria-labelledby="t d"><title id="t">{esc(self.title)}</title>'
               f'<desc id="d">{esc(self.desc)}</desc><style>{style}</style><defs>{"".join(self.defs)}</defs>'
               f'{"".join(self.body)}</svg>')
        path = ASSETS / f"{self.name}.svg"
        path.write_text(svg, encoding="utf-8")
        return len(svg)


# ───────────────────────────── hero ─────────────────────────────────────────
def hero():
    s = Svg("hero", 960, 360, f"{NAME}, Full Stack Developer learning AI engineering",
            "Animated banner. A red sun with three rotating orbit rings on the right. On the left: the name, "
            "two role lines, a typed line cycling through three focus areas, and two status chips.")
    cx, cy = 760, 180
    j, sun = C["jade"], C["sun"]
    s.defs += [
        f'<clipPath id="pc"><path d="{cham(1, 1, 958, 358, 22)}"/></clipPath>',
        f'<clipPath id="strip"><path d="{cham(44, 212, 552, 46, 10)}"/></clipPath>',
        f'<radialGradient id="halo" cx="{cx}" cy="{cy}" r="380" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{sun}" stop-opacity=".26"/><stop offset=".55" stop-color="{sun}" stop-opacity=".06"/>'
        f'<stop offset="1" stop-color="{sun}" stop-opacity="0"/></radialGradient>',
        f'<radialGradient id="disc" cx="38%" cy="32%" r="80%"><stop offset="0" stop-color="#FF6B79"/>'
        f'<stop offset=".6" stop-color="{sun}"/><stop offset="1" stop-color="#9E1027"/></radialGradient>',
        f'<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">'
        f'<circle cx="2" cy="2" r="1" fill="{j}" fill-opacity=".4"/></pattern>',
        f'<radialGradient id="gm" cx="{cx}" cy="{cy}" r="360" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></radialGradient>',
        '<mask id="gmask"><rect width="960" height="360" fill="url(#gm)"/></mask>',
        f'<linearGradient id="trav"><stop offset="0" stop-color="{j}" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="{j}"/><stop offset="1" stop-color="{j}" stop-opacity="0"/></linearGradient>',
    ]
    ori = f"transform-origin:{cx}px {cy}px"
    s.css.append(
        "@keyframes spin{to{transform:rotate(360deg)}}@keyframes spinr{to{transform:rotate(-360deg)}}"
        "@keyframes breathe{50%{transform:scale(1.04)}}"
        "@keyframes ping{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.4);opacity:0}}"
        "@keyframes trav{from{transform:translateX(-240px)}to{transform:translateX(1200px)}}"
        "@keyframes trav2{from{transform:translateX(1200px)}to{transform:translateX(-240px)}}"
        "@keyframes sonar{0%{transform:scale(1);opacity:.6}100%{transform:scale(3.2);opacity:0}}"
        "@keyframes halo{0%,100%{opacity:.7}50%{opacity:1}}"
    )

    def pt(r, a):
        return cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))

    def arc(r, a0, a1):
        (x0, y0), (x1, y1) = pt(r, a0), pt(r, a1)
        return f"M{x0:.2f} {y0:.2f}A{r} {r} 0 0 1 {x1:.2f} {y1:.2f}"

    def dot(r, a, rad, fill, op=1, filt=""):
        x, y = pt(r, a)
        return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{rad}" fill="{fill}" fill-opacity="{op}" {filt}/>'

    trail = "".join(dot(158, -6 * (i + 1), r, j, o) for i, (r, o) in enumerate([(3.6, .55), (2.8, .3), (2, .15)]))
    import random
    rnd = random.Random(7)
    stars = ""
    for _ in range(46):
        x, y = rnd.uniform(18, 942), rnd.uniform(14, 346)
        if x < 612 and 56 < y < 336:
            continue
        col = rnd.choice([j, C["paper"], C["water"]])
        stars += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rnd.choice([.8, 1.1, 1.5])}" fill="{col}" style="opacity:.1;'
                  f'animation:twk {rnd.uniform(3, 7):.1f}s ease-in-out infinite;animation-delay:-{rnd.uniform(0, 6):.1f}s"/>')
    sonar = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="52" fill="none" stroke="{sun}" stroke-width="1.6" style="transform-box:fill-box;'
        f'transform-origin:center;opacity:0;animation:sonar 6s ease-out infinite;animation-delay:{d}s"/>' for d in (0, 3))
    s.add(
        '<g clip-path="url(#pc)">',
        f'<rect width="960" height="360" fill="{C["ink"]}"/><rect width="960" height="360" fill="url(#halo)" style="animation:halo 7s ease-in-out infinite"/>',
        stars,
        '<rect width="960" height="360" fill="url(#dots)" mask="url(#gmask)"/>',
        f'<path d="M{cx - 190} {cy}H{cx + 190}M{cx} {cy - 190}V{cy + 190}" stroke="{C["line"]}" stroke-width="1" opacity=".7"/>',
        # outer dotted ring + satellite with tail
        f'<g style="{ori};animation:spin 90s linear infinite"><circle cx="{cx}" cy="{cy}" r="158" fill="none" '
        f'stroke="{j}" stroke-opacity=".45" stroke-width="1.6" stroke-dasharray="1 9" stroke-linecap="round"/></g>',
        f'<g style="{ori};animation:spin 28s linear infinite">{dot(158, 0, 4.6, j, 1, "filter=\"url(#gl)\"")}{trail}</g>',
        # middle ring, counter-rotating arcs
        f'<circle cx="{cx}" cy="{cy}" r="124" fill="none" stroke="{C["paper"]}" stroke-opacity=".14"/>',
        f'<g style="{ori};animation:spinr 44s linear infinite"><path d="{arc(124, 200, 238)}" fill="none" stroke="{j}" '
        f'stroke-width="2.2" stroke-linecap="round"/><path d="{arc(124, 20, 52)}" fill="none" stroke="{j}" '
        f'stroke-opacity=".6" stroke-width="2.2" stroke-linecap="round"/>{dot(124, 120, 3.6, C["water"], 1, "filter=\"url(#gl)\"")}</g>',
        # inner dashed ring
        f'<g style="{ori};animation:spin 26s linear infinite"><circle cx="{cx}" cy="{cy}" r="92" fill="none" '
        f'stroke="{j}" stroke-opacity=".5" stroke-dasharray="3 7"/></g>',
        sonar,
        # sun
        f'<circle cx="{cx}" cy="{cy}" r="66" fill="{sun}" opacity=".5" filter="url(#bl)"/>',
        f'<g style="transform-box:fill-box;transform-origin:center;animation:breathe 7s ease-in-out infinite">'
        f'<circle cx="{cx}" cy="{cy}" r="52" fill="url(#disc)"/></g>',
        f'<rect x="0" y="356" width="240" height="3" fill="url(#trav)" style="animation:trav 8s linear infinite"/>',
        f'<rect x="0" y="1" width="240" height="2" fill="url(#trav)" opacity=".6" style="animation:trav2 11s linear infinite"/>',
        "</g>",
        f'<path d="{cham(1, 1, 958, 358, 22)}" fill="none" stroke="{C["line"]}" stroke-width="1.5"/>',
    )
    # type
    size = fit(NAME, "d", 8, 520, 62)
    s.add(s.t(44, 120, NAME, "d", 8, size, j, extra='filter="url(#bl2)" style="opacity:.2;animation:pls3 6s ease-in-out infinite"'))
    s.add(s.t(44, 120, NAME, "d", 8, size, C["paper"]))
    s.add(s.t(46, 162, "Full Stack Developer", "m", 6, 18, C["paper"]))
    s.add(s.t(46, 190, "Learning AI Engineering", "m", 4, 18, C["jade"]))
    # readout strip with typed roles (one orchestrated sequence: type, hold, erase, next)
    s.add(f'<path d="{cham(44, 212, 552, 46, 10)}" fill="none" stroke="{j}" stroke-width="7" style="opacity:.1;animation:pls3 4s ease-in-out infinite"/>',
          f'<path d="{cham(44, 212, 552, 46, 10)}" fill="{C["deep"]}" stroke="{C["line"]}"/>')
    s.add(s.t(60, 241, ">", "m", 6, 13, C["jade"]))
    T, slot = 6 * len(HERO_ROLES), 6
    for i, role in enumerate(HERO_ROLES):
        s.typed(78, 241, [(role, "m", 4, C["paper"])], 13, C["deep"], T, 0.5 + slot * i, 22,
                erase=(slot * i + 4.6, 0.9), clip="strip", gate=(slot * i + 0.3, slot * i + 5.6), alt=i > 0)
    # chips
    s.add(f'<rect x="44" y="288" width="138" height="30" rx="4" fill="{C["deep"]}" stroke="{C["line"]}"/>',
          f'<circle cx="62" cy="303" r="5" fill="none" stroke="{j}" stroke-width="1.4"/><circle cx="62" cy="303" r="1.8" fill="{j}"/>',
          s.t(76, 307, "Bangladesh", "m", 4, 12, C["paper"]))
    seg1, seg2 = "Active focus  ", "Next.js, TypeScript, Node.js"
    w2 = tw(seg1, "m", 6, 12) + tw(seg2, "m", 4, 12) + 48
    s.add(f'<rect x="194" y="288" width="{w2:.0f}" height="30" rx="4" fill="{C["deep"]}" stroke="{C["line"]}"/>',
          f'<circle cx="212" cy="303" r="3.4" fill="{sun}"/>'
          f'<circle cx="212" cy="303" r="3.4" fill="none" stroke="{sun}" style="transform-box:fill-box;transform-origin:center;animation:ping 2.4s ease-out infinite"/>',
          s.rich(226, 307, [(seg1, "m", 6, C["paper"]), (seg2, "m", 4, C["mist"])], 12))
    assert 194 + w2 < 600, "hero chip collides with the orbit rings"
    return s.render()


# ───────────────────────────── section header / divider / chips ─────────────
def header(slug, title, i):
    s = Svg(f"h-{slug}", 960, 56, title)
    J = C["jade"]
    x0 = 26 + tw(title, "d", 7, 20) + 22
    L = 926 - x0
    dl = f"animation-delay:-{(i * 1.7) % 6:.1f}s"
    s.css.append(f"@keyframes tr{{from{{stroke-dashoffset:56}}to{{stroke-dashoffset:-{L:.0f}}}}}")
    s.add(f'<path d="{cham(1, 1, 958, 54, 10)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.2"/>',
          f'<rect x="-3" y="12" width="11" height="32" fill="{J}" style="opacity:.2;animation:pls 3.2s ease-in-out infinite;{dl}"/>',
          f'<rect x="1" y="14" width="4" height="28" fill="{J}"/>',
          s.t(26, 35, title, "d", 7, 20, C["paper"]),
          f'<path d="M{x0:.0f} 28H926" stroke="{C["line"]}" stroke-width="1.5"/>',
          f'<path d="M{x0:.0f} 28H926" stroke="{J}" stroke-width="9" stroke-linecap="round" stroke-opacity=".2" stroke-dasharray="56 {L + 60:.0f}" style="animation:tr 6s linear infinite;{dl}"/>',
          f'<path d="M{x0:.0f} 28H926" stroke="{J}" stroke-width="2" stroke-dasharray="56 {L + 60:.0f}" style="animation:tr 6s linear infinite;{dl}"/>',
          f'<rect x="930" y="19" width="18" height="18" transform="rotate(45 939 28)" fill="{J}" style="opacity:.2;animation:pls 3.2s ease-in-out infinite;{dl}"/>',
          f'<rect x="934" y="23" width="10" height="10" transform="rotate(45 939 28)" fill="{C["panel"]}" stroke="{J}" stroke-width="1.5"/>')
    return s.render()


def divider():
    s = Svg("divider", 960, 20, "Section divider")
    s.css.append("@keyframes dv{from{transform:translateX(-200px)}to{transform:translateX(1000px)}}")
    s.defs.append(f'<linearGradient id="g"><stop offset="0" stop-color="{C["jade"]}" stop-opacity="0"/>'
                  f'<stop offset=".5" stop-color="{C["jade"]}"/><stop offset="1" stop-color="{C["jade"]}" stop-opacity="0"/></linearGradient>')
    s.add(f'<path d="M0 10H960" stroke="{C["line"]}" stroke-width="1.5"/>',
          '<rect x="0" y="5.5" width="200" height="9" fill="url(#g)" opacity=".3" style="animation:dv 9s linear infinite"/>',
          '<rect x="0" y="8.5" width="200" height="3" fill="url(#g)" style="animation:dv 9s linear infinite"/>')
    return s.render()


def link_chip(slug, label, value, i):
    w = int(max(tw(label, "m", 4, 10.5), tw(value, "m", 6, 13)) + 52)
    h = 54
    s = Svg(f"link-{slug}", w, h, f"{label}: {value}")
    s.css.append(f"@keyframes lt{{from{{transform:translateX(-90px)}}to{{transform:translateX({w + 20}px)}}}}")
    s.defs += [f'<clipPath id="c"><path d="{cham(1, 1, w - 2, h - 2, 10)}"/></clipPath>',
               f'<linearGradient id="g"><stop offset="0" stop-color="{C["jade"]}" stop-opacity="0"/>'
               f'<stop offset=".5" stop-color="{C["jade"]}"/><stop offset="1" stop-color="{C["jade"]}" stop-opacity="0"/></linearGradient>']
    s.add(f'<path d="{cham(1, 1, w - 2, h - 2, 10)}" fill="{C["panel"]}"/>',
          f'<g clip-path="url(#c)"><rect x="0" y="0" width="10" height="{h}" fill="{C["jade"]}" style="opacity:.2;animation:pls 3.4s ease-in-out infinite;animation-delay:-{i * .7:.1f}s"/><rect x="0" y="0" width="4" height="{h}" fill="{C["jade"]}"/>'
          f'<rect x="0" y="{h - 8}" width="90" height="8" fill="url(#g)" opacity=".3" style="animation:lt 5s linear infinite;animation-delay:-{i * 1.3:.1f}s"/>'
          f'<rect x="0" y="{h - 3}" width="90" height="2" fill="url(#g)" style="animation:lt 5s linear infinite;animation-delay:-{i * 1.3:.1f}s"/></g>',
          f'<path d="{cham(1, 1, w - 2, h - 2, 10)}" fill="none" stroke="{C["line"]}" stroke-width="1.2"/>',
          f'<path d="{cham(1, 1, w - 2, h - 2, 10)}" fill="none" stroke="{C["jade"]}" stroke-width="1.2" style="opacity:.2;animation:pls 4s ease-in-out infinite;animation-delay:-{i * .8:.1f}s"/>',
          s.t(22, 21, label, "m", 4, 10.5, C["mist"]), s.t(22, 40, value, "m", 6, 13, C["paper"]))
    return s.render()


# ───────────────────────────── about (terminal) ─────────────────────────────
def bio():
    s = Svg("bio", 960, 290, "About Al Marzan",
            "A terminal window that types three commands: whoami, cat overview, cat direction, each followed by its output.")
    P, J, S, M = C["paper"], C["jade"], C["soft"], C["mist"]
    s.css.append("@keyframes ss{from{transform:translateY(48px)}to{transform:translateY(288px)}}")
    s.defs += [f'<clipPath id="bc"><path d="{cham(1, 1, 958, 288, 18)}"/></clipPath>',
               f'<linearGradient id="sl"><stop offset="0" stop-color="{J}" stop-opacity="0"/><stop offset=".5" stop-color="{J}"/><stop offset="1" stop-color="{J}" stop-opacity="0"/></linearGradient>']
    s.add(f'<path d="{cham(1, 1, 958, 288, 18)}" fill="none" stroke="{J}" stroke-width="8" style="opacity:.1;animation:pls3 5s ease-in-out infinite"/>',
          f'<path d="{cham(1, 1, 958, 288, 18)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.5"/>',
          f'<path d="M1 46H942" stroke="{C["line"]}"/>',
          s.t(24, 30, "~/al-marzan/profile", "m", 4, 12, M),
          f'<rect x="926" y="20" width="10" height="10" fill="{J}" class="bl"/>')
    lines = [
        ([("$ ", "m", 6, J), ("whoami", "m", 6, P)], 16),
        ([("Al Marzan, full stack developer, learning AI engineering.", "m", 4, S)], 40),
        ([("$ ", "m", 6, J), ("cat overview", "m", 6, P)], 16),
        ([("A developer focused on building end-to-end web applications across frontend and", "m", 4, S)], 40),
        ([("backend technologies and databases, and exploring practical applications of AI.", "m", 4, S)], 40),
        ([("$ ", "m", 6, J), ("cat direction", "m", 6, P)], 16),
        ([("Become a Software Engineer focused on Full-Stack Architecture and Applied AI.", "m", 4, S)], 40),
    ]
    t, starts = 0.8, []
    for segs, cps in lines:
        starts.append(t)
        n = sum(len(g[0]) for g in segs)
        t += n / cps + (0.5 if cps == 16 else 0.14)
    T = round(t + 7)
    for i, (segs, cps) in enumerate(lines):
        nxt = starts[i + 1] if i + 1 < len(lines) else T
        s.typed(28, 84 + i * 27, segs, 14, C["panel"], T, starts[i], cps, cursor_until=nxt)
    s.add('<g clip-path="url(#bc)"><rect x="0" y="0" width="960" height="12" fill="url(#sl)" opacity=".07" style="animation:ss 8s linear infinite"/>'
          '<rect x="0" y="5" width="960" height="1.5" fill="url(#sl)" opacity=".35" style="animation:ss 8s linear infinite"/></g>')
    return s.render()


# ───────────────────────────── what I build ─────────────────────────────────
def glyph(kind, gx, gy, s):
    j = C["jade"]
    if kind == "stack":
        s.css.append("@keyframes lay{0%,100%{fill-opacity:.05;stroke-opacity:.45}18%{fill-opacity:.42;stroke-opacity:1}42%{fill-opacity:.05;stroke-opacity:.45}}")
        out = ""
        for k in (2, 1, 0):
            dy = k * 17
            pts = f"{gx + 36},{gy + 6 + dy} {gx + 66},{gy + 19 + dy} {gx + 36},{gy + 32 + dy} {gx + 6},{gy + 19 + dy}"
            out += (f'<polygon points="{pts}" fill="{j}" stroke="{j}" stroke-width="1.5" stroke-linejoin="round" '
                    f'style="fill-opacity:.05;animation:lay 3.6s ease-in-out infinite;animation-delay:{k * 0.45:.2f}s"/>')
        return out
    if kind == "net":
        s.css.append("@keyframes df{to{stroke-dashoffset:-14}}@keyframes np{0%,100%{opacity:.4}50%{opacity:1}}")
        c = (gx + 36, gy + 36)
        out = ""
        for i in range(5):
            a = math.radians(-90 + 72 * i)
            x, y = c[0] + 28 * math.cos(a), c[1] + 28 * math.sin(a)
            out += (f'<line x1="{c[0]}" y1="{c[1]}" x2="{x:.1f}" y2="{y:.1f}" stroke="{j}" stroke-opacity=".5" '
                    f'stroke-dasharray="2 5" style="animation:df 1.6s linear infinite"/>'
                    f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.8" fill="{j}" style="animation:np 3s ease-in-out infinite;animation-delay:{i * .55:.2f}s"/>')
        return out + f'<circle cx="{c[0]}" cy="{c[1]}" r="6.5" fill="{j}" filter="url(#gl)"/>'
    if kind == "shell":
        s.use("m", 6, ">")
        return (f'<path d="{cham(gx + 4, gy + 10, 64, 52, 10)}" fill="none" stroke="{j}" stroke-width="1.6"/>'
                f'<text x="{gx + 15}" y="{gy + 44}" class="m6" font-size="22" fill="{j}">&gt;</text>'
                f'<rect class="bl" x="{gx + 36}" y="{gy + 41}" width="14" height="3.4" fill="{j}"/>')
    # loop
    c = (gx + 36, gy + 36)
    s.css.append("@keyframes lp{to{transform:rotate(360deg)}}")
    return (f'<g style="transform-origin:{c[0]}px {c[1]}px;animation:lp 9s linear infinite">'
            f'<circle cx="{c[0]}" cy="{c[1]}" r="26" fill="none" stroke="{j}" stroke-width="2" stroke-dasharray="122 41"/>'
            f'<polygon points="{c[0] - 5},{c[1] - 31} {c[0] - 5},{c[1] - 21} {c[0] + 5},{c[1] - 26}" fill="{j}"/></g>'
            f'<circle cx="{c[0]}" cy="{c[1]}" r="4" fill="{j}" filter="url(#gl)"/>')


def build():
    s = Svg("build", 960, 356, "What Al Marzan builds and explores",
            "Four panels with small animated glyphs: full-stack web development, AI engineering, systems and security, engineering philosophy.")
    s.css.append("@keyframes pg{0%,100%{opacity:0}6%{opacity:1}26%{opacity:1}38%{opacity:0}}")
    for i, (title, body, kind) in enumerate(BUILD):
        x, y = (i % 2) * 488, (i // 2) * 186
        s.add(f'<path d="{cham(x + 1, y + 1, 470, 168, 14)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.4"/>',
              f'<g filter="url(#gl)">{glyph(kind, x + 28, y + 49, s)}</g>', s.t(x + 120, y + 44, title, "d", 7, 15, C["paper"]))
        s.add(f'<g style="opacity:0;animation:pg 12s linear infinite;animation-delay:{i * 3}s">'
              f'<path d="{cham(x + 1, y + 1, 470, 168, 14)}" fill="none" stroke="{C["jade"]}" stroke-width="8" stroke-opacity=".16"/>'
              f'<path d="{cham(x + 1, y + 1, 470, 168, 14)}" fill="none" stroke="{C["jade"]}" stroke-width="1.6"/></g>')
        for k, ln in enumerate(wrap(body, "m", 4, 12, 470 - 120 - 26)):
            s.add(s.t(x + 120, y + 76 + k * 20, ln, "m", 4, 12, C["soft"]))
    return s.render()


# ───────────────────────────── roadmap ──────────────────────────────────────
def roadmap():
    s = Svg("roadmap", 960, 270, "Learning roadmap",
            "Four tracks flow into one destination. Web Core: Foundation. Full Stack: Active focus. AI Engineering: Learning. "
            "Linux and Security: Exploring. Long-term direction: Software Engineer focused on Full-Stack Architecture and Applied AI.")
    s.css.append("@keyframes flow{0%{transform:translateX(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translateX(160px);opacity:0}}"
                 "@keyframes glow{0%,100%{opacity:.45}50%{opacity:1}}")
    s.defs.append(f'<linearGradient id="tl"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
    s.add(f'<path d="{cham(1, 1, 958, 268, 18)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.5"/>')
    style = {  # dash pattern, line opacity, packet seconds, glow packet
        "jade": ("", .6, 2.4, True), "water": ("", .5, 4.8, False),
        "lamp": ("6 5", .6, 3.6, False), "slate": ("2 6", .8, 6.5, False),
    }
    ys = [52, 114, 176, 238]
    for (track, scope, stage, key), cy in zip(ROADMAP, ys):
        col = C[key]
        dash, lo, secs, glow = style[key]
        pw = 26 + tw(stage, "m", 6, 11) + 16
        s.add(s.t(28, cy - 2, track, "d", 7, 15, C["paper"]), s.t(28, cy + 18, scope, "m", 4, 12, C["mist"]),
              f'<rect x="392" y="{cy - 13}" width="{pw:.0f}" height="26" rx="13" fill="{col}" fill-opacity=".14" stroke="{col}" stroke-opacity=".9"/>',
              f'<circle cx="406" cy="{cy}" r="3" fill="{col}"/>', s.t(418, cy + 4, stage, "m", 6, 11, col),
              f'<path d="M548 {cy}H722" stroke="{col}" stroke-opacity="{lo}" stroke-width="{2 if key == "jade" else 1.5}" '
              f'{f"stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>', f'<circle cx="722" cy="{cy}" r="3.5" fill="{col}"/>')
        if key == "jade":
            s.add(f'<rect x="392" y="{cy - 13}" width="{pw:.0f}" height="26" rx="13" fill="none" stroke="{col}" stroke-width="7" stroke-opacity=".2" style="animation:glow 2.8s ease-in-out infinite"/>')
        for d in ([0, secs / 2] if glow else [0]):
            s.add(f'<rect x="548" y="{cy - 1.8}" width="16" height="3.6" rx="1.8" fill="{col}" '
                  f'filter="url(#gl)" style="opacity:0;animation:flow {secs}s linear infinite;animation-delay:{d + ys.index(cy) * .3:.1f}s"/>')
        if cy != ys[-1]:
            s.add(f'<path d="M24 {cy + 31}H700" stroke="{C["line"]}" stroke-opacity=".5"/>')
    s.add(f'<path d="M722 {ys[0]}V{ys[-1]}M722 {(ys[0] + ys[-1]) // 2}H752" stroke="{C["line"]}" stroke-width="1.6" fill="none"/>')
    tx, ty = 752, 56
    s.add(f'<path d="{cham(tx, ty, 192, 176, 14)}" fill="none" stroke="{C["jade"]}" stroke-width="9" stroke-opacity=".16" style="animation:glow 4s ease-in-out infinite"/>',
          f'<path d="{cham(tx, ty, 192, 176, 14)}" fill="{C["raised"]}" stroke="{C["jade"]}" stroke-width="1.5" style="animation:glow 4s ease-in-out infinite"/>',
          s.t(tx + 18, ty + 30, "Long-term direction", "m", 4, 11, C["mist"]),
          s.t(tx + 18, ty + 62, "Software", "d", 8, 17, C["paper"]), s.t(tx + 18, ty + 86, "Engineer", "d", 8, 17, C["paper"]))
    for k, ln in enumerate(wrap("Full-Stack Architecture and Applied AI", "m", 4, 11, 192 - 36)):
        s.add(s.t(tx + 18, ty + 118 + k * 19, ln, "m", 4, 11, C["jade"]))
    return s.render()


# ───────────────────────────── stack ────────────────────────────────────────
def stack():
    s = Svg("stack", 960, 284, "Core technology stack",
            "Four groups. Frontend: HTML, CSS, JavaScript, TypeScript, React, Next.js, Tailwind CSS. Backend and databases: Node.js, "
            "Python, PostgreSQL, MongoDB. Systems and platforms: Linux, Kali Linux, Windows. Developer tools: Git, GitHub, Visual Studio Code, Vercel.")
    s.css.append("@keyframes scan{0%,100%{opacity:0}3%{opacity:1}10%{opacity:0}}")
    idx = 0
    for gi, (title, glyph_txt, chips) in enumerate(STACK):
        x, y = (gi % 2) * 488, (gi // 2) * 150
        s.add(f'<path d="{cham(x + 1, y + 1, 470, 132, 14)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.4"/>',
              s.t(x + 22, y + 36, glyph_txt, "m", 6, 13, C["jade"]),
              s.t(x + 22 + tw(glyph_txt, "m", 6, 13) + 14, y + 36, title, "d", 7, 14, C["paper"]))
        cx_, cy_ = x + 22, y + 56
        for chip in chips:
            w = tw(chip, "m", 4, 12) + 24
            if cx_ + w > x + 470 - 14:
                cx_, cy_ = x + 22, cy_ + 36
            s.add(f'<rect x="{cx_:.1f}" y="{cy_}" width="{w:.1f}" height="28" rx="4" fill="{C["raised"]}" stroke="{C["line"]}"/>',
                  f'<rect x="{cx_:.1f}" y="{cy_}" width="{w:.1f}" height="28" rx="4" fill="{C["jade"]}" fill-opacity=".16" '
                  f'stroke="{C["jade"]}" filter="url(#gl)" style="opacity:0;animation:scan 9s linear infinite;animation-delay:{idx * .42:.2f}s"/>',
                  s.t(cx_ + 12, cy_ + 18.5, chip, "m", 4, 12, C["paper"]))
            cx_ += w + 8
            idx += 1
    return s.render()


# ───────────────────────────── AI engineering ───────────────────────────────
def ai():
    s = Svg("ai", 960, 336, "AI engineering learning areas",
            "Six cards on two tracks with a light pulse travelling through them: Generative AI, Prompt engineering, RAG, AI agents, MCP, Local AI.")
    T, J = 12, C["jade"]
    s.defs.append(f'<linearGradient id="tail"><stop offset="0" stop-color="{J}" stop-opacity="0"/><stop offset="1" stop-color="{J}"/></linearGradient>')
    s.css.append(
        "@keyframes pk{0%{transform:translateX(0);opacity:0}1%{opacity:1}49%{transform:translateX(960px);opacity:1}"
        "50%{transform:translateX(960px);opacity:0}100%{transform:translateX(0);opacity:0}}"
        "@keyframes hl{0%{opacity:0}4%{opacity:1}10%{opacity:1}22%{opacity:0}100%{opacity:0}}")
    for r in (0, 1):
        ry = r * 176
        s.add(f'<path d="M0 {ry + 10}H960" stroke="{C["line"]}" stroke-width="1.5"/>',
              f'<g style="opacity:0;animation:pk {T}s linear infinite;animation-delay:{r * 6}s">'
              f'<rect x="-80" y="{ry + 8.8}" width="80" height="2.4" fill="url(#tail)"/>'
              f'<circle cx="0" cy="{ry + 10}" r="4.6" fill="{J}" filter="url(#gl)"/></g>')
    for i, (title, body) in enumerate(AI):
        r, c = divmod(i, 3)
        x, ry = c * 328, r * 176
        mid = x + 152
        delay = (r * 6 + mid / 960 * 6) - 0.5
        hl = f'style="opacity:0;animation:hl {T}s linear infinite;animation-delay:{delay:.2f}s"'
        s.add(f'<path d="M{mid} {ry + 10}V{ry + 28}" stroke="{C["line"]}" stroke-width="1.5"/>',
              f'<circle cx="{mid}" cy="{ry + 10}" r="4" fill="{C["ink"]}" stroke="{C["line"]}" stroke-width="1.5"/>',
              f'<circle cx="{mid}" cy="{ry + 10}" r="10" fill="{J}" fill-opacity=".5" filter="url(#gl)" {hl}/>',
              f'<path d="{cham(x + 1, ry + 29, 302, 130, 12)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.4"/>',
              f'<path d="{cham(x + 1, ry + 29, 302, 130, 12)}" fill="{J}" fill-opacity=".07" stroke="{J}" stroke-width="1.4" filter="url(#gl)" {hl}/>',
              s.t(x + 22, ry + 63, title, "d", 7, 14, C["paper"]))
        for k, ln in enumerate(wrap(body, "m", 4, 12, 262)):
            s.add(s.t(x + 22, ry + 89 + k * 19, ln, "m", 4, 12, C["soft"]))
    return s.render()


# ───────────────────────────── linux & security ─────────────────────────────
def systems():
    s = Svg("systems", 960, 220, "Linux and cybersecurity learning areas",
            "A list of four learning areas beside an animated diagram: a Linux host sends a packet through a network to a target inside a dashed "
            "boundary labelled authorized lab, and a reply returns.")
    J = C["jade"]
    s.css.append(
        "@keyframes fwd{0%{transform:translateX(0);opacity:0}3%{opacity:1}36%{transform:translateX(168px);opacity:1}40%{transform:translateX(168px);opacity:0}100%{transform:translateX(168px);opacity:0}}"
        "@keyframes rev{0%,50%{transform:translateX(0);opacity:0}53%{opacity:1}86%{transform:translateX(-168px);opacity:1}90%{transform:translateX(-168px);opacity:0}100%{transform:translateX(-168px);opacity:0}}")
    s.add(f'<path d="{cham(1, 1, 958, 218, 16)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.5"/>',
          f'<path d="M604 24V196" stroke="{C["line"]}" stroke-opacity=".7"/>')
    for i, line in enumerate(SYSTEMS):
        y = 56 + i * 44
        s.add(f'<rect x="28" y="{y - 9}" width="8" height="8" fill="{J}"/>', s.t(52, y, line, "m", 4, 12, C["paper"]),
              *([f'<path d="M28 {y + 20}H572" stroke="{C["line"]}" stroke-opacity=".5"/>'] if i < len(SYSTEMS) - 1 else []))
    ay, ax, bx, cx = 100, 664, 774, 886
    for k, nx_ in enumerate((ax, cx)):
        s.add(f'<path d="{cham(nx_ - 22, ay - 22, 44, 44, 8)}" fill="none" stroke="{J}" stroke-width="8" style="opacity:.2;animation:pls 3s ease-in-out infinite;animation-delay:-{k * 1.5}s"/>')
    s.add(f'<rect x="828" y="44" width="116" height="124" fill="{J}" fill-opacity=".04" stroke="{J}" stroke-opacity=".6" stroke-dasharray="5 5" style="animation:march 1.4s linear infinite"/>',
          s.t(886, 64, "authorized lab", "m", 4, 10.5, C["mist"], "middle"),
          f'<path d="M{ax + 24} {ay}H{bx - 24}M{bx + 24} {ay}H{cx - 24}" stroke="{C["line"]}" stroke-width="1.6"/>',
          f'<path d="{cham(ax - 22, ay - 22, 44, 44, 8)}" fill="{C["raised"]}" stroke="{J}"/>', s.t(ax, ay + 5, ">_", "m", 6, 14, J, "middle"),
          f'<polygon points="{bx - 24},{ay} {bx - 12},{ay - 21} {bx + 12},{ay - 21} {bx + 24},{ay} {bx + 12},{ay + 21} {bx - 12},{ay + 21}" fill="{C["raised"]}" stroke="{C["paper"]}" stroke-opacity=".6"/>',
          f'<circle cx="{bx}" cy="{ay}" r="5" fill="none" stroke="{C["paper"]}" stroke-opacity=".6"/>',
          f'<path d="{cham(cx - 22, ay - 22, 44, 44, 8)}" fill="{C["raised"]}" stroke="{J}"/>',
          f'<circle cx="{cx}" cy="{ay}" r="9" fill="none" stroke="{J}" stroke-width="1.6"/><circle cx="{cx}" cy="{ay}" r="2.6" fill="{J}"/>',
          s.t(ax, 148, "Linux host", "m", 4, 10.5, C["mist"], "middle"), s.t(bx, 148, "network", "m", 4, 10.5, C["mist"], "middle"),
          s.t(cx, 148, "lab target", "m", 4, 10.5, C["mist"], "middle"),
          f'<circle cx="{ax + 30}" cy="{ay}" r="4" fill="{J}" filter="url(#gl)" style="opacity:0;animation:fwd 6s linear infinite"/>',
          f'<circle cx="{cx - 30}" cy="{ay}" r="4" fill="{C["lamp"]}" filter="url(#gl)" style="opacity:0;animation:rev 6s linear infinite"/>')
    return s.render()


# ───────────────────────────── workflow loop ────────────────────────────────
def workflow():
    s = Svg("workflow", 960, 340, "How Al Marzan works",
            "A six-step loop: Learn, Build, Experiment, Debug, Understand, Improve. A light travels around it. Beside it: Building with the web. "
            "Exploring AI. Learning every day.")
    T, J = 12, C["jade"]
    cx, cy, r = 252, 172, 100
    circ = 2 * math.pi * r
    seg = 22
    head = 4 * seg / circ * 360
    s.css.append("@keyframes orb{to{transform:rotate(360deg)}}"
                 "@keyframes show{0%{opacity:0}1.5%{opacity:1}14%{opacity:1}16.5%{opacity:0}100%{opacity:0}}"
                 "@keyframes nd{0%{opacity:0}3%{opacity:1}14%{opacity:1}24%{opacity:0}100%{opacity:0}}"
                 f"@keyframes lb{{0%{{fill:{C['paper']}}}3%{{fill:{J}}}16%{{fill:{J}}}26%{{fill:{C['paper']}}}100%{{fill:{C['paper']}}}}}")
    s.add(f'<path d="{cham(1, 1, 958, 338, 18)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.5"/>',
          f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{J}" stroke-opacity=".1" stroke-width="12"/>',
          f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["line"]}" stroke-width="1.6"/>',
          f'<circle cx="{cx}" cy="{cy}" r="70" fill="none" stroke="{C["line"]}" stroke-opacity=".5" stroke-dasharray="2 6"/>')
    tail = "".join(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{J}" stroke-width="3.2" stroke-opacity="{op}" '
        f'stroke-dasharray="{seg} {circ - seg:.1f}" stroke-dashoffset="{-off}"/>'
        for off, op in zip([0, seg, 2 * seg, 3 * seg], [.12, .3, .55, .95]))
    hx, hy = cx + r * math.cos(math.radians(head)), cy + r * math.sin(math.radians(head))
    s.add(f'<g style="transform-origin:{cx}px {cy}px;animation:orb {T}s linear infinite">{tail}'
          f'<circle cx="{hx:.2f}" cy="{hy:.2f}" r="4.8" fill="{J}" filter="url(#gl)"/></g>')
    for k, name in enumerate(LOOP):
        ang = (-90 + 60 * k) % 360
        nx, ny = cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))
        t_pass = ((ang - head) % 360) / 360 * T
        d = f"animation-delay:{t_pass - 0.3:.2f}s"
        anchor, lx, ly = {0: ("middle", nx, ny - 24), 3: ("middle", nx, ny + 38)}.get(
            k, ("start", nx + 24, ny + 5) if k in (1, 2) else ("end", nx - 24, ny + 5))
        s.add(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="13" fill="{C["deep"]}" stroke="{C["line"]}" stroke-width="1.6"/>',
              f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="16" fill="none" stroke="{J}" stroke-width="2" filter="url(#gl)" style="opacity:0;animation:nd {T}s linear infinite;{d}"/>',
              s.t(nx, ny + 4, str(k + 1), "m", 6, 11, C["paper"], "middle"),
              s.t(lx, ly, name, "d", 7, 14, C["paper"], anchor, f'style="animation:lb {T}s linear infinite;{d}"'),
              s.t(cx, cy + 9, name, "d", 8, 20, J, "middle", f'filter="url(#gl)" style="opacity:0;animation:show {T}s linear infinite;animation-delay:{t_pass - 0.15:.2f}s"'))
    x0 = 560
    size = min(fit(l, "d", 8, 380, 26) for l in STATEMENT)
    s.add(f'<rect x="{x0 - 27}" y="92" width="14" height="160" fill="{J}" style="opacity:.2;animation:pls 3.6s ease-in-out infinite"/>',
          f'<rect x="{x0 - 22}" y="96" width="4" height="152" fill="{J}"/>')
    for i, line in enumerate(STATEMENT):
        s.add(s.t(x0, 140 + i * 50, line, "d", 8, size, C["paper"]))
    return s.render()



# ───────────────────────────── generated stats cards ────────────────────────
import json  # noqa: E402

DATA = HERE.parent / "data" / "stats.json"
LANG_COLORS = [C["jade"], C["water"], C["lamp"], C["paper"], C["slate"], C["mist"]]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def nf(n):
    return f"{int(n):,}"


def stats_card(d):
    s = Svg("stats", 468, 236, "GitHub statistics",
            f"Contributions in the last 12 months: {nf(d['contributions'])}. Public repositories: {d['repos']}. "
            f"Stars earned: {d['stars']}. Followers: {d['followers']}. Longest streak: {d['streak_longest']} days.")
    J = C["jade"]
    ex, ey, er = 78, 128, 48
    circ, seg = 2 * math.pi * er, 16
    head = 4 * seg / circ * 360
    s.css.append("@keyframes orb{to{transform:rotate(360deg)}}@keyframes sw{from{transform:translateX(-50px)}to{transform:translateX(170px)}}")
    s.defs.append(f'<linearGradient id="g"><stop offset="0" stop-color="{J}" stop-opacity="0"/><stop offset=".5" stop-color="{J}"/>'
                  f'<stop offset="1" stop-color="{J}" stop-opacity="0"/></linearGradient>')
    s.add(f'<path d="{cham(1, 1, 466, 234, 14)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.4"/>',
          s.t(22, 34, "GitHub statistics", "d", 7, 14, C["paper"]), s.t(446, 34, "last 12 months", "m", 4, 10.5, C["mist"], "end"))
    tail = "".join(f'<circle cx="{ex}" cy="{ey}" r="{er}" fill="none" stroke="{J}" stroke-width="3.4" stroke-opacity="{op}" '
                   f'stroke-dasharray="{seg} {circ - seg:.1f}" stroke-dashoffset="{-off}"/>'
                   for off, op in zip([0, seg, 2 * seg, 3 * seg], [.12, .3, .55, .95]))
    hx, hy = ex + er * math.cos(math.radians(head)), ey + er * math.sin(math.radians(head))
    val = nf(d["contributions"])
    size = fit(val, "d", 8, 70, 22)
    s.add(f'<circle cx="{ex}" cy="{ey}" r="{er}" fill="none" stroke="{J}" stroke-opacity=".12" stroke-width="10" style="animation:pls3 4s ease-in-out infinite"/>',
          f'<circle cx="{ex}" cy="{ey}" r="{er}" fill="none" stroke="{C["line"]}" stroke-width="1.6"/>',
          f'<circle cx="{ex}" cy="{ey}" r="37" fill="none" stroke="{C["line"]}" stroke-opacity=".6" stroke-dasharray="2 6"/>',
          f'<g style="transform-origin:{ex}px {ey}px;animation:orb 9s linear infinite">{tail}<circle cx="{hx:.2f}" cy="{hy:.2f}" r="4.4" fill="{J}" filter="url(#gl)"/></g>',
          s.t(ex, ey + size * 0.34, val, "d", 8, size, J, "middle", 'filter="url(#bl6)" style="opacity:.35"'),
          s.t(ex, ey + size * 0.34, val, "d", 8, size, C["paper"], "middle"),
          s.t(ex, ey + 26, "contributions", "m", 4, 9.5, C["mist"], "middle"))
    tiles = [("Repositories", nf(d["repos"])), ("Stars earned", nf(d["stars"])), ("Followers", nf(d["followers"])),
             ("Longest streak", f"{d['streak_longest']} days")]
    tw_, th_ = 146, 62
    for i, (label, value) in enumerate(tiles):
        x, y = 146 + (i % 2) * (tw_ + 10), 56 + (i // 2) * (th_ + 10)
        s.defs.append(f'<clipPath id="tc{i}"><rect x="{x}" y="{y}" width="{tw_}" height="{th_}" rx="4"/></clipPath>')
        vs = fit(value, "d", 8, tw_ - 28, 20)
        s.add(f'<rect x="{x}" y="{y}" width="{tw_}" height="{th_}" rx="4" fill="{C["deep"]}" stroke="{C["line"]}"/>',
              f'<g clip-path="url(#tc{i})"><rect x="{x - 2}" y="{y}" width="8" height="{th_}" fill="{J}" style="opacity:.2;animation:pls 3.4s ease-in-out infinite;animation-delay:-{i * .8:.1f}s"/>'
              f'<rect x="{x}" y="{y}" width="3" height="{th_}" fill="{J}"/>'
              f'<rect x="{x}" y="{y + th_ - 6}" width="50" height="6" fill="url(#g)" opacity=".3" style="animation:sw 5s linear infinite;animation-delay:-{i * 1.1:.1f}s"/>'
              f'<rect x="{x}" y="{y + th_ - 2}" width="50" height="2" fill="url(#g)" style="animation:sw 5s linear infinite;animation-delay:-{i * 1.1:.1f}s"/></g>',
              s.t(x + 16, y + 30, value, "d", 8, vs, C["paper"]), s.t(x + 16, y + 49, label, "m", 4, 10.5, C["mist"]))
    s.add(s.t(22, 224, f"Updated {d['updated']}", "m", 4, 10, C["mist"]))
    return s.render()


def langs_card(d):
    langs = sorted(d["langs"], key=lambda x: -x["weight"])
    rows = [(x["name"], x["weight"]) for x in langs[:5]]
    rest = sum(x["weight"] for x in langs[5:])
    if rest:
        rows.append(("Other", rest))
    total = sum(w for _, w in rows) or 1
    desc = "Top languages: " + ", ".join(f"{n} {w / total * 100:.0f}%" for n, w in rows) if rows else "No language data yet."
    s = Svg("langs", 468, 236, "Top languages", desc)
    J = C["jade"]
    s.css.append("@keyframes shn{from{transform:translateX(-70px)}to{transform:translateX(500px)}}")
    s.defs += [f'<clipPath id="bc"><rect x="22" y="56" width="424" height="12" rx="3"/></clipPath>',
               '<linearGradient id="sh"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".6"/>'
               '<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>']
    s.add(f'<path d="{cham(1, 1, 466, 234, 14)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.4"/>',
          s.t(22, 34, "Top languages", "d", 7, 14, C["paper"]))
    if not rows:
        s.add(s.t(22, 120, "No language data yet.", "m", 4, 12, C["mist"]))
        return s.render()
    gap, W = 2, 424
    usable = W - gap * (len(rows) - 1)
    x, segs, mx = 22, "", max(w for _, w in rows)
    for k, (name, w) in enumerate(rows):
        sw_ = usable * w / total
        segs += f'<rect x="{x:.1f}" y="56" width="{max(sw_, 2):.1f}" height="12" rx="2" fill="{LANG_COLORS[k]}"/>'
        x += sw_ + gap
    s.add(f'<g filter="url(#bl6)" opacity=".5">{segs}</g>', segs,
          f'<g clip-path="url(#bc)"><rect x="22" y="56" width="70" height="12" fill="url(#sh)" style="animation:shn 4.5s linear infinite"/></g>')
    for k, (name, w) in enumerate(rows):
        lx, ly = 22 + (k % 2) * 214, 104 + (k // 2) * 36
        pct = w / total * 100
        label = f"{pct:.0f}%" if pct >= 1 else "<1%"
        s.add(f'<rect x="{lx}" y="{ly - 9}" width="9" height="9" rx="2" fill="{LANG_COLORS[k]}"/>',
              s.t(lx + 18, ly, name, "m", 6, 12, C["paper"]), s.t(lx + 194, ly, label, "m", 4, 12, C["mist"], "end"),
              f'<rect x="{lx + 18}" y="{ly + 8}" width="176" height="3" rx="1.5" fill="{C["line"]}"/>',
              f'<rect x="{lx + 18}" y="{ly + 8}" width="{max(176 * w / mx, 3):.1f}" height="3" rx="1.5" fill="{LANG_COLORS[k]}"/>')
    basis = ("Share of repositories by primary language" if d.get("langs_basis") == "repositories"
             else "Share of code in public repositories, by size")
    s.add(s.t(22, 224, basis, "m", 4, 10, C["mist"]))
    return s.render()


def activity_card(d):
    weeks = d["weekly"]
    n = len(weeks)
    vals = [v for _, v in weeks]
    mx = max(vals) or 1
    s = Svg("activity", 960, 214, "Contribution activity",
            f"Weekly contributions over the last 12 months. Peak week: {nf(mx)}. Current streak: {d['streak_current']} days. "
            f"Longest streak: {d['streak_longest']} days.")
    J = C["jade"]
    s.css.append("@keyframes bsw{0%{opacity:0}2%{opacity:1}7%{opacity:0}100%{opacity:0}}"
                 "@keyframes ping{0%{transform:scale(1);opacity:.9}100%{transform:scale(3.4);opacity:0}}")
    s.add(f'<path d="{cham(1, 1, 958, 212, 16)}" fill="{C["panel"]}" stroke="{C["line"]}" stroke-width="1.5"/>',
          s.t(24, 38, "Contribution activity", "d", 7, 15, C["paper"]),
          s.t(746, 38, str(d["streak_current"]), "d", 8, 22, J, "end", 'filter="url(#bl6)" style="opacity:.45"'),
          s.t(746, 38, str(d["streak_current"]), "d", 8, 22, J, "end"),
          s.t(746, 57, "current streak, days", "m", 4, 10.5, C["mist"], "end"),
          s.t(936, 38, str(d["streak_longest"]), "d", 8, 22, C["paper"], "end"),
          s.t(936, 57, "longest streak, days", "m", 4, 10.5, C["mist"], "end"))
    left, W, base, maxh = 24, 912, 180, 94
    slot = W / n
    bw = slot * 0.64
    for f in (1, 2 / 3, 1 / 3):
        s.add(f'<path d="M{left} {base - maxh * f:.1f}H{left + W}" stroke="{C["line"]}" stroke-opacity=".5" stroke-dasharray="2 6"/>')
    s.add(f'<path d="M{left} {base + 1}H{left + W}" stroke="{C["line"]}" stroke-width="1.5"/>')
    bars, over, peak = "", "", None
    for i, (date, v) in enumerate(weeks):
        h = max(maxh * v / mx, 2)
        bx, by = left + i * slot + (slot - bw) / 2, base - h
        op = .3 + .55 * v / mx if v else 1
        fill = J if v else C["line"]
        bars += f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="1.5" fill="{fill}" fill-opacity="{op:.2f}"/>'
        if v:
            over += (f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{h:.1f}" rx="1.5" fill="{J}" '
                     f'style="opacity:0;animation:bsw 8s linear infinite;animation-delay:{i * 0.1:.2f}s"/>')
        if v == mx and peak is None:
            peak = (bx + bw / 2, by)
    s.add(bars, f'<g filter="url(#gl)">{over}</g>')
    if peak:
        s.add(s.t(peak[0], peak[1] - 7, nf(mx), "m", 6, 10, C["paper"], "middle"))
    lx, ly = left + (n - 1) * slot + slot / 2, base - max(maxh * vals[-1] / mx, 2) - 9
    s.add(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.2" fill="{C["sun"]}"/>',
          f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.2" fill="none" stroke="{C["sun"]}" style="transform-box:fill-box;transform-origin:center;animation:ping 2.4s ease-out infinite"/>')
    prev = None
    for i, (date, _) in enumerate(weeks):
        m = int(date[5:7])
        if m != prev:
            s.add(s.t(left + i * slot, 200, MONTHS[m - 1], "m", 4, 10, C["mist"]))
        prev = m
    return s.render()


def build_stats():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    return {"stats": stats_card(d), "langs": langs_card(d), "activity": activity_card(d)}


# ───────────────────────────── main ─────────────────────────────────────────
def main():
    ASSETS.mkdir(exist_ok=True)
    sizes = {"hero": hero(), "bio": bio(), "build": build(), "roadmap": roadmap(), "stack": stack(), "ai": ai(),
             "systems": systems(), "workflow": workflow(), "divider": divider()}
    for i, (slug, title) in enumerate(SECTIONS):
        sizes[f"h-{slug}"] = header(slug, title, i)
    for i, (slug, label, value) in enumerate(LINKS):
        sizes[f"link-{slug}"] = link_chip(slug, label, value, i)
    if DATA.exists():
        sizes.update(build_stats())
    for k, v in sizes.items():
        print(f"{k:16s}{v / 1024:7.1f} KB")
    print(f"{'total':16s}{sum(sizes.values()) / 1024:7.1f} KB  ({len(sizes)} files)")


if __name__ == "__main__":
    main()
