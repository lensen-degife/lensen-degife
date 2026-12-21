"""Builds the SVG images used in the profile README.

Run from the repo root:  python3 scripts/build_assets.py

Follows the near-black HUD aesthetic with one crimson accent (#ff4438),
Geist and Geist Mono fonts, and animated "VIEW 0x" project panels.
Fonts are embedded as small subsets because GitHub serves README images
without web fonts.
"""

import base64
import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

BG = "#0a0b0c"
PANEL = "#101214"
RULE = "#1f2327"
CELL = "#2a2f34"
INK = "#e7e8e9"
SOFT = "#a9aeb3"
MUTED = "#878d93"
ACCENT = "#ff4438"

FONT_FILES = {
    "sans": ("geist-400-subset.woff2", 400),
    "bold": ("geist-700-subset.woff2", 700),
    "mono": ("geist-mono-400-subset.woff2", 400),
    "monob": ("geist-mono-500-subset.woff2", 500),
}
FAMILY = {
    "sans": "S4,Geist,system-ui,sans-serif",
    "bold": "S7,Geist,system-ui,sans-serif",
    "mono": "M4,'Geist Mono',ui-monospace,monospace",
    "monob": "M5,'Geist Mono',ui-monospace,monospace",
}
ALIAS = {"sans": "S4", "bold": "S7", "mono": "M4", "monob": "M5"}


def load_metrics(file):
    font = TTFont(ASSETS / "fonts" / file)
    cmap, hmtx = font.getBestCmap(), font["hmtx"]
    upm = font["head"].unitsPerEm
    return {chr(c): hmtx[g][0] / upm for c, g in cmap.items()}


METRICS = {key: load_metrics(file) for key, (file, _) in FONT_FILES.items()}


def text_width(s, size, font="sans"):
    return sum(METRICS[font].get(ch, 0.6) for ch in s) * size


def wrap(s, size, font, max_width):
    lines, line = [], ""
    for word in s.split(" "):
        trial = f"{line} {word}".strip()
        if line and text_width(trial, size, font) > max_width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + [line]


def font_css(fonts):
    css = ""
    for key in fonts:
        file, weight = FONT_FILES[key]
        data = base64.b64encode((ASSETS / "fonts" / file).read_bytes()).decode()
        css += (
            f"@font-face{{font-family:{ALIAS[key]};font-weight:{weight};"
            f"src:url(data:font/woff2;base64,{data}) format('woff2');}}"
        )
        css += f".{key}{{font-family:{FAMILY[key]};font-weight:{weight}}}"
    return css


def svg(w, h, body, css="", title="", fonts=("sans", "bold", "mono", "monob")):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none" role="img">'
        f"<title>{escape(title)}</title><style>{font_css(fonts)}{css}"
        "@media (prefers-reduced-motion:reduce){*{animation:none!important}}</style>"
        f"{body}</svg>\n"
    )


def text(x, y, s, size, font="sans", fill=INK, anchor="start", extra=""):
    return (
        f'<text x="{x:.1f}" y="{y:.1f}" class="{font}" font-size="{size}" fill="{fill}" '
        f'text-anchor="{anchor}" {extra}>{escape(s)}</text>'
    )


def label(x, y, s, size=11):
    """Red detection label with its bottom-left corner at (x, y)."""
    w, h = text_width(s, size, "monob") + 10, size + 6
    return (
        f'<rect x="{x:.1f}" y="{y - h:.1f}" width="{w:.1f}" height="{h}" fill="{ACCENT}"/>'
        + text(x + 5, y - 4.5, s, size, "monob", INK)
    )


def frame(w, h, inner, rx=10):
    return (
        f'<defs><clipPath id="frame"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath></defs>'
        f'<g clip-path="url(#frame)"><rect width="{w}" height="{h}" fill="{BG}"/>{inner}</g>'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx}" stroke="{RULE}"/>'
    )


def write(name, content):
    path = ASSETS / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


# ---------------------------------------------------------------- header

def cuboid(x, y, w, h, vp, depth, rng, points=160):
    """Wireframe box whose back face recedes toward the vanishing point."""
    dx = (vp[0] - (x + w / 2)) * depth
    dy = (vp[1] - (y + h / 2)) * depth
    front = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    back = [(px + dx, py + dy) for px, py in front]
    edges = "".join(f"M{a[0]:.1f} {a[1]:.1f}L{b[0]:.1f} {b[1]:.1f}" for a, b in zip(front, back))
    poly = lambda pts: "M" + "L".join(f"{px:.1f} {py:.1f}" for px, py in pts) + "Z"
    cloud = ""
    for _ in range(points):
        t = rng.random()
        px = x + rng.random() * w + dx * t
        py = y + rng.random() * h + dy * t
        cloud += f'<circle cx="{px:.1f}" cy="{py:.1f}" r=".9"/>'
    return (
        f'<g fill="{INK}" fill-opacity=".45" class="pc">{cloud}</g>'
        f'<path d="{poly(back)}{edges}" stroke="{ACCENT}" stroke-opacity=".7" stroke-width="1.3"/>'
        f'<path d="{poly(front)}" stroke="{ACCENT}" stroke-width="1.8"/>'
    ), (min(x, x + dx), min(y, y + dy))


