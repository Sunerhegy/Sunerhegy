"""Builds the living parts of the profile README: header, project rows and recent activity.

Only real data is shown, nothing is announced in advance:
  - every public repo of the account (except forks and this profile repo) becomes a project row,
    with details from its own .sunerhegy/project.yml and live data from the GitHub API
  - recent activity = releases and pushes in those public repos
  - the Projects and Recent activity sections only appear once there is something to show
  - projects/config.yml holds category titles and optional profile links (shown once there are any)

Every graphic is written twice, for GitHub's dark and light theme (<name>.svg and <name>-light.svg).
Type sizes are chosen so the graphics stay readable when GitHub scales them down on phones.

Run locally:  python tools/build_projects.py      (the GitHub Action runs it daily and after pushes)
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
USER = os.environ.get("PROFILE_USER", "Sunerhegy")
ASSETS = ROOT / "assets"
CARDS = ASSETS / "cards"
README = ROOT / "README.md"
MARK = {k: (f"<!-- {k}:START -->", f"<!-- {k}:END -->") for k in ("LINKS", "PROJECTS", "HOW", "ACTIVITY")}

# Graphite neutrals, one muted accent, toned status colours (same as the Bot Control Center)
THEMES = {
    "dark": dict(bg="#19191b", housing="#141415", line="#333336", unlit="#2a2a2d", text="#ededed", text2="#a1a1a6",
                 muted="#85858b", faint="#626268", accent="#6fb9e2", good="#7cc59a", warn="#e0b860", edge="#ededed", edge_op=".08"),
    "light": dict(bg="#ffffff", housing="#f1f1f2", line="#d4d4d8", unlit="#e7e7ea", text="#19191b", text2="#4b4b50",
                  muted="#6b6b72", faint="#9b9ba1", accent="#2f86bf", good="#2f9461", warn="#a97c10", edge="#19191b", edge_op=".1"),
}
SANS = "'Segoe UI Variable Text','Segoe UI',-apple-system,BlinkMacSystemFont,Inter,'Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Code','SF Mono',Consolas,Menlo,'Liberation Mono',monospace"
EASE = "cubic-bezier(0.22,1,0.36,1)"
STATUS = {"active": "good", "beta": "warn", "experimental": "warn", "paused": "faint", "archived": "faint"}
# Short tech ids from project.yml -> display names (same list as _werkzeug/banner.py)
TECH_NAMES = {"ts": "TypeScript", "typescript": "TypeScript", "js": "JavaScript", "py": "Python", "python": "Python",
              "react": "React", "electron": "Electron", "nodejs": "Node.js", "node": "Node.js", "opencv": "OpenCV",
              "pytorch": "PyTorch", "vite": "Vite", "tailwind": "Tailwind", "obsidian": "Obsidian", "cs": "C#",
              "cpp": "C++", "powershell": "PowerShell", "html": "HTML", "css": "CSS", "rust": "Rust", "go": "Go",
              "windows": "Windows", "adb": "ADB", "ocr": "OCR", "numpy": "NumPy"}


def tech_name(t: str) -> str:
    return TECH_NAMES.get(str(t).strip().lower(), str(t).strip())

BASE_CSS = f"""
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
  }}"""


# --------------------------------------------------------------------------- data
def api(path: str):
    req = urllib.request.Request(f"https://api.github.com{path}", headers={
        "Accept": "application/vnd.github+json", "User-Agent": "profile-builder"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def public_projects() -> list[dict]:
    repos = api(f"/users/{USER}/repos?per_page=100&type=owner&sort=pushed") or []
    out = []
    for r in repos:
        if r["fork"] or r["private"] or r["name"].lower() == USER.lower():
            continue
        card = {}
        f = api(f"/repos/{USER}/{r['name']}/contents/.sunerhegy/project.yml")
        if f and f.get("content"):
            try:
                card = yaml.safe_load(base64.b64decode(f["content"]).decode("utf-8")) or {}
            except yaml.YAMLError:
                card = {}
        rel = api(f"/repos/{USER}/{r['name']}/releases/latest")
        card.setdefault("name", r["name"].replace("-", " ").title())
        card.setdefault("tagline", r.get("description") or "")
        card.setdefault("category", "other")
        card.setdefault("status", "archived" if r.get("archived") else "active")
        card.update({
            "slug": r["name"].lower(), "repo": r["name"], "url": r["html_url"],
            "stars": r.get("stargazers_count", 0), "language": r.get("language") or "",
            "pushed": r.get("pushed_at"), "release": (rel or {}).get("tag_name", ""),
        })
        out.append(card)
    return out


def recent_activity(projects: list[dict], limit: int = 8) -> list[tuple[str, str]]:
    """(date, markdown line) for releases and pushes in public project repos, newest first."""
    names = {p["repo"].lower(): p for p in projects}
    if not names:
        return []
    items = []
    for e in api(f"/users/{USER}/events/public?per_page=100") or []:
        repo = e.get("repo", {}).get("name", "").split("/")[-1]
        p = names.get(repo.lower())
        if not p:
            continue
        day = e.get("created_at", "")[:10]
        if e["type"] == "ReleaseEvent" and e["payload"].get("action") == "published":
            rel = e["payload"]["release"]
            items.append((day, f"[{p['name']} {rel['tag_name']}]({rel['html_url']}) released"))
        elif e["type"] == "PushEvent":
            n = e["payload"].get("size") or len(e["payload"].get("commits") or []) or 1
            items.append((day, f"{n} commit{'s' if n != 1 else ''} to [{p['name']}]({p['url']})"))
        elif e["type"] == "CreateEvent" and e["payload"].get("ref_type") == "repository":
            items.append((day, f"[{p['name']}]({p['url']}) went public"))
    seen, out = set(), []
    for day, line in sorted(items, key=lambda x: x[0], reverse=True):
        key = (day, re.sub(r"^\d+ commits? to ", "commits to ", line))
        if key not in seen:
            seen.add(key)
            out.append((day, line))
    return out[:limit]


# --------------------------------------------------------------------------- helpers
def wrap(text: str, width: int, lines: int) -> list[str]:
    words, out, cur = str(text).split(), [], ""
    for w in words:
        if len(cur) + len(w) + (1 if cur else 0) <= width:
            cur = f"{cur} {w}".strip()
        else:
            out.append(cur)
            cur = w
    if cur:
        out.append(cur)
    if len(out) > lines:
        out = out[:lines]
        out[-1] = out[-1][: width - 1].rstrip() + "…"
    return out


def ago(iso: str | None) -> str:
    if not iso:
        return ""
    d = datetime.now(timezone.utc) - datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.days >= 30:
        return f"{d.days // 30} mo ago"
    if d.days >= 1:
        return f"{d.days} d ago"
    h = d.seconds // 3600
    return f"{h} h ago" if h else "just now"


def lamp(c: dict, cx: float, cy: float, colour: str | None, delay: float = 0.0, r: float = 6.0) -> str:
    """Signal lamp: housing plus lit or unlit glass."""
    housing = (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 3:.1f}" fill="{c["housing"]}" '
               f'stroke="{c["edge"]}" stroke-opacity=".1"/>')
    if not colour:
        return housing + f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{c["unlit"]}"/>'
    return housing + (f'<circle class="lamp" style="animation-delay:{delay:.2f}s" cx="{cx:.1f}" cy="{cy:.1f}" '
                      f'r="{r:.1f}" fill="{colour}"/>')


def frame(c: dict, W: int, H: int, body: str, label: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">
  <style>{BASE_CSS}
  </style>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{c['bg']}" stroke="{c['edge']}" stroke-opacity="{c['edge_op']}"/>
{body}
</svg>
"""


