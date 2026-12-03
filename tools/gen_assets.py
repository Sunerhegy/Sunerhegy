"""Generates the animated profile SVGs (hero banner + control-room terminal).

Run:  python tools/gen_assets.py   (from the repo root)
"""
from pathlib import Path
from html import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

SANS = "'Segoe UI Variable Display','Segoe UI',Inter,'Helvetica Neue',Helvetica,Arial,sans-serif"
MONO = "'Cascadia Code','JetBrains Mono',ui-monospace,SFMono-Regular,Consolas,Menlo,monospace"

# --------------------------------------------------------------------------- shared logo
LOGO_DEFS = """
    <linearGradient id="neon" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#3ee8ff"/><stop offset="0.5" stop-color="#2f81f7"/><stop offset="1" stop-color="#a371f7"/>
    </linearGradient>
    <linearGradient id="body" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#161e2e"/><stop offset="1" stop-color="#0b1019"/>
    </linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="10" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="softglow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="5" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>"""

LOGO = """
  <g fill="none" stroke="url(#neon)" stroke-width="10" stroke-linecap="round" stroke-linejoin="round" filter="url(#softglow)">
    <path class="trace" d="M512 352 V290 L452 230 H372"/><path class="trace" d="M512 290 L572 230 H652"/><path class="trace" d="M512 290 V200"/>
    <path class="trace" d="M512 640 V720 L452 780 H392"/><path class="trace" d="M512 720 L572 780 H632"/><path class="trace" d="M512 720 V820"/>
    <path class="trace" d="M232 560 H170 L130 520"/><path class="trace" d="M792 560 H854 L894 520"/>
  </g>
  <g fill="#0d1117" stroke="url(#neon)" stroke-width="8" filter="url(#softglow)">
    <circle class="node n1" cx="372" cy="230" r="14"/><circle class="node n2" cx="652" cy="230" r="14"/><circle class="node n3" cx="512" cy="196" r="14"/>
    <circle class="node n4" cx="392" cy="780" r="14"/><circle class="node n5" cx="632" cy="780" r="14"/><circle class="node n6" cx="512" cy="824" r="14"/>
    <circle class="node n7" cx="128" cy="518" r="13"/><circle class="node n8" cx="896" cy="518" r="13"/>
  </g>
  <path d="M318 368 Q346 340 404 340 H620 Q678 340 706 368 Q742 404 778 520 Q808 618 806 666 Q802 724 746 730 Q700 734 670 690 L634 640 H390 L354 690 Q324 734 278 730 Q222 724 218 666 Q216 618 246 520 Q282 404 318 368 Z"
        fill="url(#body)" stroke="url(#neon)" stroke-width="22" stroke-linejoin="round" filter="url(#glow)"/>
  <g stroke="#3ee8ff" stroke-width="12" stroke-linecap="round" fill="none" filter="url(#softglow)">
    <circle cx="380" cy="490" r="50"/><path d="M380 420 V452 M380 528 V560 M310 490 H342 M418 490 H450"/>
  </g>
  <circle class="blink" cx="380" cy="490" r="9" fill="#3ee8ff" filter="url(#softglow)"/>
  <g filter="url(#softglow)">
    <circle class="btn b1" cx="644" cy="438" r="22" fill="#58a6ff"/><circle class="btn b2" cx="696" cy="490" r="22" fill="#a371f7"/>
    <circle class="btn b3" cx="644" cy="542" r="22" fill="#2f81f7"/><circle class="btn b4" cx="592" cy="490" r="22" fill="#d2a8ff"/>
  </g>
  <rect class="led" x="470" y="400" width="84" height="16" rx="8" fill="url(#neon)" filter="url(#softglow)"/>
  <g fill="#0b1019" stroke="url(#neon)" stroke-width="9"><circle cx="452" cy="584" r="30"/><circle cx="572" cy="584" r="30"/></g>
  <circle cx="452" cy="584" r="10" fill="#58a6ff" opacity="0.8"/><circle cx="572" cy="584" r="10" fill="#a371f7" opacity="0.8"/>"""