def header():
    w, h = 1200, 480
    vp = (800, 30)
    rng = random.Random(7)
    floor = ""
    for bx in (-600, -150, 250, 560, 1040, 1350, 1750):
        floor += f'<path class="ray" d="M{bx} {h + 40}L{vp[0]} {vp[1]}" stroke="{SOFT}" stroke-opacity=".55" stroke-width="1.3"/>'
    for i, r in enumerate(range(140, 1700, 120)):
        floor += (
            f'<ellipse class="ring" cx="{vp[0]}" cy="{h + 60}" rx="{r}" ry="{r * 0.3:.0f}" '
            f'stroke="{SOFT}" stroke-opacity="{0.6 - i * 0.03:.3f}" stroke-width="1.3"/>'
        )
    tracks = ""
    for x, y, bw, bh, depth, name in [
        (520, 150, 130, 90, 0.16, "verifayda oidc"),
        (760, 128, 86, 60, 0.14, "fastapi 14ms"),
        (930, 92, 62, 46, 0.12, "solana 0.4s"),
    ]:
        shape, (lx, ly) = cuboid(x, y, bw, bh, vp, depth, rng)
        tracks += f'<g class="trk">{shape}{label(lx - 0.9, ly - 1, name)}</g>'
    svc, (px, py) = cuboid(1046, 84, 24, 38, vp, 0.1, rng, 55)
    tracks += f'<g class="ped">{svc}{label(px - 0.9, py - 1, "neon-pg 8ms")}</g>'

    frames = "".join(
        f'<g class="fr" style="animation-delay:{i * 0.1:.1f}s">{text(56, 78, f"slot {4900 + i:06d} · 10 Hz", 13, "mono", SOFT)}</g>'
        for i in range(10)
    )
    css = """
.ring{stroke-dasharray:1.4 8;stroke-linecap:round;animation:ring 2.4s linear infinite}
@keyframes ring{to{stroke-dashoffset:-37.6}}
.ray{stroke-dasharray:1.4 9;stroke-linecap:round;animation:ray 1.6s linear infinite}
@keyframes ray{to{stroke-dashoffset:20.8}}
.trk{animation:trk 1.8s steps(1) infinite}
@keyframes trk{0%{transform:translate(0,0)}33%{transform:translate(1.5px,-1px)}66%{transform:translate(-1px,1px)}}
.ped,.t4{opacity:0;animation:ped 6s steps(1) infinite}.t3{animation:t3 6s steps(1) infinite}
@keyframes ped{0%{opacity:0}45%{opacity:1}85%{opacity:0}}
@keyframes t3{0%{opacity:1}45%{opacity:0}85%{opacity:1}}
.fr{opacity:0;animation:fr 1s steps(1) infinite}
@keyframes fr{0%{opacity:1}10%{opacity:0}}
.blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:.2}}
"""
    tagline = [
        "I build full-stack web apps, resilient REST APIs, and AI/Web3 systems:",
        "from PostgreSQL schemas and Spring microservices to Solana Devnet escrow.",
    ]
    body = frame(
        w,
        h,
        f"""
<defs><linearGradient id="fade" x1="0" y1="0" x2="0" y2="1">
<stop offset=".45" stop-color="{BG}" stop-opacity="0"/><stop offset=".68" stop-color="{BG}" stop-opacity=".92"/></linearGradient></defs>
{floor}
{tracks}
<rect width="{w}" height="{h}" fill="url(#fade)"/>
<circle class="blink" cx="60" cy="52" r="3.5" fill="{ACCENT}"/>
{text(72, 56.5, "lensen-degife / stack_map", 13, "mono", SOFT)}
{frames}
<g class="t3">{text(56, 100, "systems 10", 13, "mono", SOFT)}</g>
<g class="t4">{text(56, 100, "systems 11", 13, "mono", SOFT)}</g>
<rect x="56" y="321" width="9" height="9" fill="{ACCENT}"/>
{text(76, 330, "full-stack & backend engineer · CS student · Addis Ababa", 14, "mono", MUTED)}
{text(52, 404, "Lensen Degife", 88, "bold", INK, extra='letter-spacing="-3.5"')}
{text(56, 436, tagline[0], 17, "sans", SOFT)}
{text(56, 459, tagline[1], 17, "sans", SOFT)}
{text(w - 48, 459, "lensen-degife.vercel.app ↗", 14, "mono", MUTED, "end")}
""",
        14,
    )
    return svg(
        w,
        h,
        body,
        css,
        "Lensen Degife: full-stack & backend engineer and CS student in Addis Ababa.",
    )


# ---------------------------------------------------------------- cards

CARD_W, CARD_H = 600, 380
BAR_H, PANEL_TOP, PANEL_H = 36, 36, 168