# --------------------------------------------------------------------------- header
def hero_svg(c: dict, projects: list[dict]) -> str:
    W, H = 800, 270
    n = len(projects)
    x0, x1, ty = 36, W - 36, 226
    ticks = "".join(f'<line class="in" style="animation-delay:{0.25 + i * 0.05:.2f}s" x1="{x}" y1="{ty - 5}" x2="{x}" y2="{ty + 5}" '
                    f'stroke="{c["line"]}" stroke-width="2"/>' for i, x in enumerate(range(x0, x1 + 1, 91)))
    track = f'<line class="draw" x1="{x0}" y1="{ty}" x2="{x1}" y2="{ty}" stroke="{c["line"]}" stroke-width="2"/>{ticks}'
    stations = []
    if n:
        span = x1 - x0 - 200  # keep the slug labels inside the panel
        for i, p in enumerate(projects):
            x = x0 + 100 + (span * i / (n - 1) if n > 1 else span / 2)
            stations.append(lamp(c, x, ty, c[STATUS.get(str(p.get("status")), "good")], 1.2 + i * 0.15))
            stations.append(f'<text class="mono in" style="animation-delay:{1.3 + i * 0.15:.2f}s" x="{x:.1f}" y="{ty + 30}" '
                            f'text-anchor="middle" font-size="14" fill="{c["muted"]}">{escape(p["slug"][:20])}</text>')
    count = f"{n} public repo{'' if n == 1 else 's'}"
    # one small light runs along the track, slowly, like a train on a signal-box panel
    runner = (f'<circle class="run" r="3" fill="{c["accent"]}" opacity="0">'
              f'<animateMotion dur="9s" begin="1.6s" repeatCount="indefinite" path="M{x0},{ty} L{x1},{ty}"/>'
              f'<animate attributeName="opacity" dur="9s" begin="1.6s" repeatCount="indefinite" '
              f'values="0;.9;.9;0" keyTimes="0;.08;.9;1"/></circle>')
    body = f"""  <text class="mono in" x="{x0}" y="58" font-size="16" fill="{c['muted']}">github.com/{USER}</text>
  <g class="in" style="animation-delay:.08s">{lamp(c, x1 - len(count) * 9.6 - 22, 52.5, c['good'] if n else None, 1.0)}</g>
  <text class="mono in" style="animation-delay:.08s" x="{x1}" y="58" text-anchor="end" font-size="16" fill="{c['text2']}">{count}</text>
  <text class="in" style="animation-delay:.15s" x="{x0 - 3}" y="128" font-size="60" font-weight="500" fill="{c['text']}">{USER}</text>
  <text class="in" style="animation-delay:.3s" x="{x0}" y="166" font-size="23" fill="{c['text2']}">Don't play. Manage your games.</text>
  <text class="mono in" style="animation-delay:.45s" x="{x0}" y="196" font-size="17" fill="{c['accent']}">100% vibe coded</text>
  {track}
  {''.join(stations)}
  {runner}"""
    return frame(c, W, H, body, f"{USER} – {count} – 100% vibe coded")


