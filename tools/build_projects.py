"""Builds the profile header, the project cards and the README section between the markers.

Only repositories that are public on GitHub are shown. Nothing is listed in advance:
  - every public repo of the account (except forks and this profile repo) becomes a card
  - its own .sunerhegy/project.yml adds name, tagline, highlights, tech and category
  - live data (language, stars, last push, latest release) comes from the GitHub API
  - projects/config.yml only holds the category titles

The header (assets/hero.svg) shows the real number of public repositories as lamps on a track.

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
START, END = "<!-- PROJECTS:START -->", "<!-- PROJECTS:END -->"

# Palette: graphite neutrals, one muted accent, toned status colours (same as the Bot Control Center)
BG, LINE = "#19191b", "#333336"
TEXT, TEXT2, MUTED, FAINT = "#ededed", "#a1a1a6", "#85858b", "#626268"
ACCENT, GOOD, WARN = "#6fb9e2", "#7cc59a", "#e0b860"
SANS = "'Segoe UI Variable Text','Segoe UI',-apple-system,BlinkMacSystemFont,Inter,'Helvetica Neue',Arial,sans-serif"
MONO = "'Cascadia Code','SF Mono',Consolas,Menlo,'Liberation Mono',monospace"
EASE = "cubic-bezier(0.22,1,0.36,1)"

STATUS = {  # status -> (label, lamp colour)
    "active": ("active", GOOD),
    "beta": ("beta", WARN),
    "experimental": ("experimental", WARN),
    "paused": ("paused", FAINT),
    "archived": ("archived", FAINT),
}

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


# --------------------------------------------------------------------------- GitHub API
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
            "slug": r["name"].lower(), "url": r["html_url"],
            "stars": r.get("stargazers_count", 0), "language": r.get("language") or "",
            "pushed": r.get("pushed_at"), "release": (rel or {}).get("tag_name", ""),
        })
        out.append(card)
    return out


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


def lamp(cx: float, cy: float, colour: str | None, delay: float = 0.0, r: float = 4.5) -> str:
    """Signal lamp: dark housing, lit or unlit glass."""
    housing = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.5:.1f}" fill="#141415" stroke="{TEXT}" stroke-opacity=".1"/>'
    if not colour:
        return housing + f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{LINE}"/>'
    return housing + (f'<circle class="lamp" style="animation-delay:{delay:.2f}s" cx="{cx:.1f}" cy="{cy:.1f}" '
                      f'r="{r:.1f}" fill="{colour}"/>')


def frame(W: int, H: int, body: str, label: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{escape(label)}">
  <style>{BASE_CSS}
  </style>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{BG}" stroke="{TEXT}" stroke-opacity=".08"/>
{body}
</svg>
"""


# --------------------------------------------------------------------------- header
def hero_svg(projects: list[dict]) -> str:
    W, H = 1000, 240
    n = len(projects)
    x0, x1, ty = 40, W - 40, 196
    ticks = "".join(f'<line class="in" style="animation-delay:{0.25 + i * 0.05:.2f}s" x1="{x}" y1="{ty - 4}" x2="{x}" y2="{ty + 4}" '
                    f'stroke="{LINE}" stroke-width="1.5"/>' for i, x in enumerate(range(x0, x1 + 1, 92)))
    track = f'<line class="draw" x1="{x0}" y1="{ty}" x2="{x1}" y2="{ty}" stroke="{LINE}" stroke-width="1.5"/>{ticks}'
    stations = []
    if n:
        span = x1 - x0 - 180  # keep the slug labels inside the panel
        for i, p in enumerate(projects):
            x = x0 + 90 + (span * i / (n - 1) if n > 1 else span / 2)
            stations.append(lamp(x, ty, STATUS.get(str(p.get("status")), STATUS["active"])[1], 1.2 + i * 0.15))
            stations.append(f'<text class="mono in" style="animation-delay:{1.3 + i * 0.15:.2f}s" x="{x:.1f}" y="{ty + 26}" '
                            f'text-anchor="middle" font-size="11" fill="{MUTED}">{escape(p["slug"][:22])}</text>')
    count = f"{n} public repositor{'y' if n == 1 else 'ies'}"
    # one small light runs along the track, slowly, like a train on a signal-box panel
    runner = (f'<circle class="run" r="2.5" fill="{ACCENT}" opacity="0">'
              f'<animateMotion dur="9s" begin="1.6s" repeatCount="indefinite" path="M{x0},{ty} L{x1},{ty}"/>'
              f'<animate attributeName="opacity" dur="9s" begin="1.6s" repeatCount="indefinite" '
              f'values="0;.9;.9;0" keyTimes="0;.08;.9;1"/></circle>')
    body = f"""  <text class="mono in" x="40" y="56" font-size="13" fill="{MUTED}">github.com/{USER}</text>
  <g class="in" style="animation-delay:.08s">{lamp(W - 40 - len(count) * 7.8 - 18, 51.5, GOOD if n else None, 1.0)}</g>
  <text class="mono in" style="animation-delay:.08s" x="{W - 40}" y="56" text-anchor="end" font-size="13" fill="{TEXT2}">{count}</text>
  <text class="in" style="animation-delay:.15s" x="38" y="118" font-size="48" font-weight="500" fill="{TEXT}">{USER}</text>
  <text class="in" style="animation-delay:.3s" x="40" y="152" font-size="18" fill="{TEXT2}">Don't play. Manage your games.</text>
  {track}
  {''.join(stations)}
  {runner}"""
    return frame(W, H, body, f"{USER} – {count}")