def card(slug, view, path, status, title, subtitle, lines, tags, panel, css=""):
    tag_x, tags_svg = 28, ""
    for t in tags:
        tw = text_width(t, 11.5, "mono") + 20
        tags_svg += (
            f'<rect x="{tag_x:.1f}" y="{CARD_H - 44}" width="{tw:.1f}" height="24" rx="3" stroke="{RULE}" fill="{PANEL}"/>'
            + text(tag_x + 10, CARD_H - 28, t, 11.5, "mono", SOFT)
        )
        tag_x += tw + 6
    desc = "".join(text(28, 306 + i * 22, line, 15, "sans", SOFT) for i, line in enumerate(lines))
    status_w = text_width(status, 11.5, "mono")
    inner = f"""
<rect y="{PANEL_TOP}" width="{CARD_W}" height="{PANEL_H}" fill="{PANEL}"/>
<svg x="0" y="{PANEL_TOP}" width="{CARD_W}" height="{PANEL_H}" viewBox="0 0 {CARD_W} {PANEL_H}" overflow="hidden">{panel}</svg>
{text(20, 23, view, 11.5, "monob", INK)}
{text(20 + text_width(view + " ", 11.5, "monob"), 23, "· " + path, 11.5, "mono", MUTED)}
<circle class="blink" cx="{CARD_W - 28 - status_w:.1f}" cy="19" r="3" fill="{ACCENT}"/>
{text(CARD_W - 20, 23, status, 11.5, "mono", MUTED, "end")}
<path d="M0 {BAR_H}.5H{CARD_W}M0 {PANEL_TOP + PANEL_H}.5H{CARD_W}" stroke="{RULE}"/>
{text(28, 250, title, 28, "bold", INK, extra='letter-spacing="-.6"')}
{text(28, 274, subtitle, 12, "mono", MUTED)}
<path d="M{CARD_W - 44} 244L{CARD_W - 30} 230M{CARD_W - 41} 230H{CARD_W - 30}V241" stroke="{MUTED}" stroke-width="1.6"/>
{desc}
{tags_svg}
"""
    css += ".blink{animation:blink 1.2s steps(1) infinite}@keyframes blink{50%{opacity:.2}}"
    write(
        f"cards/{slug}-view.svg",
        svg(CARD_W, CARD_H, frame(CARD_W, CARD_H, inner), css, f"{title}: {' '.join(lines)}"),
    )


def halftone(width, height, blobs, spacing=7, gain=2.9, base=0.35):
    out = []
    for row, y in enumerate(range(4, height, spacing)):
        offset = spacing / 2 if row % 2 else 0
        for x in range(4, width + spacing, spacing):
            cx = x + offset
            v = sum(a * math.exp(-(((cx - bx) / sx) ** 2 + ((y - by) / sy) ** 2)) for bx, by, sx, sy, a in blobs)
            r = base + gain * min(v, 1)
            if r > 0.45:
                out.append(f'<circle cx="{cx:.0f}" cy="{y}" r="{r:.1f}"/>')
    return "".join(out)


def verifayda():
    steps = [
        (28, 50, "@verifayda/client", "PKCE S256 redirect"),
        (28, 104, "@verifayda/server", "RS256 assertion + JWKS"),
    ]
    blocks = ""
    for i, (x, y, pkg, detail) in enumerate(steps):
        hl = i == 1
        blocks += (
            f'<g class="f" style="animation-delay:{i * 0.4:.2f}s">'
            f'<rect x="{x}" y="{y}" width="176" height="40" rx="3" fill="{BG}" stroke="{ACCENT if hl else RULE}"/>'
            + text(x + 12, y + 17, pkg, 10.5, "monob", ACCENT if hl else INK)
            + text(x + 12, y + 32, detail, 10, "mono", MUTED)
            + "</g>"
        )
    log = [
        ("pkce", "S256 code_challenge"),
        ("sign", "RS256 client_assertion"),
        ("oidc", "fayda eSignet /token"),
        ("jwks", "id_token verified"),
        ("norm", "claims #en / #am"),
        ("mode", "zero-proxy edge ok"),
    ]
    rows, keys = "", ""
    for i, (verb, detail) in enumerate(log):
        y = 46 + i * 19
        last = i == len(log) - 1
        rows += (
            f'<g class="l{i}">'
            + text(350, y, f"{i + 1:02d}", 11, "monob", MUTED)
            + text(374, y, verb, 11, "mono", ACCENT if last else INK)
            + text(420, y, detail, 11, "mono", ACCENT if last else SOFT)
            + "</g>"
        )
        keys += f".l{i}{{animation:l{i} 6s steps(1) infinite}}@keyframes l{i}{{0%{{opacity:0}}{(i + 1) * 12}%{{opacity:1}}}}"
    cursor_x = 420 + text_width(log[-1][1] + " ", 11, "mono")
    panel = f"""
{text(28, 28, "MOSIP eSignet OIDC · Proclamation 1284/2023", 10.5, "mono", MUTED)}
{blocks}
<path class="flow" d="M204 70H268V124H204" stroke="{ACCENT}" stroke-width="1.4"/>
<rect x="234" y="84" width="84" height="26" rx="2" fill="{ACCENT}"/>
{text(276, 101, "ZERO PROXY", 9.5, "monob", INK, "middle")}
<path d="M330.5 0V{PANEL_H}" stroke="{RULE}"/>
{text(350, 22, "OIDC · EDGE VERIFICATION", 10, "mono", MUTED, extra='letter-spacing=".8"')}
{rows}
<rect class="blink" x="{cursor_x:.1f}" y="{46 + 5 * 19 - 9}" width="6" height="11" fill="{ACCENT}"/>
"""
    css = (
        ".flow{stroke-dasharray:3 4;animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
        ".f{animation:f 2.6s steps(1) infinite}@keyframes f{0%{opacity:1}85%{opacity:.5}}"
        + keys
    )
    card(
        "verifayda",
        "VIEW 01",
        "verifayda-sdk/oidc",
        "edge",
        "VeriFayda SDK",
        "01 · Identity & OIDC SDK",
        [
            "Zero-proxy, Edge-compatible TypeScript SDK for Ethiopia's",
            "VeriFayda 2.0 OIDC with PKCE, RS256 assertions, and JWKS.",
        ],
        ["TypeScript", "OIDC", "RS256", "Web Crypto"],
        panel,
        css,
    )


