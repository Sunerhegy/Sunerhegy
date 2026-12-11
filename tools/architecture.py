"""System diagram for the profile and the Bot Control Center README.

Vault -> Control Center -> bots -> games; the watchdog sits above and CHECKS the control center and the bots
(it does not sit in the data path), alerts go to the phone. Facts only from the published READMEs and code.

    from architecture import arch_svg
    arch_svg(colours, bots=[{"name": "ShellShock Live", "sub": "Python · Steam", "target": "desktop"}], lang="en")

bots: one entry per public bot; "Your bot" (npm run new-bot) is always added at the end.
target: "desktop" (game window on Windows) or "android" (emulator) or "both".
"""
from __future__ import annotations

from html import escape

SANS = "'Segoe UI Variable Text','Segoe UI',-apple-system,BlinkMacSystemFont,Inter,'Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Code','SF Mono',Consolas,Menlo,'Liberation Mono',monospace"
EASE = "cubic-bezier(0.22,1,0.36,1)"

TEXT = {
    "en": dict(vault="Vault", vault1="settings · accounts", vault2="logs · plain files", cc="Control Center",
               cc1="hub · app · Electron", cc2="WebSocket", dog="Watchdog", dog1="own service · every 90 s",
               checks="checks", levels=["retry", "restart", "push", "you"], phone="Phone", phone1="push alerts",
               desktop="Desktop game", desktop1="window capture", android="Android", android1="emulator · ADB",
               own="Your bot", own1="npm run new-bot",
               label="How it works: the control center reads the vault and runs the bots, the bots play the games, "
                     "a separate watchdog checks the control center and every bot and escalates in four steps"),
    "de": dict(vault="Vault", vault1="Einstellungen · Konten", vault2="Logs · Textdateien", cc="Control Center",
               cc1="Hub · App · Electron", cc2="WebSocket", dog="Watchdog", dog1="eigener Dienst · alle 90 s",
               checks="prüft", levels=["erneut", "Neustart", "Push", "du"], phone="Handy", phone1="Push-Meldungen",
               desktop="PC-Spiel", desktop1="Fensterbild", android="Android", android1="Emulator · ADB",
               own="Dein Bot", own1="npm run new-bot",
               label="So funktioniert es: Das Control Center liest die Vault und steuert die Bots, die Bots spielen, "
                     "ein eigener Watchdog prüft Control Center und jeden Bot und eskaliert in vier Stufen"),
}

ICONS = {  # 24 x 24 line icons (lucide style), drawn at the given origin
    "vault": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "cc": '<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "dog": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "bot": '<rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/>',
    "desktop": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20M6 6.5h.01M9 6.5h.01"/>',
    "android": '<rect x="6" y="2" width="12" height="20" rx="2"/><path d="M11 18h2"/>',
    "phone": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
}