# --------------------------------------------------------------------------- project rows
def card_svg(c: dict, p: dict, index: int) -> str:
    """One wide row per project, readable on phones: lamp, name, status, one sentence, highlights, live data."""
    W, H = 800, 196
    d = 0.1 * index
    status = str(p.get("status", "active"))
    highlights = [str(h) for h in (p.get("highlights") or []) if str(h).strip()][:3]
    meta = [x for x in (p.get("language"), f"★ {p.get('stars', 0)}", f"updated {ago(p.get('pushed'))}" if p.get("pushed") else "") if x]
    rows = [f'<g class="in" style="animation-delay:{d:.2f}s">{lamp(c, 42, 46, c[STATUS.get(status, "good")], d + 0.5)}</g>',
            f'<text class="in" style="animation-delay:{d:.2f}s" x="66" y="55" font-size="26" font-weight="500" fill="{c["text"]}">'
            f'{escape(wrap(p.get("name", ""), 34, 1)[0])}</text>',
            f'<text class="mono in" style="animation-delay:{d:.2f}s" x="{W - 32}" y="53" text-anchor="end" font-size="15" fill="{c["muted"]}">{escape(status)}</text>',
            f'<text class="in" style="animation-delay:{d + 0.08:.2f}s" x="32" y="98" font-size="19" fill="{c["text2"]}">'
            f'{escape(wrap(p.get("tagline", ""), 66, 1)[0])}</text>']
    if highlights:
        rows.append(f'<text class="in" style="animation-delay:{d + 0.14:.2f}s" x="32" y="130" font-size="16" fill="{c["muted"]}">'
                    f'{escape(wrap("  ·  ".join(highlights), 84, 1)[0])}</text>')
    rows.append(f'<line x1="32" y1="{H - 44}" x2="{W - 32}" y2="{H - 44}" stroke="{c["edge"]}" stroke-opacity="{c["edge_op"]}"/>')
    rows.append(f'<text class="mono in" style="animation-delay:{d + 0.2:.2f}s" x="32" y="{H - 18}" font-size="15" fill="{c["muted"]}">{escape(" · ".join(meta))}</text>')
    if p.get("release"):
        rows.append(f'<text class="mono in" style="animation-delay:{d + 0.2:.2f}s" x="{W - 32}" y="{H - 18}" text-anchor="end" font-size="15" fill="{c["accent"]}">{escape(p["release"])}</text>')
    return frame(c, W, H, "  " + "\n  ".join(rows), p.get("name", ""))