def aicommerce():
    cols = [
        ("INGEST · TELETHON", ["t.me/ethio_subs", "Seller submission", "Channel stream"]),
        ("NORMALIZE · ETB/USD", ["ChatGPT Plus · 30d", "Claude Pro · 30d", "Gemini Adv · 30d"]),
        ("SCORE → TRUST", ["Score 94 · verified", "Score 88 · escrow", "Score 28 · risk flag"]),
    ]
    x0, col_w, gap, row_y, row_h = 20, 176, 16, 50, 26
    out, pos = "", {}
    for ci, (head, items) in enumerate(cols):
        x = x0 + ci * (col_w + gap)
        out += text(x, 40, head, 10, "mono", MUTED, extra='letter-spacing=".8"')
        for ri, d in enumerate(items):
            y = row_y + ri * row_h
            pos[(ci, ri)] = (x, y)
            hl = ri == 0
            out += (
                f'<rect x="{x}" y="{y}" width="{col_w}" height="21" rx="2" fill="#16191c" '
                f'stroke="{ACCENT if hl else RULE}"/>'
                + text(x + 8, y + 14.5, str(ri + 1), 10.5, "mono", MUTED)
                + text(x + 22, y + 14.5, d, 11, "sans", INK if hl else SOFT)
            )
    links = ""
    for src in (0, 1):
        x1, y1 = pos[(src, 0)]
        x2, y2 = pos[(src + 1, 0)]
        x1, y1, y2 = x1 + col_w, y1 + 10.5, y2 + 10.5
        mx = (x1 + x2) / 2
        links += f'<path class="flow" d="M{x1} {y1}C{mx} {y1} {mx} {y2} {x2} {y2}" stroke="{ACCENT}" stroke-width="1.4"/>'
    panel = f"""
{text(20, 20, "market: Ethio Sub Market · ETB/USD rate index + scam check", 10.5, "mono", SOFT)}
{links}
{out}
{text(20, PANEL_H - 10, "fastapi · telethon worker · neon postgres · pytest", 10, "mono", MUTED)}
"""
    css = ".flow{stroke-dasharray:3 4;animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
    card(
        "aicommerce",
        "VIEW 02",
        "Ai-commerce/market",
        "live",
        "Ethio Sub Market",
        "02 · AI subscription index",
        [
            "Marketplace and transparency index for AI subscriptions in",
            "Ethiopia with FastAPI, Telethon scraping, and trust scoring.",
        ],
        ["FastAPI", "Next.js", "PostgreSQL", "Telethon"],
        panel,
        css,
    )


def ghostproof():
    vault_y = 112
    steps = [(134, 78), (148, 78)]
    attest = "".join(
        f'<circle class="att" style="animation-delay:{i * 0.5:.1f}s" cx="{x}" cy="{vault_y}" r="4" fill="{ACCENT}"/>'
        for i, x in enumerate((192, 276))
    )
    log = [
        ("fetch", "live url · firecrawl"),
        ("guard", "5-layer anti-inject"),
        ("audit", "gemini · sha256"),
        ("voice", "elevenlabs verdict"),
        ("memo", "spl-memo v2 · 0.4s"),
        ("release", "50/50 SOL → vault"),
    ]
    rows, keys = "", ""
    for i, (verb, detail) in enumerate(log):
        y = 46 + i * 19
        last = i == len(log) - 1
        rows += (
            f'<g class="l{i}">'
            + text(350, y, f"{i + 1:02d}", 11, "monob", MUTED)
            + text(374, y, verb, 11, "mono", ACCENT if last else INK)
            + text(432, y, detail, 11, "mono", ACCENT if last else SOFT)
            + "</g>"
        )
        keys += f".l{i}{{animation:l{i} 6s steps(1) infinite}}@keyframes l{i}{{0%{{opacity:0}}{(i + 1) * 12}%{{opacity:1}}}}"
    cursor_x = 432 + text_width(log[-1][1] + " ", 11, "mono")
    panel = f"""
<path d="M24 44H314" stroke="{MUTED}" stroke-dasharray="4 4"/>
{text(24, 34, "escrow lock · 50/50 split", 10.5, "mono", MUTED)}
<rect x="24" y="60" width="110" height="32" rx="3" fill="{BG}" stroke="{RULE}"/>
{text(79, 80, "DELIVERABLE", 10, "mono", SOFT, "middle")}
<path d="M134 76H148" stroke="{ACCENT}" stroke-width="1.5"/>
<rect x="148" y="60" width="132" height="32" rx="3" fill="{ACCENT}" fill-opacity=".12" stroke="{ACCENT}"/>
{text(214, 80, "5-LAYER GUARD", 10, "monob", INK, "middle")}
<path d="M214 92V112H276M192 112H214" stroke="{INK}" stroke-width="1.6" stroke-opacity=".55"/>
{attest}
<path d="M192 126V132H276V126" stroke="{MUTED}"/>
{text(234, 148, "tranche 1 + persistence", 10.5, "mono", MUTED, "middle")}
<path d="M330.5 0V{PANEL_H}" stroke="{RULE}"/>
{text(350, 22, "REFEREE · SOLANA DEVNET", 10, "mono", MUTED, extra='letter-spacing=".8"')}
{rows}
<rect class="blink" x="{cursor_x:.1f}" y="{46 + 5 * 19 - 9}" width="6" height="11" fill="{ACCENT}"/>
"""
    css = ".att{animation:att 1.6s ease-in-out infinite}@keyframes att{50%{opacity:.35}}" + keys
    card(
        "ghostproof",
        "VIEW 03",
        "ghostproof/escrow",
        "devnet",
        "GhostProof",
        "03 · AI-referee escrow",
        [
            "Fail-closed freelance escrow on Solana Devnet with a 5-layer",
            "anti-injection AI referee and two-step 50/50 SOL release.",
        ],
        ["Next.js", "Solana Devnet", "Gemini AI", "Supabase"],
        panel,
        css,
    )