# --------------------------------------------------------------------------- cards
def card_svg(p: dict, index: int) -> str:
    W, H = 440, 210
    d = 0.1 * index
    label, colour = STATUS.get(str(p.get("status", "active")), STATUS["active"])
    rows = [f'<g class="in" style="animation-delay:{d:.2f}s">{lamp(30, 40, colour, d + 0.5)}</g>',
            f'<text class="in" style="animation-delay:{d:.2f}s" x="48" y="46" font-size="18" font-weight="500" fill="{TEXT}">'
            f'{escape(wrap(p.get("name", ""), 28, 1)[0])}</text>',
            f'<text class="mono in" style="animation-delay:{d:.2f}s" x="{W - 24}" y="45" text-anchor="end" font-size="11" fill="{MUTED}">{label}</text>']
    for i, line in enumerate(wrap(p.get("tagline", ""), 58, 2)):
        rows.append(f'<text class="in" style="animation-delay:{d + 0.08:.2f}s" x="24" y="{80 + i * 20}" font-size="14" fill="{TEXT2}">{escape(line)}</text>')
    for i, h in enumerate([h for h in (p.get("highlights") or []) if str(h).strip()][:3]):
        y = 126 + i * 18
        rows.append(f'<g class="in" style="animation-delay:{d + 0.14 + i * 0.05:.2f}s">'
                    f'<line x1="24" y1="{y - 4}" x2="32" y2="{y - 4}" stroke="{FAINT}"/>'
                    f'<text x="40" y="{y}" font-size="12.5" fill="{MUTED}">{escape(wrap(h, 60, 1)[0])}</text></g>')
    meta = [x for x in (p.get("language"), f"★ {p.get('stars', 0)}", f"updated {ago(p.get('pushed'))}" if p.get("pushed") else "") if x]
    rows.append(f'<line x1="24" y1="{H - 38}" x2="{W - 24}" y2="{H - 38}" stroke="{TEXT}" stroke-opacity=".08"/>')
    rows.append(f'<text class="mono in" style="animation-delay:{d + 0.25:.2f}s" x="24" y="{H - 16}" font-size="11.5" fill="{MUTED}">{escape(" · ".join(meta))}</text>')
    if p.get("release"):
        rows.append(f'<text class="mono in" style="animation-delay:{d + 0.25:.2f}s" x="{W - 24}" y="{H - 16}" text-anchor="end" font-size="11.5" fill="{ACCENT}">{escape(p["release"])}</text>')
    return frame(W, H, "  " + "\n  ".join(rows), p.get("name", ""))


def empty_svg() -> str:
    W, H = 1000, 132
    body = f"""  <g class="in">{lamp(44, 52, None)}</g>
  <text class="in" x="64" y="58" font-size="16" fill="{TEXT}">No public repositories yet</text>
  <text class="in" style="animation-delay:.1s" x="64" y="84" font-size="14" fill="{MUTED}">This board fills itself as soon as the first repository goes public.</text>
  <line class="in" style="animation-delay:.2s" x1="40" y1="108" x2="{W - 40}" y2="108" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="4 6"/>"""
    return frame(W, H, body, "No public repositories yet")


# --------------------------------------------------------------------------- main
def main() -> None:
    cfg = yaml.safe_load((ROOT / "projects" / "config.yml").read_text(encoding="utf-8")) or {}
    try:
        projects = public_projects()
    except Exception as e:  # network trouble must never break the profile – keep the last build
        print("GitHub API unavailable, nothing changed:", e)
        return
    projects.sort(key=lambda p: (p.get("order", 99), p.get("name", "")))

    CARDS.mkdir(parents=True, exist_ok=True)
    keep = {p["slug"] for p in projects} | ({"_empty"} if not projects else set())
    for old in CARDS.glob("*.svg"):
        if old.stem not in keep:
            old.unlink()
    (ASSETS / "hero.svg").write_text(hero_svg(projects), encoding="utf-8", newline="\n")

    parts = []
    if not projects:
        (CARDS / "_empty.svg").write_text(empty_svg(), encoding="utf-8", newline="\n")
        parts.append('<img src="./assets/cards/_empty.svg" width="100%" alt="No public repositories yet" />\n')
    index = 0
    titles = {c["id"]: c["title"] for c in cfg.get("categories", [])}
    for cat in list(titles) + sorted({p.get("category", "other") for p in projects} - set(titles)):
        items = [p for p in projects if p.get("category", "other") == cat]
        if not items:
            continue
        parts.append(f"### {titles.get(cat, cat.replace('-', ' ').capitalize())}\n")
        for i in range(0, len(items), 2):
            row = []
            for p in items[i:i + 2]:
                (CARDS / f"{p['slug']}.svg").write_text(card_svg(p, index), encoding="utf-8", newline="\n")
                index += 1
                row.append(f'<a href="{p["url"]}"><img src="./assets/cards/{p["slug"]}.svg" width="49%" alt="{escape(p.get("name", ""))}" /></a>')
            parts.append('<p>\n  ' + "\n  ".join(row) + "\n</p>\n")
    tech = []
    for p in projects:
        for t in [p.get("language"), *(p.get("tech") or [])]:
            if t and str(t).lower() not in {x.lower() for x in tech}:
                tech.append(str(t))
    if tech:
        parts.append(f"<sub>Built with {escape(' · '.join(tech))}</sub>\n")
    section = f"{START}\n" + "\n".join(parts) + f"{END}"

    text = README.read_text(encoding="utf-8")
    new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: section, text, flags=re.S)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
    print(f"public projects: {len(projects)}")


if __name__ == "__main__":
    main()
