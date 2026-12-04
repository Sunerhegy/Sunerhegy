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
    """Name, motto and one quiet line of live data on the left; the black rose (tools/rose.py) grows and blooms on the right."""
    W, H = 800, 270
    x0 = 36
    n = len(projects)
    releases = sum(1 for p in projects if p.get("release"))
    pushed = max((p.get("pushed") or "" for p in projects), default="")
    facts = [f"{n} public repo{'' if n == 1 else 's'}"]
    if releases:
        facts.append(f"{releases} release{'' if releases == 1 else 's'}")
    if pushed:
        facts.append(f"updated {ago(pushed)}")
    line = "  ·  ".join(facts)
    rose = ""
    grow, loop = ASSETS / "rose-grow.webp", ASSETS / "rose-loop.webp"   # made by tools/rose.py
    if grow.exists() and loop.exists():
        g64 = base64.b64encode(grow.read_bytes()).decode()
        l64 = base64.b64encode(loop.read_bytes()).decode()
        rw = 262                                            # rose size in the header
        gn, cols, ln = 48, 8, 24                            # growth frames, columns of the growth sheet, loop frames
        rows = -(-gn // cols)
        gs = 6.0                                            # seconds from the ground to full bloom, played once
        rx, ry = W - rw - 10, (H - rw) / 2
        rose = f"""<defs><clipPath id="rosebox"><rect x="{rx:.0f}" y="{ry:.0f}" width="{rw}" height="{rw}"/></clipPath></defs>
  <style>
    .rgy {{ animation: rgy {gs}s steps({rows}) forwards; }} @keyframes rgy {{ to {{ transform: translateY(-{rows * rw}px); }} }}
    .rgx {{ animation: rgx {gs / rows}s steps({cols}) {rows} forwards; }} @keyframes rgx {{ to {{ transform: translateX(-{cols * rw}px); }} }}
    .rgrow {{ animation: rhide .01s linear {gs}s forwards; }} @keyframes rhide {{ to {{ opacity: 0; }} }}
    .rloop {{ opacity: 0; animation: rshow .01s linear {gs}s forwards; }} @keyframes rshow {{ to {{ opacity: 1; }} }}
    .rplay {{ animation: rplay {ln / 10}s steps({ln}) {gs}s infinite; }} @keyframes rplay {{ to {{ transform: translateX(-{ln * rw}px); }} }}
    @media (prefers-reduced-motion: reduce) {{ .rgrow {{ display: none; }} .rloop {{ opacity: 1; animation: none; }} .rplay {{ animation: none; }} }}
  </style>
  <g clip-path="url(#rosebox)">
    <g class="rgrow"><g class="rgy"><image class="rgx" href="data:image/webp;base64,{g64}" x="{rx:.0f}" y="{ry:.0f}" width="{cols * rw}" height="{rows * rw}"/></g></g>
    <g class="rloop"><image class="rplay" href="data:image/webp;base64,{l64}" x="{rx:.0f}" y="{ry:.0f}" width="{ln * rw}" height="{rw}"/></g>
  </g>"""
    body = f"""  {rose}
  <text class="mono in" x="{x0}" y="58" font-size="16" fill="{c['muted']}">github.com/{USER}</text>
  <text class="in" style="animation-delay:.15s" x="{x0 - 3}" y="128" font-size="60" font-weight="500" fill="{c['text']}">{USER}</text>
  <text class="in" style="animation-delay:.3s" x="{x0}" y="166" font-size="23" fill="{c['text2']}">Don't play. Manage your games.</text>
  <text class="mono in" style="animation-delay:.45s" x="{x0}" y="196" font-size="17" fill="{c['accent']}">100% vibe coded</text>
  <g class="in" style="animation-delay:.6s">{lamp(c, x0 + 6, 228, c['good'] if n else None, 1.0, 4.5)}</g>
  <text class="mono in" style="animation-delay:.6s" x="{x0 + 24}" y="233" font-size="15" fill="{c['muted']}">{escape(line)}</text>"""
    return frame(c, W, H, body, f"{USER} – {line} – 100% vibe coded")


# --------------------------------------------------------------------------- project rows
def card_svg(c: dict, p: dict, index: int) -> str:
    """One compact row per project: lamp, name, status, one sentence, live data. Details are in the repo."""
    W, H = 800, 148
    d = 0.1 * index
    status = str(p.get("status", "active"))
    meta = [x for x in (p.get("language"), f"★ {p.get('stars', 0)}", f"updated {ago(p.get('pushed'))}" if p.get("pushed") else "") if x]
    rows = [f'<g class="in" style="animation-delay:{d:.2f}s">{lamp(c, 42, 44, c[STATUS.get(status, "good")], d + 0.5)}</g>',
            f'<text class="in" style="animation-delay:{d:.2f}s" x="66" y="53" font-size="25" font-weight="500" fill="{c["text"]}">'
            f'{escape(wrap(p.get("name", ""), 34, 1)[0])}</text>',
            f'<text class="mono in" style="animation-delay:{d:.2f}s" x="{W - 32}" y="51" text-anchor="end" font-size="15" fill="{c["muted"]}">{escape(status)}</text>',
            f'<text class="in" style="animation-delay:{d + 0.08:.2f}s" x="32" y="92" font-size="19" fill="{c["text2"]}">'
            f'{escape(wrap(p.get("tagline", ""), 66, 1)[0])}</text>',
            f'<text class="mono in" style="animation-delay:{d + 0.14:.2f}s" x="32" y="{H - 22}" font-size="15" fill="{c["muted"]}">{escape(" · ".join(meta))}</text>']
    if p.get("release"):
        rows.append(f'<text class="mono in" style="animation-delay:{d + 0.14:.2f}s" x="{W - 32}" y="{H - 22}" text-anchor="end" font-size="15" fill="{c["accent"]}">{escape(p["release"])}</text>')
    return frame(c, W, H, "  " + "\n  ".join(rows), p.get("name", ""))


# --------------------------------------------------------------------------- how it works
# Short and correct: the watchdog CHECKS, it is not in the data path. Details live in each project's README.
from architecture import arch_svg  # noqa: E402

HOW_BULLETS = [
    "**Control Center** installs, starts and configures every bot. Bots send state, live image and logs over WebSocket.",
    "**Watchdog** runs as its own service and checks the control center and every bot every 90 seconds. "
    "Stuck or looping bots get one fix at a time: retry, restart, push alert, then a human.",
    "**Vault** holds settings, accounts and logs as plain files. Everything runs locally.",
]


def diagram_bots(projects: list[dict]) -> list[dict]:
    """Public bots for the diagram (project.yml: platform desktop|android, diagram_sub)."""
    out = []
    for p in projects:
        if p.get("category") != "game-automation" or p["repo"].lower() == "bot-control-center":
            continue
        tech = " · ".join(tech_name(t) for t in (p.get("tech") or [])[:2])
        out.append({"name": str(p.get("name", "")).removesuffix(" Bot")[:16], "sub": str(p.get("diagram_sub") or tech)[:22],
                    "target": str(p.get("platform") or "desktop")})
    return out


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
    write_both("hero", lambda c: hero_svg(THEMES["dark"], projects))  # dark card in both themes, the rose needs it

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
        bots = diagram_bots(projects)
        write_both("how-it-works", lambda c: arch_svg(c, bots))
        how_block = ("## How it works\n\n" + picture("how-it-works", "How it works: the control center reads the vault "
                     "and runs the bots, a separate watchdog checks the control center and every bot") + "\n\n"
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