def planwithme():
    nodes = [
        (36, 44, "CLIENT", "react + tailwind"),
        (36, 102, "AUTH GATE", "jwt + rbac roles"),
        (194, 73, "API", "express + zod"),
    ]
    blocks = ""
    for i, (x, y, head, sub) in enumerate(nodes):
        hl = i == 2
        blocks += (
            f'<g class="f" style="animation-delay:{-i * 0.4:.2f}s">'
            f'<rect x="{x}" y="{y}" width="116" height="38" rx="3" fill="{BG}" stroke="{ACCENT if hl else RULE}"/>'
            + text(x + 12, y + 16, head, 10.5, "monob", ACCENT if hl else INK)
            + text(x + 12, y + 30, sub, 10, "mono", MUTED)
            + "</g>"
        )
    links = (
        f'<path class="flow" d="M152 63C174 63 174 92 194 92" stroke="{ACCENT}" stroke-width="1.4"/>'
        f'<path class="flow" d="M152 121C174 121 174 92 194 92" stroke="{ACCENT}" stroke-width="1.4"/>'
        f'<path class="flow" d="M310 92H352" stroke="{ACCENT}" stroke-width="1.4"/>'
    )
    steps = [("vercel", "web client"), ("render", "express + zod"), ("neon pg", "prisma orm")]
    pipe = ""
    for i, (name, detail) in enumerate(steps):
        y = 26 + i * 46
        last = i == len(steps) - 1
        width = text_width(f"{name}  {detail}", 12, "mono") + 28
        pipe += (
            f'<rect x="364" y="{y}" width="{width:.1f}" height="28" rx="3" fill="{ACCENT if last else BG}" stroke="{ACCENT if last else RULE}"/>'
            + text(377, y + 18.5, name, 12, "monob", INK)
            + text(377 + text_width(name + "  ", 12, "monob"), y + 18.5, detail, 12, "mono", INK if last else MUTED)
        )
        if not last:
            pipe += f'<path d="M378 {y + 29}V{y + 45}" stroke="{MUTED}" stroke-dasharray="2 3"/>'
    panel = f"""
{text(24, 22, "POST /api/projects/:id/tasks · schema validated", 10.5, "mono", MUTED)}
{links}
{blocks}
<path d="M338.5 0V{PANEL_H}" stroke="{RULE}"/>
{pipe}
"""
    css = (
        ".flow{stroke-dasharray:3 4;animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
        ".f{animation:f 2.4s steps(1) infinite}@keyframes f{0%{opacity:1}88%{opacity:.45}}"
    )
    card(
        "planwithme",
        "VIEW 04",
        "PlanWithMe/api",
        "live",
        "PlanWithMe",
        "04 · Full-stack task & project API",
        [
            "Task and project platform with React client, Express/TypeScript",
            "REST API, JWT permissions, Zod validation, and Neon Postgres.",
        ],
        ["TypeScript", "Express", "Prisma", "PostgreSQL"],
        panel,
        css,
    )