def arch_svg(c: dict, bots: list[dict], lang: str = "en") -> str:
    t = TEXT[lang]
    W = 1000
    bots = bots[:6] + [{"name": t["own"], "sub": t["own1"], "target": "both", "own": True}]
    n = len(bots)
    bh, gap = 64, (18 if n <= 4 else 14)
    column = n * bh + (n - 1) * gap
    # vertical middle of the control center; the bot column always starts below the watchdog
    cy = max(262, 180 + column / 2)
    by0 = cy - column / 2
    H = int(max(by0 + n * (bh + gap), 360) + 24)
    parts, css = [], []

    def icon(name, x, y, colour=None, size=24):
        k = size / 24
        return (f'<g transform="translate({x},{y}) scale({k:.3f})" fill="none" stroke="{colour or c["text2"]}" '
                f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')

    def node(x, y, w, h, ic, title, subs, d, accent=False, lit=None, title_size=20):
        border = (f'stroke="{c["accent"]}" stroke-opacity=".7"' if accent else
                  f'stroke="{c["edge"]}" stroke-opacity="{float(c["edge_op"]) * 1.6:.2f}"')
        fill = c["housing"]
        out = [f'<g class="in" style="animation-delay:{d:.2f}s">',
               f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{fill}" {border} stroke-width="{1.5 if accent else 1}"/>']
        if accent:
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{c["accent"]}" opacity=".06"/>')
        ty = y + 34 if subs else y + h / 2 + 7
        out.append(icon(ic, x + 18, ty - 18, c["accent"] if accent else None))
        out.append(f'<text x="{x + 52}" y="{ty}" font-size="{title_size}" font-weight="500" fill="{c["text"]}">{escape(title)}</text>')
        for i, s in enumerate(subs):
            out.append(f'<text class="mono" x="{x + 18}" y="{ty + 26 + i * 20}" font-size="14" fill="{c["muted"]}">{escape(s)}</text>')
        if lit:
            out.append(f'<circle cx="{x + w - 20}" cy="{y + 20}" r="7.5" fill="{c["bg"]}" stroke="{c["edge"]}" stroke-opacity=".1"/>'
                       f'<circle class="lamp" style="animation-delay:{d + .6:.2f}s" cx="{x + w - 20}" cy="{y + 20}" r="4.5" fill="{c[lit]}"/>')
        out.append("</g>")
        return "".join(out)

    def wire(path, d, dashed=False, colour=None):
        if dashed:
            return (f'<path class="check" d="{path}" fill="none" stroke="{colour}" stroke-width="2" '
                    f'stroke-dasharray="6 7" stroke-linecap="round" opacity=".9"/>')
        return (f'<path class="draw" style="animation-delay:{d:.2f}s" d="{path}" fill="none" '
                f'stroke="{colour or c["line"]}" stroke-width="2"/>')

    def packet(path, dur, begin, colour=None, r=3.5):
        return (f'<circle class="run" r="{r}" fill="{colour or c["accent"]}" opacity="0">'
                f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/>'
                f'<animate attributeName="opacity" dur="{dur}s" begin="{begin}s" repeatCount="indefinite" '
                f'values="0;1;1;0" keyTimes="0;.12;.88;1"/></circle>')

    # quiet dot grid behind everything
    parts.append(f'<defs><pattern id="g" width="20" height="20" patternUnits="userSpaceOnUse">'
                 f'<circle cx="2" cy="2" r="1" fill="{c["line"]}" opacity=".55"/></pattern></defs>'
                 f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="16" fill="url(#g)"/>')

    # geometry
    vx, vw = 24, 190
    ccx, ccw, cch = 262, 240, 132
    ccy = cy - cch / 2
    dx, dw, dh, dy = 242, 280, 124, 16
    bx, bw = 566, 200
    gx, gw, gh = 804, 178, 72
    px, py, pw, ph = 804, 20, 178, 76
    warn = c["warn"]

    # wires (drawn first, under the nodes)
    parts.append(wire(f"M{vx + vw},{cy} L{ccx},{cy}", .3))
    parts.append(packet(f"M{vx + vw},{cy} L{ccx},{cy}", 1.8, 1.4))
    targets = {"desktop": cy - 52, "android": cy + 52}
    for i, b in enumerate(bots):
        y = by0 + i * (bh + gap) + bh / 2
        p = f"M{ccx + ccw},{cy} C{ccx + ccw + 36},{cy} {bx - 36},{y:.0f} {bx},{y:.0f}"
        parts.append(wire(p, .35 + i * .05))
        parts.append(packet(p, 2.2, 1.8 + i * .7))
        for tg in (("desktop", "android") if b.get("target") == "both" else (b.get("target", "desktop"),)):
            ty2 = targets[tg] + gh / 2 - 36
            q = f"M{bx + bw},{y:.0f} C{bx + bw + 24},{y:.0f} {gx - 24},{ty2 + 36:.0f} {gx},{ty2 + 36:.0f}"
            parts.append(wire(q, .5, colour=c["line"]))
            if not b.get("own"):
                parts.append(packet(q, 1.8, 2.6 + i * .5))
    # the watchdog checks (dashed, moving away from it): down to the control center and over to the bots
    dog_cc = f"M{dx + dw / 2 - 10},{dy + dh} L{dx + dw / 2 - 10},{ccy}"
    dog_bots = f"M{dx + dw},{dy + 92} C{bx + 40},{dy + 92} {bx + bw / 2},{dy + 104} {bx + bw / 2},{by0}"
    parts.append(wire(dog_cc, 0, True, warn))
    parts.append(wire(dog_bots, 0, True, warn))
    parts.append(f'<text class="mono in" style="animation-delay:.6s" x="{dx + dw / 2 + 2}" y="{(dy + dh + ccy) / 2 + 5:.0f}" '
                 f'font-size="14" fill="{warn}">{t["checks"]}</text>')
    parts.append(f'<text class="mono in" style="animation-delay:.6s" x="{bx + bw / 2 + 10}" y="{(dy + 104 + by0) / 2 + 12:.0f}" '
                 f'font-size="14" fill="{warn}">{t["checks"]}</text>')
    # push alert from the watchdog to the phone
    dog_phone = f"M{dx + dw},{dy + 40} L{px},{py + 38}"
    parts.append(wire(dog_phone, .55))
    parts.append(packet(dog_phone, 2.4, 3.2, warn))

    # nodes
    parts.append(node(vx, cy - 54, vw, 108, "vault", t["vault"], [t["vault1"], t["vault2"]], 0))
    parts.append(node(ccx, ccy, ccw, cch, "cc", t["cc"], [t["cc1"], t["cc2"]], .08, accent=True, lit="good", title_size=21))
    parts.append(node(dx, dy, dw, dh, "dog", t["dog"], [t["dog1"]], .14))
    # radar pulse around the watchdog eye
    parts.append(f'<circle class="ping" cx="{dx + 30}" cy="{dy + 28}" r="10" fill="none" stroke="{warn}" stroke-width="1.5"/>')
    for i, label in enumerate(t["levels"]):
        lx = dx + 38 + i * 68
        on, off = 10 + i * 15, 82
        css.append(f"@keyframes esc{i} {{ 0%, {on - 1}% {{ opacity: .18; }} {on}%, {off}% {{ opacity: 1; }} "
                   f"{off + 6}%, 100% {{ opacity: .18; }} }} .esc{i} {{ animation: esc{i} 9s linear 2s infinite; opacity: .18; }}")
        col = c["good"] if i < 2 else warn
        parts.append(f'<g class="in" style="animation-delay:{.3 + i * .05:.2f}s">'
                     f'<circle cx="{lx}" cy="{dy + 88}" r="7.5" fill="{c["bg"]}" stroke="{c["edge"]}" stroke-opacity=".1"/>'
                     f'<circle class="esc{i}" cx="{lx}" cy="{dy + 88}" r="4.5" fill="{col}"/>'
                     f'<text class="mono" x="{lx}" y="{dy + 113}" text-anchor="middle" font-size="13" fill="{c["muted"]}">{escape(label)}</text></g>')
    parts.append(node(px, py, pw, ph, "phone", t["phone"], [t["phone1"]], .2))
    for i, b in enumerate(bots):
        y = by0 + i * (bh + gap)
        parts.append(node(bx, y, bw, bh, "bot", b["name"], [], .2 + i * .05, title_size=18)
                     .replace(f'y="{y + bh / 2 + 7}"', f'y="{y + 30}"', 1))
        parts.append(f'<text class="mono in" style="animation-delay:{.2 + i * .05:.2f}s" x="{bx + 52}" y="{y + 50}" '
                     f'font-size="13" fill="{c["muted"]}">{escape(b.get("sub", ""))}</text>')
    parts.append(node(gx, targets["desktop"] - gh / 2, gw, gh, "desktop", t["desktop"], [t["desktop1"]], .3, title_size=17))
    parts.append(node(gx, targets["android"] - gh / 2, gw, gh, "android", t["android"], [t["android1"]], .34, title_size=17))

    css.append("@keyframes march { to { stroke-dashoffset: -26; } } .check { animation: march 1.1s linear infinite; }")
    css.append("@keyframes ping { 0% { r: 10px; opacity: .9; } 100% { r: 30px; opacity: 0; } } "
               ".ping { animation: ping 2.6s ease-out 1s infinite; opacity: 0; }")
    css.append("@media (prefers-reduced-motion: reduce) { .check, .ping, " + ", ".join(f".esc{i}" for i in range(4))
               + " { animation: none; } .ping { display: none; } " + ", ".join(f".esc{i}" for i in range(4)) + " { opacity: 1; } }")

    base = f"""
  text {{ font-family: {SANS}; }}
  .mono {{ font-family: {MONO}; }}
  .in {{ opacity: 0; animation: in .7s {EASE} forwards; }}
  .lamp {{ opacity: 0; animation: lamp .6s {EASE} forwards; }}
  .draw {{ stroke-dasharray: 1000; stroke-dashoffset: 1000; animation: draw 1.4s {EASE} forwards; }}
  @keyframes in {{ from {{ opacity: 0; transform: translateY(6px); }} to {{ opacity: 1; transform: none; }} }}
  @keyframes lamp {{ 0% {{ opacity: 0; }} 60% {{ opacity: 1; }} 75% {{ opacity: .55; }} 100% {{ opacity: 1; }} }}
  @keyframes draw {{ to {{ stroke-dashoffset: 0; }} }}
  @media (prefers-reduced-motion: reduce) {{
    .in, .lamp {{ animation: none; opacity: 1; }}
    .draw {{ animation: none; stroke-dashoffset: 0; }}
    .run {{ display: none; }}
  }}
  {" ".join(css)}"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="{escape(t["label"])}">\n  <style>{base}\n  </style>\n'
            f'  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{c["bg"]}" stroke="{c["edge"]}" '
            f'stroke-opacity="{c["edge_op"]}"/>\n  ' + "\n  ".join(parts) + "\n</svg>\n")
