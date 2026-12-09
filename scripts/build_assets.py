#!/usr/bin/env python3
"""
Builds every SVG in ../assets from the data block below (and data/stats.json for the three stat cards).

    pip install fonttools brotli
    python scripts/build_assets.py

GitHub renders README images through <img>, so SVGs cannot load fonts, scripts or anything external.
This script embeds a per-file *subset* of three open-license fonts as base64 and measures real glyph
widths so layouts are exact. All motion is plain CSS. By default it plays on every device, including PCs
whose OS has "animation effects" switched off (see RESPECT_REDUCED_MOTION below).
Edit the data, re-run, commit.
"""
from __future__ import annotations

import base64
import io
import json
import math
import pathlib

from fontTools import subset
from fontTools.ttLib import TTFont

HERE = pathlib.Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
FONTS = HERE / "fonts"
DATA = HERE.parent / "data" / "stats.json"

# ───────────────────────────── profile data ─────────────────────────────────
NAME = "Al Marzan"
LINKS = [  # slug, label, value
    ("portfolio", "Portfolio", "almarzan.netlify.app"),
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
ABOUT = ("Al Marzan is a developer focused on building end-to-end web applications, working across frontend "
         "and backend technologies, databases, and exploring practical applications of artificial intelligence.")
ABOUT_HIGHLIGHT = "end-to-end web applications"
DIRECTION = "Become a Software Engineer focused on Full-Stack Architecture and Applied AI."
BUILD = [  # title, body
    ("Full-stack web development",
     "Building end-to-end applications with TypeScript, React, Next.js, Node.js, and SQL/NoSQL databases."),
    ("AI engineering",
     "Exploring LLMs, retrieval-augmented generation (RAG), tool-using agents, Model Context Protocol (MCP), "
     "and local models through Ollama."),
    ("Systems and security",
     "Learning Linux, Kali Linux, networking, and ethical hacking in authorized lab environments."),
    ("Engineering philosophy",
     "Understand fundamentals first, build practical software, experiment, debug, and improve continuously."),
]
ROADMAP = [  # track, scope, stage label, stage key
    ("Web Core", "HTML, CSS, JavaScript, React", "Foundation", "foundation"),
    ("Full Stack", "Next.js, TypeScript, Node.js, SQL/NoSQL", "Active focus", "active"),
    ("AI Engineering", "Generative AI, RAG, Agents, MCP", "Learning", "learning"),
    ("Linux & Security", "Linux, Kali Linux, Networking", "Exploring", "exploring"),
]
STACK = [  # title, chips
    ("Frontend", ["HTML", "CSS", "JavaScript", "TypeScript", "React", "Next.js", "Tailwind CSS"]),
    ("Backend and databases", ["Node.js", "Python", "PostgreSQL", "MongoDB"]),
    ("Systems and platforms", ["Linux", "Kali Linux", "Windows"]),
    ("Developer tools", ["Git", "GitHub", "Visual Studio Code", "Vercel"]),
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
STATEMENT = [["Building with", "the web."], ["Exploring AI."], ["Learning", "every day."]]  # deliberate line breaks
SECTIONS = [("about", "About"), ("build", "What I build"), ("roadmap", "Roadmap"), ("stack", "Stack"),
            ("ai", "AI engineering"), ("systems", "Linux and security"), ("loop", "How I work"),
            ("links", "Elsewhere"), ("activity", "GitHub activity")]

# ───────────────────────────── design tokens (palette supplied by the client) ─
C = dict(
    black="#000000",
    navy="#14213d", navy_deep="#0c1425", navy_dark="#101b31", line="#29447e", blue="#3e67bf", soft="#7e99d5", pale="#beccea",
    orange="#fca311", orange_dk="#d68502", orange_lt="#fdb541", orange_pl="#fec871",
    paper="#e5e5e5", paper_hi="#f5f5f5", paper_lo="#b8b8b8", grey="#8a8a8a", white="#ffffff",
)

# ───────────────────────────── font handling ────────────────────────────────
FONT_FILES = {
    ("d", 7): "barlow-condensed-latin-700-normal.woff2", ("d", 8): "barlow-condensed-latin-800-normal.woff2",
    ("b", 4): "barlow-latin-400-normal.woff2", ("b", 6): "barlow-latin-600-normal.woff2",
    ("m", 4): "overpass-mono-latin-400-normal.woff2", ("m", 6): "overpass-mono-latin-600-normal.woff2",
}
FAMILY = {"d": "Barlow Condensed", "b": "Barlow", "m": "Overpass Mono"}
_fonts: dict = {}


def _font(fam, wt):
    if (fam, wt) not in _fonts:
        f = TTFont(FONTS / FONT_FILES[(fam, wt)])
        _fonts[(fam, wt)] = (f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm)
    return _fonts[(fam, wt)]


def adv(ch, fam, wt):
    cmap, hmtx, upm = _font(fam, wt)
    g = cmap.get(ord(ch))
    return hmtx[g][0] / upm if g else 0.55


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
    opts.flavor, opts.layout_features, opts.hinting, opts.notdef_outline, opts.name_IDs = "woff2", [], False, True, [1, 2]
    font = subset.load_font(str(FONTS / FONT_FILES[(fam, wt)]), opts)
    sub = subset.Subsetter(opts)
    sub.populate(text=chars + " ")
    sub.subset(font)
    buf = io.BytesIO()
    subset.save_font(font, buf, opts)
    return base64.b64encode(buf.getvalue()).decode()


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def nf(n):
    return f"{int(n):,}"


BASE_CSS = (
    ".d7,.d8{font-family:'Barlow Condensed','Arial Narrow',Impact,sans-serif}.d7{font-weight:700}.d8{font-weight:800}"
    ".b4,.b6{font-family:Barlow,'Helvetica Neue',Arial,sans-serif}.b4{font-weight:400}.b6{font-weight:600}"
    ".m4,.m6{font-family:'Overpass Mono',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}.m4{font-weight:400}.m6{font-weight:600}"
    "@keyframes blink{0%{opacity:1}50%{opacity:0}}.bl{animation:blink 1.1s steps(1,end) infinite}"
    "@keyframes ping{0%{transform:scale(1);opacity:.8}100%{transform:scale(3.2);opacity:0}}"
)
# Why this is False: a browser reports "prefers-reduced-motion: reduce" whenever the OS has animations turned off
# (Windows "Animation effects" off, battery saver, remote desktop, some Linux desktops). Phones almost never have it
# on. With the media query below included, every graphic froze on those PCs while still moving on phones.
# Set this to True to bring back the accessibility rule that stops all motion for people who ask for it.
RESPECT_REDUCED_MOTION = False
REDUCE = ("@media (prefers-reduced-motion:reduce){*{animation:none!important}"
          ".cv{transform:translateX(6000px)}.cg{display:none}.gt{opacity:1!important}.alt{display:none}}"
          if RESPECT_REDUCED_MOTION else "")


class Svg:
    def __init__(self, name, w, h, title, desc=""):
        self.name, self.w, self.h, self.title, self.desc = name, w, h, title, desc
        self.defs, self.css, self.body, self.used, self.n = [], [], [], {}, 0

    def uid(self, p="k"):
        self.n += 1
        return f"{p}{self.n}"

    def add(self, *parts):
        self.body.extend(parts)

    def bg(self, fill):
        self.add(f'<rect width="{self.w}" height="{self.h}" fill="{fill}"/>')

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
        return f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" text-anchor="{anchor}" xml:space="preserve" {extra}>{inner}</text>'

    def typed(self, x, y, segs, size, bg, T, t0, cps, erase=None, cursor_until=None, gate=None, alt=False, cursor=None, clip=None):
        """Typewriter line: text sits under a cover that steps right (and back, if erase=(start, dur))."""
        text = "".join(g[0] for g in segs)
        n = len(text)
        fam, wt = segs[0][1], segs[0][2]
        cw = adv("0", fam, wt) * size
        dur, steps = (n + 3) / cps, n + 3  # cover overshoots by 3 steps so wider fallback fonts stay visible
        wend, cover_w = round(steps * cw, 2), round((n + 6) * cw, 2)
        k, g, kc = self.uid("ty"), self.uid("cg"), self.uid("cu")
        P = lambda t: f"{t / T * 100:.3f}"
        a, b = t0, t0 + dur
        fr = (f"0%{{transform:translateX(0)}}{P(a)}%{{transform:translateX(0);animation-timing-function:steps({steps},end)}}"
              f"{P(b)}%{{transform:translateX({wend}px)}}")
        if erase:
            es, ed = erase
            fr += (f"{P(es)}%{{transform:translateX({wend}px);animation-timing-function:steps({steps},end)}}"
                   f"{P(es + ed)}%{{transform:translateX(0)}}100%{{transform:translateX(0)}}")
            cend = es + ed
        else:
            fr += f"100%{{transform:translateX({wend}px)}}"
            cend = cursor_until if cursor_until is not None else T
        self.css.append(f"@keyframes {k}{{{fr}}}")
        cend_x = round(n * cw, 2)  # the cursor tracks the end of the text, not the cover
        cf = (f"0%{{transform:translateX(0)}}{P(a)}%{{transform:translateX(0);animation-timing-function:steps({n},end)}}"
              f"{P(a + n / cps)}%{{transform:translateX({cend_x}px)}}")
        if erase:
            cf += (f"{P(erase[0] + 3 * erase[1] / steps)}%{{transform:translateX({cend_x}px);animation-timing-function:steps({n},end)}}"
                   f"{P(erase[0] + erase[1])}%{{transform:translateX(0)}}100%{{transform:translateX(0)}}")
        else:
            cf += f"100%{{transform:translateX({cend_x}px)}}"
        self.css.append(f"@keyframes {kc}{{{cf}}}")
        cur_kf = f"0%,{P(a - 0.02)}%{{opacity:0}}{P(a)}%,{P(min(cend, T))}%{{opacity:1}}"
        if cend < T:
            cur_kf += f"{P(cend + 0.02)}%,100%{{opacity:0}}"
        self.css.append(f"@keyframes {g}{{{cur_kf}}}")
        cover = (
            f'<g class="cv" style="animation:{k} {T}s linear infinite">'
            f'<rect x="{x:g}" y="{y - size * 0.95:g}" width="{cover_w}" height="{size * 1.45:g}" fill="{bg}"/></g>')
        cur = (f'<g class="cg" style="opacity:0;animation:{g} {T}s linear infinite"><g style="animation:{kc} {T}s linear infinite">'
               f'<rect class="bl" x="{x:g}" y="{y - size * 0.82:g}" width="{cw * 0.8:g}" height="{size * 1.02:g}" fill="{cursor or C["orange"]}"/></g></g>')
        body = self.rich(x, y, segs, size) + (f'<g clip-path="url(#{clip})">{cover}</g>' if clip else cover) + cur
        if gate:  # lines that share a position exist only during their own slot, so covers never stack
            gn = self.uid("gt")
            on, off = gate
            self.css.append(f"@keyframes {gn}{{0%,{P(on - 0.05)}%{{opacity:0}}{P(on)}%,{P(off)}%{{opacity:1}}"
                            f"{P(off + 0.05)}%,100%{{opacity:0}}}}")
            body = f'<g class="gt{" alt" if alt else ""}" style="opacity:0;animation:{gn} {T}s linear infinite">{body}</g>'
        self.add(body)

    def render(self):
        faces = []
        for (fam, wt), chars in sorted(self.used.items()):
            faces.append(f"@font-face{{font-family:'{FAMILY[fam]}';font-weight:{wt * 100};"
                         f"src:url(data:font/woff2;base64,{subset_b64(fam, wt, ''.join(sorted(chars)))}) format('woff2')}}")
        style = "".join(faces) + BASE_CSS + "".join(self.css) + REDUCE
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
               f'role="img" aria-labelledby="t d"><title id="t">{esc(self.title)}</title><desc id="d">{esc(self.desc)}</desc>'
               f'<style>{style}</style><defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>')
        (ASSETS / f"{self.name}.svg").write_text(svg, encoding="utf-8")
        return len(svg)


# ───────────────────────────── hero ─────────────────────────────────────────
def hero():
    s = Svg("hero", 960, 340, f"{NAME}, Full Stack Developer learning AI engineering",
            "Banner. A large orange sun with two thin orbits sits on the right. On the left: the name, two role lines, a typed "
            "line cycling through three focus areas, and a status row.")
    s.bg(C["navy"])
    cx, cy = 810, 172
    ori = f"transform-origin:{cx}px {cy}px"
    s.css.append("@keyframes spin{to{transform:rotate(360deg)}}@keyframes spinr{to{transform:rotate(-360deg)}}")
    s.defs += [f'<clipPath id="dc"><circle cx="{cx}" cy="{cy}" r="120"/></clipPath>',
               '<clipPath id="rd"><rect x="50" y="246" width="620" height="44"/></clipPath>']
    s.add(f'<circle cx="{cx}" cy="{cy}" r="206" fill="none" stroke="{C["line"]}" stroke-width="1.6" stroke-dasharray="2 8"/>',
          f'<circle cx="{cx}" cy="{cy}" r="160" fill="none" stroke="{C["soft"]}" stroke-opacity=".4" stroke-width="1.2"/>',
          f'<circle cx="{cx}" cy="{cy}" r="120" fill="{C["orange_dk"]}"/>',
          f'<circle cx="{cx - 16}" cy="{cy - 14}" r="120" fill="{C["orange"]}" clip-path="url(#dc)"/>',
          f'<g style="{ori};animation:spin 44s linear infinite"><circle cx="{cx + 160}" cy="{cy}" r="7" fill="{C["white"]}"/></g>',
          f'<g style="{ori};animation:spinr 80s linear infinite"><circle cx="{cx - 206}" cy="{cy}" r="4.5" fill="{C["orange_pl"]}"/></g>')
    size = fit(NAME, "d", 8, 560, 140)
    s.add(s.t(46, 150, NAME, "d", 8, size, C["white"]),
          s.t(50, 196, "Full Stack Developer", "b", 6, 26, C["paper"]),
          s.t(50, 230, "Learning AI Engineering", "b", 4, 26, C["orange"]),
          f'<rect x="50" y="252" width="4" height="30" fill="{C["orange"]}"/>')
    T, slot = 6 * len(HERO_ROLES), 6
    for i, role in enumerate(HERO_ROLES):
        s.typed(68, 274, [(role, "m", 4, C["white"])], 17, C["navy"], T, 0.5 + slot * i, 22,
                erase=(slot * i + 4.6, 0.9), gate=(slot * i + 0.3, slot * i + 5.6), alt=i > 0, clip="rd")
    seg1, seg2 = "Active focus   ", "Next.js, TypeScript, Node.js"
    s.add(f'<rect x="50" y="312" width="9" height="9" fill="{C["orange"]}"/>', s.t(68, 321, "Bangladesh", "b", 6, 16, C["paper"]),
          f'<circle cx="212" cy="316.5" r="4.5" fill="{C["orange"]}"/>'
          f'<circle cx="212" cy="316.5" r="4.5" fill="none" stroke="{C["orange"]}" style="transform-box:fill-box;transform-origin:center;animation:ping 2.4s ease-out infinite"/>',
          s.rich(228, 321, [(seg1, "b", 6, C["paper"]), (seg2, "b", 4, C["soft"])], 16))
    assert 228 + tw(seg1, "b", 6, 16) + tw(seg2, "b", 4, 16) < 690
    return s.render()


# ───────────────────────────── section header / divider / chips ─────────────
def header(slug, title, i):
    s = Svg(f"h-{slug}", 960, 72, title)
    s.bg(C["navy"])
    x0 = 70 + tw(title, "d", 8, 40) + 26
    L = 912 - x0
    s.css.append(f"@keyframes tr{{from{{stroke-dashoffset:60}}to{{stroke-dashoffset:-{L:.0f}}}}}")
    s.add(f'<rect x="48" y="20" width="8" height="34" fill="{C["orange"]}"/>', s.t(70, 52, title, "d", 8, 40, C["white"]),
          f'<path d="M{x0:.0f} 40H912" stroke="{C["line"]}" stroke-width="1.5"/>',
          f'<path d="M{x0:.0f} 40H912" stroke="{C["orange"]}" stroke-width="3" stroke-dasharray="60 {L + 60:.0f}" '
          f'style="animation:tr 7s linear infinite;animation-delay:-{(i * 1.9) % 7:.1f}s"/>')
    return s.render()


def divider():
    s = Svg("divider", 960, 20, "Section divider")
    s.css.append("@keyframes dv{from{transform:translateX(-120px)}to{transform:translateX(1000px)}}")
    s.add(f'<path d="M0 10H960" stroke="{C["line"]}" stroke-width="1.5"/>',
          f'<rect x="0" y="8.5" width="120" height="3" fill="{C["orange"]}" style="animation:dv 10s linear infinite"/>')
    return s.render()


def link_chip(slug, label, value, i):
    primary = slug == "portfolio"
    w = int(max(tw(label, "b", 6, 12), tw(value, "m", 6, 15)) + 50)
    h = 58
    bgc, fg, sub, bar = (C["orange"], C["navy"], C["navy"], C["navy"]) if primary else (C["navy"], C["white"], C["soft"], C["orange"])
    s = Svg(f"link-{slug}", w, h, f"{label}: {value}")
    s.css.append(f"@keyframes lt{{from{{transform:translateX(-80px)}}to{{transform:translateX({w}px)}}}}")
    s.defs.append(f'<clipPath id="c"><rect width="{w}" height="{h}"/></clipPath>')
    s.add(f'<rect width="{w}" height="{h}" fill="{bgc}"/>',
          *([] if primary else [f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" fill="none" stroke="{C["line"]}" stroke-width="1.5"/>']),
          f'<g clip-path="url(#c)"><rect width="5" height="{h}" fill="{bar}"/>'
          f'<rect y="{h - 3}" width="80" height="3" fill="{bar}" style="animation:lt 5s linear infinite;animation-delay:-{i * 1.3:.1f}s"/></g>',
          s.t(24, 23, label, "b", 6, 12, sub), s.t(24, 44, value, "m", 6, 15, fg))
    return s.render()


# ───────────────────────────── about ────────────────────────────────────────
def about():
    size, lh, left, maxw = 34, 44, 48, 590
    words = ABOUT.split()
    hw = ABOUT_HIGHLIGHT.split()
    strip = lambda w: w.strip(",.")
    flags = [False] * len(words)
    for i in range(len(words) - len(hw) + 1):
        if [strip(w) for w in words[i:i + len(hw)]] == hw:
            for j in range(len(hw)):
                flags[i + j] = True
    lines, cur = [], []
    for w, f in zip(words, flags):
        trial = " ".join(x for x, _ in cur + [(w, f)])
        if tw(trial, "d", 7, size) <= maxw or not cur:
            cur.append((w, f))
        else:
            lines.append(cur)
            cur = [(w, f)]
    lines.append(cur)
    top = 70
    fx, fw = 706, 206
    right = []  # (label, value lines)
    y = top
    facts = [("Direction", wrap(DIRECTION, "b", 4, 19, fw)), ("Based in", ["Bangladesh"])]
    H = max(top + lh * (len(lines) - 1) + 56, top + sum(30 + 26 * len(v) + 22 for _, v in facts) + 20)
    s = Svg("about", 960, int(H), "About Al Marzan", ABOUT + " " + DIRECTION)
    s.bg(C["paper"])
    s.css.append("@keyframes hlg{0%,8%{transform:scaleX(0);opacity:1}26%{transform:scaleX(1);opacity:1}88%{transform:scaleX(1);opacity:1}"
                 "95%{transform:scaleX(1);opacity:0}100%{transform:scaleX(0);opacity:0}}")
    for i, ln in enumerate(lines):
        by = top + i * lh
        j = 0
        while j < len(ln):
            if ln[j][1]:
                k = j
                while k + 1 < len(ln) and ln[k + 1][1]:
                    k += 1
                pre = " ".join(x for x, _ in ln[:j]) + (" " if j else "")
                run = " ".join(x for x, _ in ln[j:k + 1])
                x0 = left + tw(pre, "d", 7, size)
                s.add(f'<rect x="{x0 - 6:.1f}" y="{by - 30}" width="{tw(run.rstrip(",."), "d", 7, size) + 12:.1f}" height="40" fill="{C["orange"]}" '
                      f'style="transform-box:fill-box;transform-origin:left center;animation:hlg 10s ease-in-out infinite"/>')
                j = k + 1
            else:
                j += 1
    for i, ln in enumerate(lines):
        s.add(s.t(left, top + i * lh, " ".join(x for x, _ in ln), "d", 7, size, C["navy"]))
    s.add(f'<path d="M672 {top - 30}V{H - 40:.0f}" stroke="{C["paper_lo"]}" stroke-width="1.5"/>')
    y = top - 6
    for label, vals in facts:
        s.add(s.t(fx, y, label, "b", 6, 14, C["line"]))
        for k, v in enumerate(vals):
            s.add(s.t(fx, y + 28 + k * 26, v, "b", 4, 19, C["navy"]))
        y += 28 + 26 * len(vals) + 22
    return s.render()


# ───────────────────────────── what I build ─────────────────────────────────
def build():
    rh = 104
    s = Svg("build", 960, rh * len(BUILD) + 24, "What Al Marzan builds and explores",
            " ".join(f"{t}: {b}" for t, b in BUILD))
    s.bg(C["navy"])
    s.css.append("@keyframes act{0%,24%{opacity:1}25%,100%{opacity:0}}")
    for i, (title, body) in enumerate(BUILD):
        y0 = 12 + i * rh
        size = fit(title, "d", 8, 330, 34)
        lines = wrap(body, "b", 4, 17, 456)
        s.add(f'<path d="M48 {y0}H912" stroke="{C["line"]}" stroke-width="1.5"/>',
              f'<rect x="48" y="{y0 + 24}" width="6" height="{rh - 48}" fill="{C["line"]}"/>',
              f'<rect x="48" y="{y0 + 24}" width="6" height="{rh - 48}" fill="{C["orange"]}" style="opacity:0;animation:act 12s linear infinite;animation-delay:{i * 3}s"/>',
              s.t(74, y0 + rh / 2 + size * 0.34, title, "d", 8, size, C["white"]))
        for k, ln in enumerate(lines):
            s.add(s.t(456, y0 + rh / 2 + 6 - (len(lines) - 1) * 12 + k * 24, ln, "b", 4, 17, C["paper_lo"]))
    s.add(f'<path d="M48 {12 + len(BUILD) * rh}H912" stroke="{C["line"]}" stroke-width="1.5"/>')
    return s.render()


# ───────────────────────────── roadmap ──────────────────────────────────────
def roadmap():
    ys = [56, 122, 188, 254]
    s = Svg("roadmap", 960, 312, "Learning roadmap",
            "Web Core (HTML, CSS, JavaScript, React): Foundation. Full Stack (Next.js, TypeScript, Node.js, SQL/NoSQL): Active focus. "
            "AI Engineering (Generative AI, RAG, Agents, MCP): Learning. Linux and Security (Linux, Kali Linux, Networking): Exploring. "
            "Long-term direction: " + DIRECTION)
    s.bg(C["navy"])
    s.css.append("@keyframes flow{0%{transform:translateX(0);opacity:0}10%{opacity:1}90%{opacity:1}100%{transform:translateX(126px);opacity:0}}")
    look = {  # tag fill, tag text, tag stroke, dash, packet colour, seconds
        "active": (C["orange"], C["navy"], None, None, C["orange"], 2.4),
        "foundation": (C["blue"], C["white"], None, None, C["soft"], 4.8),
        "learning": (None, C["orange"], C["orange"], None, C["orange_pl"], 3.6),
        "exploring": (None, C["paper_lo"], C["grey"], "4 4", C["grey"], 6.5),
    }
    for (track, scope, stage, key), cy in zip(ROADMAP, ys):
        fill, tcol, stroke, dash, pk, secs = look[key]
        w = tw(stage, "b", 6, 14) + 32
        s.add(s.t(48, cy - 2, track, "d", 8, 30, C["white"]), s.t(48, cy + 22, scope, "b", 4, 16, C["paper_lo"]),
              f'<rect x="400" y="{cy - 15}" width="{w:.0f}" height="30" fill="{fill or "none"}" '
              + (f'stroke="{stroke}" stroke-width="1.5" ' if stroke else "") + (f'stroke-dasharray="{dash}" ' if dash else "")
              + "/>", s.t(416, cy + 5, stage, "b", 6, 14, tcol),
              f'<path d="M564 {cy}H700" stroke="{C["line"]}" stroke-width="2"/>', f'<rect x="696" y="{cy - 4}" width="8" height="8" fill="{pk}"/>')
        for d in ([0, secs / 2] if key == "active" else [0]):
            s.add(f'<rect x="570" y="{cy - 2}" width="14" height="4" fill="{pk}" style="opacity:0;animation:flow {secs}s linear infinite;'
                  f'animation-delay:{d + ys.index(cy) * .35:.2f}s"/>')
        if cy != ys[-1]:
            s.add(f'<path d="M48 {cy + 33}H520" stroke="{C["line"]}" stroke-opacity=".6"/>')
    s.add(f'<path d="M700 {ys[0]}V{ys[-1]}M700 {(ys[0] + ys[-1]) // 2}H740" stroke="{C["line"]}" stroke-width="2" fill="none"/>',
          f'<rect x="740" y="36" width="172" height="240" fill="{C["orange"]}"/>',
          s.t(758, 70, "Long-term direction", "b", 6, 14, C["navy"]),
          s.t(758, 122, "Software", "d", 8, 42, C["navy"]), s.t(758, 160, "Engineer", "d", 8, 42, C["navy"]))
    for k, ln in enumerate(wrap("Full-Stack Architecture and Applied AI", "b", 6, 17, 140)):
        s.add(s.t(758, 198 + k * 22, ln, "b", 6, 17, C["navy"]))
    return s.render()


# ───────────────────────────── stack ────────────────────────────────────────
def stack():
    gh = 140  # first grid row holds the two-line Frontend group; the second row needs less
    s = Svg("stack", 960, 24 + gh + 24 + 100 + 24, "Core technology stack",
            " ".join(f"{t}: {', '.join(c)}." for t, c in STACK))
    s.bg(C["navy"])
    s.css.append("@keyframes scan{0%{opacity:0}2%{opacity:1}9%{opacity:1}11%{opacity:0}100%{opacity:0}}")
    idx = 0
    for gi, (title, chips) in enumerate(STACK):
        gx, gy = 48 + (gi % 2) * 456, 24 + (gi // 2) * (gh + 24)
        s.add(s.t(gx, gy + 28, title, "d", 8, 28, C["white"]), f'<path d="M{gx} {gy + 42}H{gx + 408}" stroke="{C["line"]}" stroke-width="1.5"/>')
        cx_, cy_ = gx, gy + 58
        for chip in chips:
            w = tw(chip, "m", 4, 14) + 24
            if cx_ + w > gx + 408:
                cx_, cy_ = gx, cy_ + 42
            s.add(f'<rect x="{cx_:.1f}" y="{cy_}" width="{w:.1f}" height="34" fill="none" stroke="{C["line"]}" stroke-width="1.5"/>',
                  s.t(cx_ + 12, cy_ + 22, chip, "m", 4, 14, C["paper"]),
                  f'<g style="opacity:0;animation:scan 9s linear infinite;animation-delay:{idx * .42:.2f}s">'
                  f'<rect x="{cx_:.1f}" y="{cy_}" width="{w:.1f}" height="34" fill="{C["orange"]}"/>'
                  + s.t(cx_ + 12, cy_ + 22, chip, "m", 4, 14, C["navy"]) + "</g>")
            cx_ += w + 8
            idx += 1
    return s.render()


# ───────────────────────────── AI engineering ───────────────────────────────
def ai():
    s = Svg("ai", 960, 372, "AI engineering learning areas",
            " ".join(f"{t}: {b}" for t, b in AI))
    s.bg(C["navy"])
    T = 12
    s.css.append("@keyframes pk{0%{transform:translateX(0);opacity:0}1%{opacity:1}49%{transform:translateX(816px);opacity:1}"
                 "50%{transform:translateX(816px);opacity:0}100%{transform:translateX(0);opacity:0}}"
                 f"@keyframes ttl{{0%{{fill:{C['white']}}}4%{{fill:{C['orange']}}}16%{{fill:{C['orange']}}}24%{{fill:{C['white']}}}100%{{fill:{C['white']}}}}}")
    for r in (0, 1):
        ry = 28 + r * 176
        s.add(*[f'<path d="M{48 + c * 288} {ry}H{48 + c * 288 + 264}" stroke="{C["line"]}" stroke-width="2"/>' for c in range(3)],
              f'<rect x="48" y="{ry - 2}" width="48" height="4" fill="{C["orange"]}" style="opacity:0;animation:pk {T}s linear infinite;animation-delay:{r * 6}s"/>')
    for i, (title, body) in enumerate(AI):
        r, c = divmod(i, 3)
        x, ry = 48 + c * 288, 28 + r * 176
        delay = r * 6 + (c * 288 + 30) / 864 * 6 - 0.4
        s.add(s.t(x, ry + 42, title, "d", 8, 30, C["white"], extra=f'style="animation:ttl {T}s linear infinite;animation-delay:{delay:.2f}s"'))
        for k, ln in enumerate(wrap(body, "b", 4, 16, 264)):
            s.add(s.t(x, ry + 72 + k * 22, ln, "b", 4, 16, C["paper_lo"]))
    return s.render()


# ───────────────────────────── linux & security ─────────────────────────────
def systems():
    s = Svg("systems", 960, 282, "Linux and cybersecurity learning areas",
            "; ".join(SYSTEMS) + ". Diagram: a Linux host sends a packet through a network to a target inside a dashed boundary "
            "labelled authorized lab, and a reply returns.")
    s.bg(C["paper"])
    N, O = C["navy"], C["orange"]
    s.css.append("@keyframes fwd{0%{transform:translateX(0);opacity:0}3%{opacity:1}36%{transform:translateX(104px);opacity:1}40%{transform:translateX(104px);opacity:0}100%{transform:translateX(104px);opacity:0}}"
                 "@keyframes rev{0%,50%{transform:translateX(0);opacity:0}53%{opacity:1}86%{transform:translateX(-104px);opacity:1}90%{transform:translateX(-104px);opacity:0}100%{transform:translateX(-104px);opacity:0}}"
                 "@keyframes march{to{stroke-dashoffset:-22}}")
    for i, line in enumerate(SYSTEMS):
        y = 74 + i * 56
        s.add(f'<rect x="48" y="{y - 12}" width="11" height="11" fill="{O}"/>', s.t(76, y, line, "b", 6, 18, N),
              *([f'<path d="M48 {y + 24}H620" stroke="{C["paper_lo"]}"/>'] if i < len(SYSTEMS) - 1 else []))
    ay, ax, bx, cx = 124, 706, 786, 870
    s.add(f'<path d="M650 40V242" stroke="{C["paper_lo"]}" stroke-width="1.5"/>',
          f'<rect x="826" y="62" width="98" height="140" fill="{O}" fill-opacity=".14" stroke="{C["orange_dk"]}" stroke-width="2" stroke-dasharray="6 5" style="animation:march 1.4s linear infinite"/>',
          s.t(875, 84, "authorized lab", "b", 6, 13, N, "middle"),
          f'<path d="M{ax + 28} {ay}H{bx - 22}M{bx + 22} {ay}H{cx - 28}" stroke="{N}" stroke-width="2"/>',
          f'<rect x="{ax - 28}" y="{ay - 28}" width="56" height="56" fill="{C["paper_hi"]}" stroke="{N}" stroke-width="2"/>', s.t(ax, ay + 6, ">_", "m", 6, 19, N, "middle"),
          f'<circle cx="{bx}" cy="{ay}" r="22" fill="{C["paper_hi"]}" stroke="{N}" stroke-width="2"/><circle cx="{bx}" cy="{ay}" r="5" fill="{N}"/>',
          f'<rect x="{cx - 28}" y="{ay - 28}" width="56" height="56" fill="{C["paper_hi"]}" stroke="{N}" stroke-width="2"/>',
          f'<circle cx="{cx}" cy="{ay}" r="10" fill="none" stroke="{N}" stroke-width="2"/><circle cx="{cx}" cy="{ay}" r="3" fill="{N}"/>',
          s.t(ax, 182, "Linux host", "b", 4, 14, C["line"], "middle"), s.t(bx, 182, "network", "b", 4, 14, C["line"], "middle"),
          s.t(cx, 182, "lab target", "b", 4, 14, C["line"], "middle"),
          f'<rect x="{ax + 34}" y="{ay - 6}" width="12" height="12" fill="{O}" stroke="{N}" stroke-width="1.5" style="opacity:0;animation:fwd 6s linear infinite"/>',
          f'<rect x="{cx - 46}" y="{ay - 6}" width="12" height="12" fill="{N}" style="opacity:0;animation:rev 6s linear infinite"/>')
    return s.render()


# ───────────────────────────── workflow loop ────────────────────────────────
def workflow():
    s = Svg("workflow", 960, 372, "How Al Marzan works",
            "A six-step loop: " + ", ".join(LOOP) + ". A marker travels around it. " + " ".join(" ".join(x) for x in STATEMENT))
    s.bg(C["navy"])
    T, O = 12, C["orange"]
    cx, cy, r = 252, 186, 94
    circ, seg = 2 * math.pi * r, 20
    head = 4 * seg / circ * 360
    s.css.append("@keyframes orb{to{transform:rotate(360deg)}}"
                 "@keyframes show{0%{opacity:0}1.5%{opacity:1}14%{opacity:1}16.5%{opacity:0}100%{opacity:0}}"
                 "@keyframes nd{0%{opacity:0}3%{opacity:1}14%{opacity:1}24%{opacity:0}100%{opacity:0}}"
                 f"@keyframes lb{{0%{{fill:{C['white']}}}3%{{fill:{O}}}16%{{fill:{O}}}26%{{fill:{C['white']}}}100%{{fill:{C['white']}}}}}")
    s.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["line"]}" stroke-width="2"/>')
    tail = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{O}" stroke-width="4" stroke-opacity="{op}" '
                   f'stroke-dasharray="{seg} {circ - seg:.1f}" stroke-dashoffset="{-off}"/>'
                   for off, op in zip([0, seg, 2 * seg, 3 * seg], [.2, .4, .7, 1]))
    hx, hy = cx + r * math.cos(math.radians(head)), cy + r * math.sin(math.radians(head))
    s.add(f'<g style="transform-origin:{cx}px {cy}px;animation:orb {T}s linear infinite">{tail}<circle cx="{hx:.2f}" cy="{hy:.2f}" r="5.5" fill="{O}"/></g>')
    for k, name in enumerate(LOOP):
        ang = (-90 + 60 * k) % 360
        nx, ny = cx + r * math.cos(math.radians(ang)), cy + r * math.sin(math.radians(ang))
        t_pass = ((ang - head) % 360) / 360 * T
        d = f"animation-delay:{t_pass - 0.3:.2f}s"
        anchor, lx, ly = {0: ("middle", nx, ny - 26), 3: ("middle", nx, ny + 42)}.get(
            k, ("start", nx + 28, ny + 7) if k in (1, 2) else ("end", nx - 28, ny + 7))
        s.add(f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="16" fill="{C["navy_dark"]}" stroke="{C["soft"]}" stroke-width="1.5"/>',
              f'<circle cx="{nx:.1f}" cy="{ny:.1f}" r="16" fill="none" stroke="{O}" stroke-width="3" style="opacity:0;animation:nd {T}s linear infinite;{d}"/>',
              s.t(nx, ny + 5, str(k + 1), "m", 6, 14, C["white"], "middle"),
              s.t(lx, ly, name, "d", 7, 24, C["white"], anchor, f'style="animation:lb {T}s linear infinite;{d}"'),
              s.t(cx, cy + 10, name, "d", 8, 30, O, "middle", f'style="opacity:0;animation:show {T}s linear infinite;animation-delay:{t_pass - 0.15:.2f}s"'))
    size, lh, x0 = 58, 54, 540
    n_lines = sum(len(st) for st in STATEMENT)
    y = cy - (n_lines * lh + 14 * (len(STATEMENT) - 1)) / 2 + 44
    for i, st in enumerate(STATEMENT):
        for ln in st:
            assert tw(ln, "d", 8, size) < 380, ln
            s.add(s.t(x0, y, ln, "d", 8, size, C["orange"] if i == len(STATEMENT) - 1 else C["white"]))
            y += lh
        y += 14
    return s.render()


# ───────────────────────────── generated stats cards ────────────────────────
LANG_COLORS = [C["orange"], C["blue"], C["paper"], C["orange_pl"], C["soft"], C["grey"]]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def stats_card(d):
    s = Svg("stats", 468, 236, "GitHub statistics",
            f"Contributions in the last 12 months: {nf(d['contributions'])}. Public repositories: {d['repos']}. Stars earned: {d['stars']}. "
            f"Followers: {d['followers']}. Longest streak: {d['streak_longest']} days.")
    s.bg(C["navy"])
    s.css.append(f"@keyframes vh{{0%{{fill:{C['white']}}}2%{{fill:{C['orange']}}}20%{{fill:{C['orange']}}}24%{{fill:{C['white']}}}100%{{fill:{C['white']}}}}}")
    s.add(s.t(24, 40, "GitHub statistics", "d", 8, 26, C["white"]), s.t(444, 40, "last 12 months", "b", 4, 14, C["soft"], "end"),
          f'<path d="M24 54H444" stroke="{C["line"]}" stroke-width="1.5"/>')
    val = nf(d["contributions"])
    s.add(s.t(22, 132, val, "d", 8, fit(val, "d", 8, 210, 92), C["orange"]), s.t(26, 156, "contributions", "b", 6, 16, C["paper_lo"]))
    rows = [("Repositories", nf(d["repos"])), ("Stars earned", nf(d["stars"])), ("Followers", nf(d["followers"])),
            ("Longest streak", f"{d['streak_longest']} days")]
    for i, (label, value) in enumerate(rows):
        y = 94 + i * 36
        s.add(s.t(256, y, label, "b", 4, 14, C["paper_lo"]),
              s.t(444, y + 2, value, "d", 8, fit(value, "d", 8, 84, 26), C["white"], "end", f'style="animation:vh 12s linear infinite;animation-delay:{i * 3}s"'),
              f'<path d="M256 {y + 11}H444" stroke="{C["line"]}"/>')
    s.add(s.t(24, 224, f"Updated {d['updated']}", "b", 4, 12, C["soft"]))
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
    s.bg(C["navy"])
    s.css.append("@keyframes grow{0%{transform:scaleX(0);opacity:1}9%{transform:scaleX(1)}90%{transform:scaleX(1);opacity:1}96%{transform:scaleX(1);opacity:0}100%{transform:scaleX(0);opacity:0}}")
    s.add(s.t(24, 40, "Top languages", "d", 8, 26, C["white"]), f'<path d="M24 54H444" stroke="{C["line"]}" stroke-width="1.5"/>')
    if not rows:
        s.add(s.t(24, 120, "No language data yet.", "b", 4, 15, C["soft"]))
        return s.render()
    gap, W = 2, 420
    usable, x, mx = W - gap * (len(rows) - 1), 24, max(w for _, w in rows)
    grow = lambda k: f'style="transform-box:fill-box;transform-origin:left center;animation:grow 14s ease-out infinite;animation-delay:{k * .12:.2f}s"'
    for k, (name, w) in enumerate(rows):
        sw_ = usable * w / total
        s.add(f'<rect x="{x:.1f}" y="70" width="{max(sw_, 2):.1f}" height="16" fill="{LANG_COLORS[k]}" {grow(k)}/>')
        x += sw_ + gap
    for k, (name, w) in enumerate(rows):
        lx, ly = 24 + (k % 2) * 214, 118 + (k // 2) * 36
        pct = w / total * 100
        s.add(f'<rect x="{lx}" y="{ly - 10}" width="10" height="10" fill="{LANG_COLORS[k]}"/>', s.t(lx + 18, ly, name, "b", 6, 16, C["white"]),
              s.t(lx + 190, ly, f"{pct:.0f}%" if pct >= 1 else "<1%", "m", 4, 14, C["paper_lo"], "end"),
              f'<rect x="{lx + 18}" y="{ly + 8}" width="172" height="3" fill="{C["line"]}"/>',
              f'<rect x="{lx + 18}" y="{ly + 8}" width="{max(172 * w / mx, 3):.1f}" height="3" fill="{LANG_COLORS[k]}" {grow(k + 2)}/>')
    basis = ("Share of repositories by primary language" if d.get("langs_basis") == "repositories"
             else "Share of code in public repositories, by size")
    s.add(s.t(24, 224, basis, "b", 4, 12, C["soft"]))
    return s.render()


def activity_card(d):
    weeks = d["weekly"]
    n = len(weeks)
    vals = [v for _, v in weeks]
    mx = max(vals) or 1
    s = Svg("activity", 960, 262, "Contribution activity",
            f"Weekly contributions over the last 12 months. Peak week: {nf(mx)}. Current streak: {d['streak_current']} days. "
            f"Longest streak: {d['streak_longest']} days.")
    s.bg(C["navy"])
    s.css.append("@keyframes bsw{0%{opacity:0}2%{opacity:.9}7%{opacity:0}100%{opacity:0}}")
    s.add(s.t(48, 58, "Contribution activity", "d", 8, 34, C["white"]),
          s.t(722, 64, str(d["streak_current"]), "d", 8, 54, C["orange"], "end"), s.t(722, 86, "current streak, days", "b", 4, 14, C["soft"], "end"),
          s.t(912, 64, str(d["streak_longest"]), "d", 8, 54, C["white"], "end"), s.t(912, 86, "longest streak, days", "b", 4, 14, C["soft"], "end"))
    left, W, base, maxh = 48, 864, 224, 100
    slot = W / n
    bw = slot * 0.66
    s.add(f'<path d="M{left} {base + 1}H{left + W}" stroke="{C["line"]}" stroke-width="2"/>')
    bars, over, peak = "", "", None
    for i, (date, v) in enumerate(weeks):
        h = max(maxh * v / mx, 2)
        bx, by = left + i * slot + (slot - bw) / 2, base - h
        bars += (f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{C["orange"] if v else C["line"]}" '
                 f'fill-opacity="{.4 + .6 * v / mx:.2f}"/>' if v else
                 f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{C["line"]}"/>')
        if v:
            over += (f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{h:.1f}" fill="{C["white"]}" '
                     f'style="opacity:0;animation:bsw 8s linear infinite;animation-delay:{i * 0.1:.2f}s"/>')
        if v == mx and peak is None:
            peak = (bx + bw / 2, by)
    s.add(bars, over)
    if peak:
        s.add(s.t(peak[0], peak[1] - 8, nf(mx), "b", 6, 13, C["white"], "middle"))
    lx, ly = left + (n - 1) * slot + slot / 2, base - max(maxh * vals[-1] / mx, 2) - 10
    s.add(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.5" fill="{C["white"]}"/>',
          f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="3.5" fill="none" stroke="{C["white"]}" style="transform-box:fill-box;transform-origin:center;animation:ping 2.4s ease-out infinite"/>')
    prev = None
    for i, (date, _) in enumerate(weeks):
        m = int(date[5:7])
        if m != prev:
            s.add(s.t(left + i * slot, 246, MONTHS[m - 1], "b", 4, 13, C["soft"]))
        prev = m
    return s.render()


def build_stats():
    d = json.loads(DATA.read_text(encoding="utf-8"))
    return {"stats": stats_card(d), "langs": langs_card(d), "activity": activity_card(d)}


# ───────────────────────────── main ─────────────────────────────────────────
def main():
    ASSETS.mkdir(exist_ok=True)
    sizes = {"hero": hero(), "about": about(), "build": build(), "roadmap": roadmap(), "stack": stack(), "ai": ai(),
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