def studysupport():
    cols = [
        ("SYLLABUS · DOCS", ["CS101 recursion", "Complexity bounds", "Tree traversal"]),
        ("DIAGNOSTIC · QUIZ", ["Mastery delta 68%", "CS101 recursion", "Weak-topic probe"]),
        ("ADAPTIVE → TUTOR", ["CS101 recursion", "Guided problem set", "Audit integrity ok"]),
    ]
    x0, col_w, gap, row_y, row_h = 20, 176, 16, 50, 26
    out, pos = "", {}
    for ci, (head, docs) in enumerate(cols):
        x = x0 + ci * (col_w + gap)
        out += text(x, 40, head, 10, "mono", MUTED, extra='letter-spacing=".8"')
        for ri, d in enumerate(docs):
            y = row_y + ri * row_h
            pos[(ci, d)] = (x, y)
            hl = d == "CS101 recursion"
            out += (
                f'<rect x="{x}" y="{y}" width="{col_w}" height="21" rx="2" fill="#16191c" '
                f'stroke="{ACCENT if hl else RULE}"/>'
                + text(x + 8, y + 14.5, str(ri + 1), 10.5, "mono", MUTED)
                + text(x + 22, y + 14.5, d, 11.5, "sans", INK if hl else SOFT)
            )
    links = ""
    for src, dst in ((0, 1), (1, 2)):
        x1, y1 = pos[(src, "CS101 recursion")]
        x2, y2 = pos[(dst, "CS101 recursion")]
        x1, y1, y2 = x1 + col_w, y1 + 10.5, y2 + 10.5
        mx = (x1 + x2) / 2
        links += (
            f'<path class="flow" d="M{x1} {y1}C{mx} {y1} {mx} {y2} {x2} {y2}" '
            f'stroke="{ACCENT}" stroke-width="1.4"/>'
        )
    panel = f"""
{text(20, 20, "query  CS101 recursion · diagnostic threshold < 75%", 10.5, "mono", SOFT)}
{links}
{out}
{text(20, PANEL_H - 10, "syllabus-grounded tutor · rate-limited grading · audit log", 10, "mono", MUTED)}
"""
    css = ".flow{stroke-dasharray:3 4;animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
    card(
        "studysupport",
        "VIEW 05",
        "study-support/tutor",
        "live",
        "Study-Support AI",
        "05 · AI tutoring & diagnostics",
        [
            "AI tutoring platform with syllabus-grounded guidance, diagnostic",
            "assessments, mastery analytics, and exam-integrity tracking.",
        ],
        ["React", "Node.js", "PostgreSQL", "Gemini API"],
        panel,
        css,
    )


def stockflow():
    cell, cols, rows = 12, 50, 14
    rng = random.Random(9)
    grid = ""
    for c in range(cols):
        for r in range(rows):
            fill = "#14171a" if rng.random() > 0.2 else "#191d22"
            grid += f'<rect x="{c * cell}" y="{r * cell}" width="{cell - 1}" height="{cell - 1}" fill="{fill}"/>'
    bars = [
        (42, 92, False, "SKU-01"),
        (114, 68, False, "SKU-02"),
        (186, 26, True, "SKU-03"),
        (258, 102, False, "SKU-04"),
        (330, 20, True, "SKU-05"),
        (402, 76, False, "SKU-06"),
        (474, 58, False, "SKU-07"),
    ]
    base_y = 142
    bars_svg = ""
    for i, (bx, bh, alert, sku) in enumerate(bars):
        fill = ACCENT if alert else CELL
        stroke = ACCENT if alert else "#3b4249"
        cls = ' class="hz"' if alert else ""
        bars_svg += (
            f'<rect{cls} x="{bx}" y="{base_y - bh}" width="44" height="{bh}" rx="2" '
            f'fill="{fill}" fill-opacity="{"0.85" if alert else "0.9"}" stroke="{stroke}"/>'
            + text(bx + 22, 158, sku, 10, "mono", ACCENT if alert else MUTED, "middle")
        )
    panel = f"""
<g transform="translate(0 2)">{grid}</g>
<path d="M24 98H576" stroke="{ACCENT}" stroke-opacity=".8" stroke-dasharray="6 5"/>
{bars_svg}
<g class="hit">{label(152, 60, "reorder · 2 low")}</g>
<g class="scan"><rect width="{CARD_W}" height="12" fill="{ACCENT}" fill-opacity=".10"/><rect y="11" width="{CARD_W}" height="1.5" fill="{ACCENT}"/></g>
<rect x="8" y="8" width="218" height="18" fill="{PANEL}" fill-opacity=".92"/>
{text(14, 21, "normalized ledger · min threshold", 10.5, "mono", SOFT)}
"""
    css = (
        ".scan{animation:scan 3.4s linear infinite}@keyframes scan{from{transform:translateY(-14px)}to{transform:translateY(170px)}}"
        ".hit{animation:hit 3.4s steps(1) infinite}@keyframes hit{0%{opacity:0}52%{opacity:1}}"
        ".hz{animation:hz 1.4s ease-in-out infinite}@keyframes hz{50%{opacity:.4}}"
    )
    card(
        "stockflow",
        "VIEW 06",
        "stockflow/inventory",
        "live",
        "StockFlow Lite",
        "06 · Full-stack inventory system",
        [
            "Inventory web app with responsive React UI, Express REST APIs,",
            "normalized PostgreSQL transactions, auth, and reorder alerts.",
        ],
        ["React", "Node.js", "Express", "PostgreSQL"],
        panel,
        css,
    )