# --------------------------------------------------------------------------- hero banner
def hero() -> str:
    W, H = 1200, 420
    horizon = 318
    # synthwave floor: vertical lines from a vanishing point, horizontal lines scrolling
    vx = 600
    verticals = "".join(
        f'<line x1="{vx + (x - vx) * 0.08:.1f}" y1="{horizon}" x2="{x}" y2="{H}"/>'
        for x in range(-600, 1801, 75)
    )
    horizontals = "".join(
        f'<line x1="0" y1="{horizon + d:.1f}" x2="{W}" y2="{horizon + d:.1f}"/>'
        for d in [2, 6, 12, 20, 31, 45, 63, 86, 114, 148]
    )
    chips = [("GAME AUTOMATION", "#3ee8ff"), ("COMPUTER VISION", "#58a6ff"), ("AI BOTS", "#a371f7"), ("100% VIBE CODED", "#d2a8ff")]
    chip_svg, x = [], 432
    for i, (label, col) in enumerate(chips):
        w = 22 + len(label) * 9.4
        chip_svg.append(
            f'<g class="chip" style="animation-delay:{0.6 + i * 0.15:.2f}s">'
            f'<rect x="{x}" y="262" width="{w:.0f}" height="32" rx="16" fill="{col}" fill-opacity="0.10" stroke="{col}" stroke-opacity="0.65" stroke-width="1.5"/>'
            f'<text x="{x + w / 2:.0f}" y="283" text-anchor="middle" font-family="{SANS}" font-size="13" font-weight="700" letter-spacing="1.6" fill="{col}">{escape(label)}</text></g>'
        )
        x += w + 12

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Sunerhegy – Don't play. Manage your games.">
  <title>Sunerhegy – Don't play. Manage your games.</title>
  <defs>{LOGO_DEFS}
    <clipPath id="card"><rect width="{W}" height="{H}" rx="22"/></clipPath>
    <linearGradient id="title" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#3ee8ff"/><stop offset="0.45" stop-color="#7aa2ff"/><stop offset="1" stop-color="#c38bff"/>
    </linearGradient>
    <linearGradient id="floorfade" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="0.35" stop-color="#fff" stop-opacity="0.9"/><stop offset="1" stop-color="#fff" stop-opacity="1"/>
    </linearGradient>
    <mask id="floormask"><rect y="{horizon}" width="{W}" height="{H - horizon}" fill="url(#floorfade)"/></mask>
    <linearGradient id="scan" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#58a6ff" stop-opacity="0"/><stop offset="0.5" stop-color="#58a6ff" stop-opacity="0.16"/><stop offset="1" stop-color="#58a6ff" stop-opacity="0"/>
    </linearGradient>
    <pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="14" cy="14" r="1.3" fill="#58a6ff" fill-opacity="0.16"/></pattern>
    <filter id="blur80" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>
    <filter id="titleglow" x="-10%" y="-40%" width="120%" height="180%">
      <feGaussianBlur stdDeviation="9" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>
  <style>
    .drift1 {{ animation: drift1 14s ease-in-out infinite alternate; }}
    .drift2 {{ animation: drift2 18s ease-in-out infinite alternate; }}
    @keyframes drift1 {{ from {{ transform: translate(0,0) }} to {{ transform: translate(-140px,60px) }} }}
    @keyframes drift2 {{ from {{ transform: translate(0,0) }} to {{ transform: translate(160px,-50px) }} }}
    .float {{ animation: float 5s ease-in-out infinite; }}
    @keyframes float {{ 0%,100% {{ transform: translateY(0) }} 50% {{ transform: translateY(-9px) }} }}
    .floor {{ animation: floor 2.4s linear infinite; }}
    @keyframes floor {{ from {{ transform: translateY(0) }} to {{ transform: translateY(12px) }} }}
    .scan {{ animation: scan 7s linear infinite; }}
    @keyframes scan {{ from {{ transform: translateY(-120px) }} to {{ transform: translateY({H + 40}px) }} }}
    .reveal {{ opacity: 0; animation: reveal 0.9s cubic-bezier(.2,.8,.2,1) forwards; }}
    .chip {{ opacity: 0; animation: reveal 0.7s cubic-bezier(.2,.8,.2,1) forwards; }}
    @keyframes reveal {{ from {{ opacity: 0; transform: translateX(-18px) }} to {{ opacity: 1; transform: translateX(0) }} }}
    .gl1 {{ animation: gl1 6s steps(1) infinite; opacity: 0; }}
    .gl2 {{ animation: gl2 6s steps(1) infinite; opacity: 0; }}
    @keyframes gl1 {{ 0%,90%,93%,96%,100% {{ opacity: 0; transform: translate(0,0) }} 91% {{ opacity: .8; transform: translate(-5px,2px) }} 94% {{ opacity: .7; transform: translate(4px,-1px) }} }}
    @keyframes gl2 {{ 0%,90%,93%,96%,100% {{ opacity: 0; transform: translate(0,0) }} 91% {{ opacity: .8; transform: translate(5px,-2px) }} 94% {{ opacity: .7; transform: translate(-3px,1px) }} }}
    .blink {{ animation: blink 1.6s ease-in-out infinite; }}
    @keyframes blink {{ 0%,100% {{ opacity: 1 }} 50% {{ opacity: .25 }} }}
    .btn {{ animation: btn 3.2s ease-in-out infinite; }}
    .b2 {{ animation-delay: .8s }} .b3 {{ animation-delay: 1.6s }} .b4 {{ animation-delay: 2.4s }}
    @keyframes btn {{ 0%,70%,100% {{ opacity: 1 }} 80% {{ opacity: .35 }} }}
    .node {{ animation: node 2.8s ease-in-out infinite; }}
    .n2 {{ animation-delay: .35s }} .n3 {{ animation-delay: .7s }} .n4 {{ animation-delay: 1.05s }}
    .n5 {{ animation-delay: 1.4s }} .n6 {{ animation-delay: 1.75s }} .n7 {{ animation-delay: 2.1s }} .n8 {{ animation-delay: 2.45s }}
    @keyframes node {{ 0%,100% {{ fill: #0d1117 }} 50% {{ fill: #58a6ff }} }}
    .cursor {{ animation: cur 1s steps(1) infinite; }}
    @keyframes cur {{ 0%,50% {{ opacity: 1 }} 51%,100% {{ opacity: 0 }} }}
  </style>

  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="#0b0f17"/>
    <rect width="{W}" height="{H}" fill="url(#dots)"/>
    <circle class="drift1" cx="1000" cy="70" r="230" fill="#7b3fe4" fill-opacity="0.55" filter="url(#blur80)"/>
    <circle class="drift2" cx="180" cy="360" r="220" fill="#1f6feb" fill-opacity="0.55" filter="url(#blur80)"/>
    <circle class="drift1" cx="560" cy="430" r="160" fill="#0fb5d8" fill-opacity="0.30" filter="url(#blur80)"/>

    <!-- synthwave floor -->
    <g mask="url(#floormask)" stroke="#7aa2ff" stroke-opacity="0.38" stroke-width="1.2">
      <g>{verticals}</g>
      <g class="floor">{horizontals}</g>
    </g>
    <line x1="0" y1="{horizon}" x2="{W}" y2="{horizon}" stroke="url(#title)" stroke-width="2" stroke-opacity="0.75"/>

    <!-- logo -->
    <g class="float">
      <g transform="translate(222 178) scale(0.36) translate(-512 -510)">{LOGO}
      </g>
    </g>

    <!-- title -->
    <g font-family="{SANS}" font-weight="800" font-size="98" letter-spacing="7">
      <text class="gl1" x="426" y="160" fill="#3ee8ff">SUNERHEGY</text>
      <text class="gl2" x="426" y="160" fill="#ff4fd8">SUNERHEGY</text>
      <text class="reveal" x="426" y="160" fill="url(#title)" filter="url(#titleglow)">SUNERHEGY</text>
    </g>
    <text class="reveal" style="animation-delay:.25s" x="430" y="222" font-family="{SANS}" font-size="30" font-weight="600" fill="#e6edf3" letter-spacing="0.5">Don&#8217;t play. <tspan fill="url(#title)" font-weight="800">Manage your games.</tspan><tspan class="cursor" fill="#3ee8ff"> &#9612;</tspan></text>
    {"".join(chip_svg)}

    <rect class="scan" x="0" y="0" width="{W}" height="90" fill="url(#scan)"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="21" fill="none" stroke="url(#title)" stroke-opacity="0.45" stroke-width="2"/>
</svg>
"""


# --------------------------------------------------------------------------- control-room terminal
TERM_LINES = [
    # (segments, pause_before_seconds)   segment = (text, color)
    ([("PS C:\\sunerhegy> ", "#7d8590"), ("./control-center --start --all", "#e6edf3")], 0.4),
    ([("[vault]    ", "#3ee8ff"), ("obsidian vault loaded · games · accounts · presets", "#c9d1d9"), ("  ✓", "#3fb950")], 1.0),
    ([("[hub]      ", "#3ee8ff"), ("websocket hub online · 127.0.0.1:4780", "#c9d1d9"), ("  ✓", "#3fb950")], 0.45),
    ([("[adb]      ", "#3ee8ff"), ("android emulators attached", "#c9d1d9"), ("  ✓", "#3fb950")], 0.45),
    ([("[bot]      ", "#58a6ff"), ("auto-battler  ", "#e6edf3"), ("vision · ocr · bandit-learning", "#7d8590"), ("  RUNNING", "#3fb950")], 0.6),
    ([("[bot]      ", "#58a6ff"), ("card-battler  ", "#e6edf3"), ("quests · events · leagues", "#7d8590"), ("       RUNNING", "#3fb950")], 0.35),
    ([("[bot]      ", "#58a6ff"), ("base-builder  ", "#e6edf3"), ("attacks · upgrades · walls", "#7d8590"), ("      RUNNING", "#3fb950")], 0.35),
    ([("[bot]      ", "#58a6ff"), ("artillery     ", "#e6edf3"), ("aim-physics · crate-hunter", "#7d8590"), ("      RUNNING", "#3fb950")], 0.35),
    ([("[watchdog] ", "#a371f7"), ("local LLM (ollama) supervising the fleet", "#c9d1d9"), ("  ✓", "#3fb950")], 0.7),
    ([("[push]     ", "#a371f7"), ("hourly report → phone (ntfy)", "#c9d1d9"), ("  ✓", "#3fb950")], 0.45),
    ([("> ", "#3ee8ff"), ("Don't play. Manage your games.", "#d2a8ff")], 0.8),
]


def terminal() -> str:
    W = 760
    top, lh = 66, 27
    H = top + lh * len(TERM_LINES) + 30
    hold = 5.0
    times, t = [], 0.0
    for _, pause in TERM_LINES:
        t += pause
        times.append(t)
    cycle = t + hold
    css, rows = [], []
    for i, ((segs, _), at) in enumerate(zip(TERM_LINES, times)):
        p = at / cycle * 100
        css.append(
            f"@keyframes l{i} {{ 0%,{max(p - 0.01, 0):.2f}% {{ opacity:0; transform:translateX(-8px) }} "
            f"{p + 1.2:.2f}% {{ opacity:1; transform:translateX(0) }} 96% {{ opacity:1; transform:translateX(0) }} 100% {{ opacity:0 }} }}"
            f" .l{i} {{ opacity:0; animation: l{i} {cycle:.2f}s linear infinite; }}"
        )
        y = top + i * lh
        tsp = "".join(f'<tspan fill="{c}">{escape(txt)}</tspan>' for txt, c in segs)
        rows.append(f'<text class="l{i}" x="28" y="{y}" xml:space="preserve">{tsp}</text>')
    last_y = top + (len(TERM_LINES) - 1) * lh
    cursor_x = 28 + len("> Don't play. Manage your games.") * 9.05 + 4
    p_last = times[-1] / cycle * 100
    css.append(
        f"@keyframes cur {{ 0%,{p_last:.2f}% {{ opacity:0 }} {p_last + 0.5:.2f}%,100% {{ opacity:1 }} }}"
        f" .cur {{ animation: cur {cycle:.2f}s linear infinite; }}"
        " .blinkc { animation: blinkc 1s steps(1) infinite; } @keyframes blinkc { 0%,50% { opacity:1 } 51%,100% { opacity:0 } }"
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Bot control center boot log">
  <title>control-center — boot log</title>
  <defs>
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#3ee8ff"/><stop offset="0.5" stop-color="#2f81f7"/><stop offset="1" stop-color="#a371f7"/>
    </linearGradient>
    <clipPath id="win"><rect width="{W}" height="{H}" rx="14"/></clipPath>
  </defs>
  <style>
    text {{ font-family: {MONO}; font-size: 15px; }}
    {" ".join(css)}
  </style>
  <g clip-path="url(#win)">
    <rect width="{W}" height="{H}" fill="#0b0f17"/>
    <rect width="{W}" height="38" fill="#161b22"/>
    <circle cx="22" cy="19" r="6.5" fill="#ff5f57"/><circle cx="44" cy="19" r="6.5" fill="#febc2e"/><circle cx="66" cy="19" r="6.5" fill="#28c840"/>
    <text x="{W / 2}" y="24" text-anchor="middle" fill="#7d8590" style="font-size:13px">control-center — sunerhegy</text>
    {"".join(rows)}
    <g class="cur"><rect class="blinkc" x="{cursor_x:.0f}" y="{last_y - 14}" width="9" height="18" fill="#3ee8ff"/></g>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="13" fill="none" stroke="url(#edge)" stroke-opacity="0.5" stroke-width="1.5"/>
</svg>
"""


# --------------------------------------------------------------------------- diagrams
DIAG_DEFS = """
    <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#3ee8ff"/><stop offset="0.5" stop-color="#2f81f7"/><stop offset="1" stop-color="#a371f7"/>
    </linearGradient>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0 L10 5 L0 10 z" fill="#58a6ff"/>
    </marker>
    <filter id="pglow" x="-200%" y="-200%" width="500%" height="500%">
      <feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <pattern id="ddots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="12" cy="12" r="1.1" fill="#58a6ff" fill-opacity="0.13"/></pattern>"""


def _box(x, y, w, h, icon, title, sub, cls="", fill="#0d1117", stroke="url(#edge)"):
    cx = x + w / 2
    sub_lines = sub.split("\n")
    has_icon = bool(icon)
    ty = y + (h / 2) - (len(sub_lines) * 7) + (10 if has_icon else 4)
    out = [f'<g class="{cls}">',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" stroke="{stroke}" stroke-width="1.8"/>']
    if has_icon:
        out.append(f'<text x="{cx}" y="{ty - 22}" text-anchor="middle" font-size="22">{icon}</text>')
    out.append(f'<text x="{cx}" y="{ty}" text-anchor="middle" font-family="{SANS}" font-size="15" font-weight="700" fill="#f0f6fc">{escape(title)}</text>')
    for k, line in enumerate(sub_lines):
        out.append(f'<text x="{cx}" y="{ty + 18 + k * 15}" text-anchor="middle" font-family="{SANS}" font-size="12" fill="#8b949e">{escape(line)}</text>')
    out.append("</g>")
    return "".join(out)


def _pulse(path, dur, begin=0.0, color="#3ee8ff", r=4):
    return (f'<circle r="{r}" fill="{color}" filter="url(#pglow)" opacity="0">'
            f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
            f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/></circle>')


def _frame(W, H, body, label, css=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">
  <title>{escape(label)}</title>
  <defs>{DIAG_DEFS}
    <clipPath id="frame"><rect width="{W}" height="{H}" rx="18"/></clipPath>
  </defs>
  <style>{css}</style>
  <g clip-path="url(#frame)">
    <rect width="{W}" height="{H}" fill="#0b0f17"/><rect width="{W}" height="{H}" fill="url(#ddots)"/>
    {body}
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="url(#edge)" stroke-opacity="0.45" stroke-width="1.5"/>
</svg>
"""


def pipeline() -> str:
    W, H = 1000, 208
    steps = [("📸", "Capture", "screen"), ("👁️", "Detect", "YOLO · templates"), ("🔤", "Read", "OCR"),
             ("🧩", "Decide", "rules · bandits"), ("👆", "Act", "ADB taps"), ("📈", "Learn", "stats per move")]
    bw, bh, gap, x0, y0 = 128, 104, 39, 18, 28
    period = 0.8 * len(steps)
    body, css = [], [
        f".st rect {{ animation: act {period}s infinite; }}"
        f" @keyframes act {{ 0%,15% {{ fill:#16233a; stroke-width:3 }} 17%,100% {{ fill:#0d1117; stroke-width:1.8 }} }}"
    ]
    for i, (ic, t, s) in enumerate(steps):
        x = x0 + i * (bw + gap)
        css.append(f".s{i} rect {{ animation-delay: {i * 0.8}s }}")
        body.append(_box(x, y0, bw, bh, ic, t, s, cls=f"st s{i}",
                         stroke="#a371f7" if i == len(steps) - 1 else "url(#edge)"))
        if i < len(steps) - 1:
            ax = x + bw
            body.append(f'<line x1="{ax + 4}" y1="{y0 + bh / 2}" x2="{ax + gap - 6}" y2="{y0 + bh / 2}" stroke="#58a6ff" stroke-width="2" marker-end="url(#arrow)"/>')
    first_c = x0 + bw / 2
    last_c = x0 + (len(steps) - 1) * (bw + gap) + bw / 2
    ly = y0 + bh + 48
    loop = f"M{last_c} {y0 + bh + 4} V{ly} H{first_c} V{y0 + bh + 8}"
    body.append(f'<path d="{loop}" fill="none" stroke="#a371f7" stroke-width="2" stroke-dasharray="6 6" marker-end="url(#arrow)"/>')
    body.append(f'<rect x="{W / 2 - 62}" y="{ly - 12}" width="124" height="24" rx="12" fill="#0b0f17"/>')
    body.append(f'<text x="{W / 2}" y="{ly + 4}" text-anchor="middle" font-family="{SANS}" font-size="12" font-weight="700" letter-spacing="1.5" fill="#d2a8ff">NEXT MATCH</text>')
    body.append(_pulse(loop, 2.4, 0, "#d2a8ff"))
    return _frame(W, H, "".join(body), "How a bot thinks: capture, detect, read, decide, act, learn", " ".join(css))


def architecture() -> str:
    W, H = 1000, 450
    body = []
    # nodes
    vault = (28, 180, 170, 92)
    hub = (282, 158, 210, 136)
    dog = (282, 24, 210, 84)
    phone = (282, 346, 210, 80)
    bots = [("🧠", "Auto-Battler AI"), ("🃏", "Card Battler Bot"), ("🏰", "Base Builder"), ("🎯", "Artillery Bot")]
    bx, bw, bh = 572, 196, 62
    bys = [50, 140, 230, 320]
    emu = (830, 92, 146, 150)
    desk = (830, 306, 146, 104)

    def right(b): return (b[0] + b[2], b[1] + b[3] / 2)
    def left(b): return (b[0], b[1] + b[3] / 2)

    paths = []
    v1, h1 = right(vault), left(hub)
    paths.append(f"M{v1[0]} {v1[1]} H{h1[0]}")
    hr = right(hub)
    for y in bys:
        cy = y + bh / 2
        paths.append(f"M{hr[0]} {hr[1]} C{hr[0] + 45} {hr[1]} {bx - 45} {cy} {bx} {cy}")
    el = left(emu)
    for y in bys[:3]:
        cy = y + bh / 2
        paths.append(f"M{bx + bw} {cy} C{bx + bw + 30} {cy} {el[0] - 30} {el[1]} {el[0]} {el[1]}")
    dl = left(desk)
    paths.append(f"M{bx + bw} {bys[3] + bh / 2} C{bx + bw + 30} {bys[3] + bh / 2} {dl[0] - 30} {dl[1]} {dl[0]} {dl[1]}")
    hb = (hub[0] + hub[2] / 2, hub[1] + hub[3])
    paths.append(f"M{hb[0]} {hb[1]} V{phone[1]}")
    for p in paths:
        body.append(f'<path d="{p}" fill="none" stroke="#2f81f7" stroke-opacity="0.55" stroke-width="2" marker-end="url(#arrow)"/>')
    dogp = f"M{dog[0] + dog[2] / 2} {dog[1] + dog[3]} V{hub[1]}"
    body.append(f'<path d="{dogp}" fill="none" stroke="#a371f7" stroke-width="2" stroke-dasharray="5 5" marker-end="url(#arrow)"/>')
    body.append(f'<text x="{dog[0] + dog[2] / 2 + 10}" y="{(dog[1] + dog[3] + hub[1]) / 2 + 4}" font-family="{SANS}" font-size="11" font-weight="700" letter-spacing="1.2" fill="#d2a8ff">SUPERVISES</text>')

    # pulses
    for k, p in enumerate(paths):
        body.append(_pulse(p, 1.8, round(k * 0.22, 2), "#3ee8ff" if k < 5 else "#58a6ff", 3.5))
    body.append(_pulse(dogp, 1.6, 0.4, "#d2a8ff", 3.5))

    body.append(_box(*vault, "📚", "Obsidian vault", "games · accounts\npresets · flows"))
    body.append(_box(*hub, "🖥️", "Control Center", "Electron · React\nWebSocket hub", fill="#10213f", stroke="#58a6ff"))
    body.append(_box(*dog, "🤖", "Watchdog", "local LLM · Ollama", stroke="#a371f7"))
    body.append(_box(*phone, "📲", "Phone", "hourly ntfy reports"))
    for (ic, t), y in zip(bots, bys):
        body.append(f'<g><rect x="{bx}" y="{y}" width="{bw}" height="{bh}" rx="14" fill="#1a1433" stroke="#a371f7" stroke-width="1.8"/>'
                    f'<text x="{bx + 22}" y="{y + bh / 2 + 8}" font-size="22">{ic}</text>'
                    f'<text x="{bx + 58}" y="{y + bh / 2 + 5}" font-family="{SANS}" font-size="15" font-weight="700" fill="#f0f6fc">{escape(t)}</text></g>')
    body.append(_box(*emu, "📱", "Android", "emulators\nvia ADB"))
    body.append(_box(*desk, "🖱️", "Desktop game", "screen capture"))
    return _frame(W, H, "".join(body), "Architecture of the bot fleet")


if __name__ == "__main__":
    ASSETS.mkdir(exist_ok=True)
    (ASSETS / "hero.svg").write_text(hero(), encoding="utf-8", newline="\n")
    (ASSETS / "terminal.svg").write_text(terminal(), encoding="utf-8", newline="\n")
    (ASSETS / "pipeline.svg").write_text(pipeline(), encoding="utf-8", newline="\n")
    (ASSETS / "architecture.svg").write_text(architecture(), encoding="utf-8", newline="\n")
    print("ok:", *(p.name for p in ASSETS.glob("*.svg")))