# --------------------------------------------------------------------------- how it works
# Only facts from the published READMEs of bot-control-center and shellshock-live-bot.
HOW_STEPS = [("Capture", "PrintWindow"), ("Detect", "OpenCV"), ("Read", "Windows OCR"),
             ("Decide", "NumPy physics"), ("Act", "mouse · keys"), ("Learn", "recalibrate")]
HOW_LEVELS = [("retry", "good"), ("restart", "good"), ("push", "warn"), ("you", "warn")]
HOW_BULLETS = [
    "**Bots** watch the game, read it and decide. Each one sends its state, live image and logs to the hub over WebSocket.",
    "**The app** starts, stops and configures every bot from one window. It knows no game: each bot describes itself in its own YAML files.",
    "**The watchdog** checks heartbeats and logs. A local Ollama model escalates in four steps: retry, restart, push alert, hand over to a human.",
    "**The vault** is a plain folder that Obsidian can open, with each bot's settings, accounts and logs. No cloud, no account.",
]


def how_svg(c: dict) -> str:
    """System diagram (bots -> hub -> app, watchdog, vault) and the loop inside one bot, quietly animated."""
    W, H = 800, 448

    def box(x, y, w, h, title, sub, d, lit=None):
        out = (f'<g class="in" style="animation-delay:{d:.2f}s"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" '
               f'fill="{c["housing"]}" stroke="{c["edge"]}" stroke-opacity="{c["edge_op"]}"/>'
               f'<text x="{x + 18}" y="{y + h / 2 - 4:.0f}" font-size="20" font-weight="500" fill="{c["text"]}">{title}</text>'
               f'<text class="mono" x="{x + 18}" y="{y + h / 2 + 20:.0f}" font-size="15" fill="{c["muted"]}">{escape(sub)}</text>')
        if lit:
            out += lamp(c, x + w - 22, y + 22, c[lit], d + 0.6, 4.5)
        return out + "</g>"

    def wire(path, d):
        return (f'<path class="draw" style="animation-delay:{d:.2f}s" d="{path}" fill="none" '
                f'stroke="{c["line"]}" stroke-width="2"/>')

    def packet(path, dur, begin, colour=None):
        return (f'<circle class="run" r="3.5" fill="{colour or c["accent"]}" opacity="0">'
                f'<animateMotion dur="{dur}s" begin="{begin}s" repeatCount="indefinite" path="{path}"/>'
                f'<animate attributeName="opacity" dur="{dur}s" begin="{begin}s" repeatCount="indefinite" '
                f'values="0;1;1;0" keyTimes="0;.15;.85;1"/></circle>')

    p_bot1 = "M242,64 C272,64 270,92 300,92"
    p_bot2 = "M242,148 C272,148 270,120 300,120"
    p_vault = "M242,232 L262,232 Q272,232 272,222 L272,150 Q272,140 282,140 L300,140"
    p_app = "M500,106 L558,106"
    p_dog = "M400,148 L400,196"
    parts = [
        wire(p_bot1, .3), wire(p_bot2, .35), wire(p_vault, .4), wire(p_app, .45), wire(p_dog, .5),
        box(32, 32, 210, 64, "ShellShock bot", "Python · Steam", 0, "good"),
        box(32, 116, 210, 64, "Your bot", "npm run new-bot", .06),
        box(32, 200, 210, 64, "Vault", "plain files", .12),
        box(300, 64, 200, 84, "Hub", "Node.js · WebSocket", .18, "good"),
        box(558, 64, 210, 84, "App", "React · Electron", .24),
        box(300, 196, 468, 72, "Watchdog", "local Ollama model", .3),
        packet(p_bot1, 2.6, 1.6), packet(p_bot2, 2.6, 2.9), packet(p_app, 1.6, 2.2), packet(p_app, 1.6, 3.5),
        packet(p_dog, 2.2, 2.6, c["good"]),
    ]
    # watchdog escalation: the four lamps light up one after another, then the cycle starts again
    css = []
    for i, (label, col) in enumerate(HOW_LEVELS):
        x = 538 + i * 60
        on, off = 10 + i * 15, 82
        css.append(f"@keyframes esc{i} {{ 0%, {on - 1}% {{ opacity: .18; }} {on}%, {off}% {{ opacity: 1; }} {off + 6}%, 100% {{ opacity: .18; }} }}"
                   f" .esc{i} {{ animation: esc{i} 9s linear 2s infinite; opacity: .18; }}")
        parts.append(f'<g class="in" style="animation-delay:{.36 + i * .05:.2f}s">'
                     f'<circle cx="{x}" cy="222" r="9" fill="{c["bg"]}" stroke="{c["edge"]}" stroke-opacity=".1"/>'
                     f'<circle class="esc{i}" cx="{x}" cy="222" r="6" fill="{c[col]}"/>'
                     f'<text class="mono" x="{x}" y="254" text-anchor="middle" font-size="14" fill="{c["muted"]}">{label}</text></g>')
    # inside one bot: six steps on a track, a light runs along and each lamp glows as it passes
    ty, x0, x1 = 362, 32, W - 32
    parts.append(f'<line x1="{x0}" y1="300" x2="{x1}" y2="300" stroke="{c["edge"]}" stroke-opacity="{c["edge_op"]}"/>')
    parts.append(f'<text class="mono in" style="animation-delay:.5s" x="{x0}" y="334" font-size="15" fill="{c["muted"]}">inside the ShellShock bot</text>')
    parts.append(f'<line class="draw" style="animation-delay:.6s" x1="{x0}" y1="{ty}" x2="{x1}" y2="{ty}" stroke="{c["line"]}" stroke-width="2"/>')
    n = len(HOW_STEPS)
    css.append("@keyframes pass { 0%, 100% { opacity: .3; } 6%, 18% { opacity: 1; } 30% { opacity: .3; } }")
    for i, (name, sub) in enumerate(HOW_STEPS):
        x = 92 + i * (616 / (n - 1))
        css.append(f".pass{i} {{ animation: pass 6s linear {2 + i:.0f}s infinite; opacity: .3; }}")
        parts.append(f'<g class="in" style="animation-delay:{.7 + i * .06:.2f}s">'
                     f'<circle cx="{x:.1f}" cy="{ty}" r="9" fill="{c["housing"]}" stroke="{c["edge"]}" stroke-opacity=".1"/>'
                     f'<circle class="pass{i}" cx="{x:.1f}" cy="{ty}" r="6" fill="{c["accent"]}"/>'
                     f'<text x="{x:.1f}" y="{ty + 38}" text-anchor="middle" font-size="18" font-weight="500" fill="{c["text"]}">{name}</text>'
                     f'<text class="mono" x="{x:.1f}" y="{ty + 62}" text-anchor="middle" font-size="14" fill="{c["muted"]}">{escape(sub)}</text></g>')
    parts.append(packet(f"M{x0},{ty} L{x1},{ty}", 6, 1.6))
    css.append("@media (prefers-reduced-motion: reduce) { " + ", ".join(
        [f".esc{i}" for i in range(len(HOW_LEVELS))] + [f".pass{i}" for i in range(n)]) + " { animation: none; opacity: 1; } }")
    body = "  <style>" + " ".join(css) + "</style>\n  " + "\n  ".join(parts)
    return frame(c, W, H, body, "How it works: bots report to the hub, the app controls them, a watchdog supervises, "
                                "the vault stores everything; inside a bot: capture, detect, read, decide, act, learn")