def hydrolink():
    blobs = [(96, 82, 55, 42, 0.7), (270, 84, 70, 34, 0.65), (480, 90, 65, 44, 0.6)]
    dots = halftone(CARD_W, PANEL_H, blobs, spacing=7, gain=2.2, base=0.3)
    panel = f"""
<g fill="{INK}" fill-opacity=".45">{dots}</g>
<rect x="36" y="24" width="110" height="120" rx="8" fill="{BG}" fill-opacity=".94" stroke="{RULE}" stroke-width="1.4"/>
<rect x="50" y="40" width="82" height="22" rx="2" fill="{ACCENT}" fill-opacity=".16" stroke="{ACCENT}"/>
{text(91, 55, "PAY BILL", 10, "monob", INK, "middle")}
<rect x="50" y="72" width="82" height="16" rx="2" fill="{PANEL}" stroke="{RULE}"/>
{text(91, 83.5, "SCHEDULE", 9.5, "mono", SOFT, "middle")}
<rect x="50" y="96" width="82" height="16" rx="2" fill="{PANEL}" stroke="{RULE}"/>
{text(91, 107.5, "REPORT", 9.5, "mono", SOFT, "middle")}
<circle cx="91" cy="129" r="3" fill="{MUTED}"/>

<path class="route" d="M146 51H232M368 51H434" stroke="{ACCENT}" stroke-width="1.8"/>
<path d="M146 104H232M368 104H434" stroke="{SOFT}" stroke-opacity=".5" stroke-dasharray="4 4"/>

<rect x="232" y="34" width="136" height="34" rx="3" fill="{BG}" fill-opacity=".95" stroke="{ACCENT}"/>
{text(300, 55, "TELEBIRR / CBE", 10.5, "monob", INK, "middle")}

<rect x="232" y="88" width="136" height="32" rx="3" fill="{BG}" fill-opacity=".95" stroke="{RULE}"/>
{text(300, 108, "ISSUE DISPATCH", 10, "mono", SOFT, "middle")}

<rect x="434" y="34" width="134" height="86" rx="4" fill="{BG}" fill-opacity=".95" stroke="{RULE}"/>
{text(501, 58, "NODE + TS API", 10.5, "monob", INK, "middle")}
{text(501, 78, "expo sync · pg", 10, "mono", MUTED, "middle")}
<g class="box">{text(501, 102, "● receipt ok", 10.5, "mono", ACCENT, "middle")}</g>
"""
    css = (
        ".route{stroke-dasharray:4 4;animation:route 1.1s linear infinite}@keyframes route{to{stroke-dashoffset:-16}}"
        ".box{animation:box 2.8s steps(1) infinite}@keyframes box{0%{opacity:.35}45%{opacity:1}}"
    )
    card(
        "hydrolink",
        "VIEW 07",
        "hydrolink/mobile",
        "mobile",
        "HydroLink",
        "07 · Mobile utility platform",
        [
            "React Native app for water payments, schedules, and issue",
            "reporting backed by Node.js/TypeScript and Telebirr/CBE rails.",
        ],
        ["React Native", "TypeScript", "Expo", "PostgreSQL"],
        panel,
        css,
    )


def productapi():
    endpoints = [("GET", "/products"), ("POST", "/products"), ("PUT", "/:id"), ("200", "DOCKER")]
    boxes = ""
    for i, (method, path) in enumerate(endpoints):
        x = 226 + i * 90
        last = i == len(endpoints) - 1
        boxes += (
            f'<g class="ep" style="animation-delay:{i * 0.35:.2f}s">'
            f'<rect x="{x}" y="54" width="74" height="46" rx="3" fill="{ACCENT if last else BG}" stroke="{ACCENT if last else RULE}"/>'
            + text(x + 37, 74, method, 11, "monob", INK, "middle")
            + text(x + 37, 90, path, 9.5, "mono", INK if last else MUTED, "middle")
            + "</g>"
        )
        if not last:
            boxes += f'<path class="flow" d="M{x + 74} 77H{x + 90}" stroke="{ACCENT}" stroke-width="1.4"/>'
    panel = f"""
<path d="M32 34H88L104 50V126H32Z" fill="{BG}" stroke="{RULE}" stroke-width="1.4"/>
<path d="M88 34V50H104" stroke="{RULE}" stroke-width="1.4"/>
<path d="M46 68H88M46 84H88M46 100H74" stroke="{SOFT}" stroke-opacity=".55" stroke-width="1.6"/>
<path class="flow" d="M104 77H226" stroke="{ACCENT}" stroke-width="1.4"/>
<rect x="118" y="64" width="92" height="24" rx="2" fill="{BG}" stroke="{RULE}"/>
{text(164, 80, "SWAGGER /v1", 10, "mono", SOFT, "middle")}
{boxes}
{text(32, PANEL_H - 12, "spring boot · jpa · postgres · openapi", 10, "mono", MUTED)}
"""
    css = (
        ".flow{stroke-dasharray:3 4;animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-14}}"
        ".ep{animation:ep 2.4s steps(1) infinite}@keyframes ep{0%{opacity:1}80%{opacity:.5}}"
    )
    card(
        "productapi",
        "VIEW 08",
        "product-service/api",
        "service",
        "Product Service API",
        "08 · Backend microservice (Java)",
        [
            "RESTful catalog microservice built in Java with Spring Boot,",
            "PostgreSQL persistence, Docker packaging, and Swagger docs.",
        ],
        ["Java", "Spring Boot", "PostgreSQL", "Docker"],
        panel,
        css,
    )


# ---------------------------------------------------------------- sections

def section(number, name):
    w, h = 1200, 44
    name_x = 20 + text_width(number + "  ", 13, "monob")
    line_x = name_x + text_width(name, 13, "mono") + 20
    body = (
        f'<rect width="{w}" height="{h}" fill="{BG}" rx="6"/>'
        + text(20, 27, number, 13, "monob", ACCENT)
        + text(name_x, 27, name, 13, "mono", INK, extra='letter-spacing="1.5"')
        + f'<path d="M{line_x + 12:.1f} 22.5H{w - 20}" stroke="{RULE}"/>'
    )
    write(f"section-{name.lower()}.svg", svg(w, h, body, title=f"{number} {name}", fonts=("mono", "monob")))


def experience():
    w = 1200
    roles = [
        (
            "2026 – now",
            "Full Stack Developer Intern · Vision Vertex Solutions",
            "Building full-stack web features across frontend interfaces, Node.js REST APIs, relational databases, and cloud deployment workflows.",
        ),
        (
            "Oct 2026",
            "1st Place · ISHub × IDEEZA 4-Hour Hackathon",
            "Won 1st place at Addis Ababa University contributing hardware generation and prototyping for a pediatric vein-detection concept.",
        ),
        (
            "2025 – 2026",
            "Dev3pack Global Hackathon & ISHUB Summer Camp",
            "Shipped GhostProof on Solana Devnet (AI-refereed escrow) and built a production Node.js REST API during the ISHUB backend track.",
        ),
    ]
    schools = [
        ("2024 – 2028", "B.Sc. in Computer Science", "Addis Ababa University"),
        ("Jul 2025", "Programming Fundamentals", "Udacity · Five Million Ethiopian Coders"),
        ("Jun 2025", "Introduction to C++", "Simplilearn SkillUP"),
    ]
    left_text, left_w = 176, 520
    right_x, right_text = 760, 870
    out = text(32, 44, "EXPERIENCE", 11, "mono", MUTED, extra='letter-spacing="1.5"')
    out += text(right_x, 44, "EDUCATION", 11, "mono", MUTED, extra='letter-spacing="1.5"')
    y = 62
    for date, role, desc in roles:
        out += f'<path d="M32 {y}.5H{right_x - 40}" stroke="{RULE}"/>'
        out += text(32, y + 28, date, 12.5, "mono", MUTED)
        out += text(left_text, y + 28, role, 16, "bold", INK)
        lines = wrap(desc, 14, "sans", left_w)
        for i, line in enumerate(lines):
            out += text(left_text, y + 52 + i * 20, line, 14, "sans", SOFT)
        y += 52 + len(lines) * 20 + 12
    height = y + 24
    ry = 62
    for date, degree, school in schools:
        out += f'<path d="M{right_x} {ry}.5H{w - 32}" stroke="{RULE}"/>'
        out += text(right_x, ry + 28, date, 12.5, "mono", MUTED)
        out += text(right_text, ry + 28, degree, 15, "bold", INK)
        lines = wrap(school, 13.5, "sans", w - 32 - right_text)
        for i, line in enumerate(lines):
            out += text(right_text, ry + 50 + i * 19, line, 13.5, "sans", SOFT)
        ry += 50 + len(lines) * 19 + 14
    height = max(height, ry + 24)
    write(
        "experience.svg",
        svg(
            w,
            height,
            frame(w, height, out),
            title="Experience: Vision Vertex Solutions, ISHub × IDEEZA Hackathon, Dev3pack, ISHUB Summer Camp. Education: Addis Ababa University, Udacity, Simplilearn.",
        ),
    )


def toolkit():
    w = 1200
    rows = [
        ("BACKEND AND APIS", "Node.js, Express.js, FastAPI, Spring Boot, REST APIs, JWT Auth, OIDC, Prisma ORM, Zod, Swagger"),
        ("FRONTEND AND MOBILE", "React, Next.js, React Native, Expo, TypeScript, Tailwind CSS, HTML5, CSS3"),
        ("PROGRAMMING", "TypeScript, JavaScript (ES6+), Python, Java, C++ and SQL"),
        ("DATABASES", "PostgreSQL, Neon PostgreSQL, MySQL, MongoDB, SQLite, Microsoft SQL Server"),
        ("CLOUD AND TOOLING", "Git, GitHub, Docker, Vercel, Render, Supabase, Telethon, Pytest, Insomnia, Vite"),
    ]
    value_x, y, out = 300, 20, ""
    for i, (key, value) in enumerate(rows):
        if i:
            out += f'<path d="M32 {y}.5H{w - 32}" stroke="{RULE}"/>'
        out += text(32, y + 30, key, 11.5, "mono", MUTED, extra='letter-spacing="1.2"')
        lines = wrap(value, 15, "sans", w - 32 - value_x)
        for j, line in enumerate(lines):
            out += text(value_x, y + 30 + j * 22, line, 15, "sans", INK if j == 0 and i < 4 else SOFT)
        y += 30 + (len(lines) - 1) * 22 + 20
    height = y + 4
    write(
        "toolkit.svg",
        svg(
            w,
            height,
            frame(w, height, out),
            title="Toolkit: " + "; ".join(v for _, v in rows),
            fonts=("sans", "mono"),
        ),
    )


if __name__ == "__main__":
    write("header-stack.svg", header())
    for build in (verifayda, aicommerce, ghostproof, planwithme, studysupport, stockflow, hydrolink, productapi):
        build()
    for number, name in (("01", "WORK"), ("02", "EXPERIENCE"), ("03", "TOOLKIT"), ("04", "ACTIVITY")):
        section(number, name)
    experience()
    toolkit()
    for f in sorted(ASSETS.rglob("*.svg")):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size / 1024:.1f} KB")