# --------------------------------------------------------------------------- README
def picture(name: str, alt: str) -> str:
    return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="./assets/{name}.svg" />\n'
            f'  <img src="./assets/{name}-light.svg" alt="{escape(alt)}" width="100%" />\n</picture>')


def write_both(name: str, make) -> None:
    for theme, suffix in (("dark", ""), ("light", "-light")):
        path = ASSETS / f"{name}{suffix}.svg"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(make(THEMES[theme]), encoding="utf-8", newline="\n")


def replace_block(text: str, key: str, content: str) -> str:
    start, end = MARK[key]
    block = f"{start}\n{content}{end}" if content else f"{start}\n{end}"
    return re.sub(re.escape(start) + r".*?" + re.escape(end), lambda _: block, text, flags=re.S)


def main() -> None:
    cfg = yaml.safe_load((ROOT / "projects" / "config.yml").read_text(encoding="utf-8")) or {}
    try:
        projects = public_projects()
        activity = recent_activity(projects)
    except Exception as e:  # network trouble must never break the profile – keep the last build
        print("GitHub API unavailable, nothing changed:", e)
        return
    projects.sort(key=lambda p: (p.get("order", 99), p.get("name", "")))

    CARDS.mkdir(parents=True, exist_ok=True)
    keep = {p["slug"] for p in projects}
    for old in CARDS.glob("*.svg"):
        if old.stem.removesuffix("-light") not in keep:
            old.unlink()
    write_both("hero", lambda c: hero_svg(c, projects))

    parts = []
    if projects:
        parts.append("## Projects\n")
        titles = {k["id"]: k["title"] for k in cfg.get("categories", [])}
        cats = [k for k in list(titles) + sorted({p.get("category", "other") for p in projects} - set(titles))
                if any(p.get("category", "other") == k for p in projects)]
        index = 0
        for cat in cats:
            if len(cats) > 1:
                parts.append(f"### {titles.get(cat, cat.replace('-', ' ').capitalize())}\n")
            for p in (p for p in projects if p.get("category", "other") == cat):
                write_both(f"cards/{p['slug']}", lambda c, p=p, idx=index: card_svg(c, p, idx))
                index += 1
                parts.append(f'<a href="{p["url"]}">\n' + picture(f"cards/{p['slug']}", p.get("name", "")) + "\n</a>\n")
                # real product screenshot from the project repo (project.yml: showcase: .sunerhegy/showcase.png)
                shot = str(p.get("showcase") or "").strip().removeprefix("./")
                if re.fullmatch(r"[\w.-]+(/[\w.-]+)*\.(png|jpe?g|webp|gif)", shot) and ".." not in shot:
                    parts.append(f'<a href="{p["url"]}"><img src="https://raw.githubusercontent.com/{USER}/{p["repo"]}/HEAD/{shot}" '
                                 f'alt="{escape(str(p.get("showcase_alt") or p.get("name", "") + " screenshot"))}" width="100%" /></a>\n')
        tech = []
        for p in projects:
            for t in [p.get("language"), *(p.get("tech") or [])]:
                if t and tech_name(t).lower() not in {x.lower() for x in tech}:
                    tech.append(tech_name(t))
        if tech:
            parts.append(f"<sub>Built with {escape(' · '.join(tech))}</sub>\n")

    links = [l for l in (cfg.get("links") or []) if l.get("url") and l.get("label")]
    link_block = ('<p align="center"><samp>\n  ' + " ·\n  ".join(f'<a href="{escape(l["url"])}">{escape(l["label"])}</a>' for l in links)
                  + "\n</samp></p>\n") if links else ""
    act_block = ("## Recent activity\n\n" + "\n".join(f"- {line} <sub>{day}</sub>" for day, line in activity) + "\n") if activity else ""

    how_block = ""
    if any(p["repo"].lower() == "bot-control-center" for p in projects):  # explain the system once it is public
        write_both("how-it-works", how_svg)
        how_block = ("## How it works\n\n" + picture("how-it-works", "How the bots work: bots report to the hub, "
                     "the app controls them, a watchdog supervises, the vault stores everything") + "\n\n"
                     + "\n".join(f"- {b}" for b in HOW_BULLETS) + "\n")

    text = README.read_text(encoding="utf-8")
    if MARK["HOW"][0] not in text:
        text = text.replace(MARK["PROJECTS"][1], MARK["PROJECTS"][1] + "\n\n" + "\n".join(MARK["HOW"]), 1)
    new = replace_block(text, "PROJECTS", "\n".join(parts))
    new = replace_block(new, "HOW", how_block)
    new = replace_block(new, "LINKS", link_block)
    new = replace_block(new, "ACTIVITY", act_block)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
    print(f"public projects: {len(projects)} · activity: {len(activity)}")


if __name__ == "__main__":
    main()
