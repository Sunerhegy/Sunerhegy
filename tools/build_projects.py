"""Builds the living parts of the profile README: header, project cards, recent activity and the contribution board.

Only real data is shown, nothing is announced in advance:
  - every public repo of the account (except forks and this profile repo) becomes a card,
    with details from its own .sunerhegy/project.yml and live data from the GitHub API
  - recent activity = releases and pushes in those public repos (hidden while there are none)
  - the contribution board is drawn from the public contribution calendar
  - projects/config.yml holds category titles and optional profile links (shown once there are any)

Every graphic is written twice, for GitHub's dark and light theme (<name>.svg and <name>-light.svg).

Run locally:  python tools/build_projects.py      (the GitHub Action runs it daily and after pushes)
"""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from html import escape, unescape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
USER = os.environ.get("PROFILE_USER", "Sunerhegy")
ASSETS = ROOT / "assets"
CARDS = ASSETS / "cards"
README = ROOT / "README.md"
MARK = {k: (f"<!-- {k}:START -->", f"<!-- {k}:END -->") for k in ("LINKS", "PROJECTS", "ACTIVITY")}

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
def fetch(url: str, accept: str = "application/vnd.github+json") -> bytes | None:
    req = urllib.request.Request(url, headers={"Accept": accept, "User-Agent": "profile-builder"})
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com"):
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def api(path: str):
    raw = fetch(f"https://api.github.com{path}")
    return json.loads(raw.decode()) if raw else None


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


def contributions() -> list[dict] | None:
    """Public contribution calendar: [{date, level, count, row, col}], or None if GitHub is unreachable."""
    raw = fetch(f"https://github.com/users/{USER}/contributions", accept="text/html")
    if not raw:
        return None
    html = raw.decode("utf-8", "replace")
    counts = {}
    for m in re.finditer(r'<tool-tip[^>]*\bfor="(contribution-day-component-\d+-\d+)"[^>]*>([^<]*)</tool-tip>', html):
        n = re.match(r"\s*([\d,]+) contributions?", unescape(m.group(2)))
        counts[m.group(1)] = int(n.group(1).replace(",", "")) if n else 0
    days = []
    for m in re.finditer(r'<td[^>]*\bdata-date="([\d-]+)"[^>]*>', html):
        tag = m.group(0)
        cid = re.search(r'\bid="(contribution-day-component-(\d+)-(\d+))"', tag)
        lvl = re.search(r'\bdata-level="(\d)"', tag)
        if cid and lvl:
            days.append({"date": m.group(1), "level": int(lvl.group(1)), "count": counts.get(cid.group(1), 0),
                         "row": int(cid.group(2)), "col": int(cid.group(3))})
    return days or None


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


def lamp(c: dict, cx: float, cy: float, colour: str | None, delay: float = 0.0, r: float = 4.5) -> str:
    """Signal lamp: housing plus lit or unlit glass."""
    housing = (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 2.5:.1f}" fill="{c["housing"]}" '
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
    W, H = 1000, 250
    n = len(projects)
    x0, x1, ty = 40, W - 40, 210
    ticks = "".join(f'<line class="in" style="animation-delay:{0.25 + i * 0.05:.2f}s" x1="{x}" y1="{ty - 4}" x2="{x}" y2="{ty + 4}" '
                    f'stroke="{c["line"]}" stroke-width="1.5"/>' for i, x in enumerate(range(x0, x1 + 1, 92)))
    track = f'<line class="draw" x1="{x0}" y1="{ty}" x2="{x1}" y2="{ty}" stroke="{c["line"]}" stroke-width="1.5"/>{ticks}'
    stations = []
    if n:
        span = x1 - x0 - 180  # keep the slug labels inside the panel
        for i, p in enumerate(projects):
            x = x0 + 90 + (span * i / (n - 1) if n > 1 else span / 2)
            stations.append(lamp(c, x, ty, c[STATUS.get(str(p.get("status")), "good")], 1.2 + i * 0.15))
            stations.append(f'<text class="mono in" style="animation-delay:{1.3 + i * 0.15:.2f}s" x="{x:.1f}" y="{ty + 24}" '
                            f'text-anchor="middle" font-size="11" fill="{c["muted"]}">{escape(p["slug"][:22])}</text>')
    count = f"{n} public repositor{'y' if n == 1 else 'ies'}"
    # one small light runs along the track, slowly, like a train on a signal-box panel
    runner = (f'<circle class="run" r="2.5" fill="{c["accent"]}" opacity="0">'
              f'<animateMotion dur="9s" begin="1.6s" repeatCount="indefinite" path="M{x0},{ty} L{x1},{ty}"/>'
              f'<animate attributeName="opacity" dur="9s" begin="1.6s" repeatCount="indefinite" '
              f'values="0;.9;.9;0" keyTimes="0;.08;.9;1"/></circle>')
    body = f"""  <text class="mono in" x="40" y="56" font-size="13" fill="{c['muted']}">github.com/{USER}</text>
  <g class="in" style="animation-delay:.08s">{lamp(c, W - 40 - len(count) * 7.8 - 18, 51.5, c['good'] if n else None, 1.0)}</g>
  <text class="mono in" style="animation-delay:.08s" x="{W - 40}" y="56" text-anchor="end" font-size="13" fill="{c['text2']}">{count}</text>
  <text class="in" style="animation-delay:.15s" x="38" y="118" font-size="48" font-weight="500" fill="{c['text']}">{USER}</text>
  <text class="in" style="animation-delay:.3s" x="40" y="152" font-size="18" fill="{c['text2']}">Don't play. Manage your games.</text>
  <text class="mono in" style="animation-delay:.45s" x="40" y="180" font-size="13" fill="{c['accent']}">100% vibe coded</text>
  {track}
  {''.join(stations)}
  {runner}"""
    return frame(c, W, H, body, f"{USER} – {count} – 100% vibe coded")


# --------------------------------------------------------------------------- cards
def card_svg(c: dict, p: dict, index: int) -> str:
    W, H = 440, 210
    d = 0.1 * index
    status = str(p.get("status", "active"))
    rows = [f'<g class="in" style="animation-delay:{d:.2f}s">{lamp(c, 30, 40, c[STATUS.get(status, "good")], d + 0.5)}</g>',
            f'<text class="in" style="animation-delay:{d:.2f}s" x="48" y="46" font-size="18" font-weight="500" fill="{c["text"]}">'
            f'{escape(wrap(p.get("name", ""), 28, 1)[0])}</text>',
            f'<text class="mono in" style="animation-delay:{d:.2f}s" x="{W - 24}" y="45" text-anchor="end" font-size="11" fill="{c["muted"]}">{escape(status)}</text>']
    for i, line in enumerate(wrap(p.get("tagline", ""), 58, 2)):
        rows.append(f'<text class="in" style="animation-delay:{d + 0.08:.2f}s" x="24" y="{80 + i * 20}" font-size="14" fill="{c["text2"]}">{escape(line)}</text>')
    for i, h in enumerate([h for h in (p.get("highlights") or []) if str(h).strip()][:3]):
        y = 126 + i * 18
        rows.append(f'<g class="in" style="animation-delay:{d + 0.14 + i * 0.05:.2f}s">'
                    f'<line x1="24" y1="{y - 4}" x2="32" y2="{y - 4}" stroke="{c["faint"]}"/>'
                    f'<text x="40" y="{y}" font-size="12.5" fill="{c["muted"]}">{escape(wrap(h, 60, 1)[0])}</text></g>')
    meta = [x for x in (p.get("language"), f"★ {p.get('stars', 0)}", f"updated {ago(p.get('pushed'))}" if p.get("pushed") else "") if x]
    rows.append(f'<line x1="24" y1="{H - 38}" x2="{W - 24}" y2="{H - 38}" stroke="{c["edge"]}" stroke-opacity="{c["edge_op"]}"/>')
    rows.append(f'<text class="mono in" style="animation-delay:{d + 0.25:.2f}s" x="24" y="{H - 16}" font-size="11.5" fill="{c["muted"]}">{escape(" · ".join(meta))}</text>')
    if p.get("release"):
        rows.append(f'<text class="mono in" style="animation-delay:{d + 0.25:.2f}s" x="{W - 24}" y="{H - 16}" text-anchor="end" font-size="11.5" fill="{c["accent"]}">{escape(p["release"])}</text>')
    return frame(c, W, H, "  " + "\n  ".join(rows), p.get("name", ""))


def empty_svg(c: dict) -> str:
    W, H = 1000, 132
    body = f"""  <g class="in">{lamp(c, 44, 52, None)}</g>
  <text class="in" x="64" y="58" font-size="16" fill="{c['text']}">No public repositories yet</text>
  <text class="in" style="animation-delay:.1s" x="64" y="84" font-size="14" fill="{c['muted']}">This board fills itself as soon as the first repository goes public.</text>
  <line class="in" style="animation-delay:.2s" x1="40" y1="108" x2="{W - 40}" y2="108" stroke="{c['line']}" stroke-width="1.5" stroke-dasharray="4 6"/>"""
    return frame(c, W, H, body, "No public repositories yet")


# --------------------------------------------------------------------------- contribution board
def board_svg(c: dict, days: list[dict]) -> str:
    """The last year as a panel of signal lamps; they switch on week by week when the page loads."""
    W, H = 1000, 232
    cols = max(d["col"] for d in days) + 1
    step = 17
    gx = (W - (cols - 1) * step) / 2
    gy = 72
    total = sum(d["count"] for d in days)
    opac = {1: ".35", 2: ".55", 3: ".78", 4: "1"}
    cells, months, seen = [], [], set()
    for d in sorted(days, key=lambda x: (x["col"], x["row"])):
        x, y = gx + d["col"] * step, gy + d["row"] * step
        if d["level"]:
            cells.append(f'<circle class="lamp" style="animation-delay:{0.3 + d["col"] * 0.018:.3f}s" cx="{x:.1f}" cy="{y:.1f}" r="5" '
                         f'fill="{c["accent"]}" fill-opacity="{opac.get(d["level"], "1")}"><title>{d["count"]} on {d["date"]}</title></circle>')
        else:
            cells.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{c["unlit"]}"/>')
        mon = d["date"][:7]
        if d["row"] == 0 and int(d["date"][8:]) <= 7 and mon not in seen:
            seen.add(mon)
            label = date.fromisoformat(d["date"]).strftime("%b")
            months.append(f'<text class="mono" x="{x - 5:.1f}" y="{gy + 6 * step + 26}" font-size="11" fill="{c["muted"]}">{label}</text>')
    # current streak: consecutive days with contributions up to today (or yesterday)
    active = {d["date"] for d in days if d["count"] > 0}
    day, streak = date.today(), 0
    if day.isoformat() not in active:
        day -= timedelta(days=1)
    while day.isoformat() in active:
        streak += 1
        day -= timedelta(days=1)
    right = f"current streak {streak} day{'s' if streak != 1 else ''}"
    body = f"""  <text class="mono in" x="40" y="44" font-size="13" fill="{c['muted']}">contributions · last 12 months</text>
  <text class="mono in" x="{W - 40}" y="44" text-anchor="end" font-size="13" fill="{c['text2']}">{total:,} contributions · {right}</text>
  {''.join(cells)}
  {''.join(months)}"""
    return frame(c, W, H, body, f"{total} contributions in the last 12 months")


# --------------------------------------------------------------------------- README
def picture(name: str, alt: str, width: str = "100%") -> str:
    return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="./assets/{name}.svg" />\n'
            f'  <img src="./assets/{name}-light.svg" alt="{escape(alt)}" width="{width}" />\n</picture>')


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

    # cards: remove stale files, write the current ones
    keep = {p["slug"] for p in projects} | ({"_empty"} if not projects else set())
    for old in CARDS.glob("*.svg"):
        if old.stem.removesuffix("-light") not in keep:
            old.unlink()
    write_both("hero", lambda c: hero_svg(c, projects))

    parts = []
    if not projects:
        write_both("cards/_empty", empty_svg)
        parts.append(picture("cards/_empty", "No public repositories yet") + "\n")
    index = 0
    titles = {k["id"]: k["title"] for k in cfg.get("categories", [])}
    for cat in list(titles) + sorted({p.get("category", "other") for p in projects} - set(titles)):
        items = [p for p in projects if p.get("category", "other") == cat]
        if not items:
            continue
        parts.append(f"### {titles.get(cat, cat.replace('-', ' ').capitalize())}\n")
        for i in range(0, len(items), 2):
            row = []
            for p in items[i:i + 2]:
                write_both(f"cards/{p['slug']}", lambda c, p=p, idx=index: card_svg(c, p, idx))
                index += 1
                row.append(f'<a href="{p["url"]}">' + picture(f"cards/{p['slug']}", p.get("name", ""), "49%") + "</a>")
            parts.append("\n".join(row) + "\n")
    tech = []
    for p in projects:
        for t in [p.get("language"), *(p.get("tech") or [])]:
            if t and str(t).lower() not in {x.lower() for x in tech}:
                tech.append(str(t))
    if tech:
        parts.append(f"<sub>Built with {escape(' · '.join(tech))}</sub>\n")

    links = [l for l in (cfg.get("links") or []) if l.get("url") and l.get("label")]
    link_block = ('<p align="center"><samp>\n  ' + " ·\n  ".join(f'<a href="{escape(l["url"])}">{escape(l["label"])}</a>' for l in links)
                  + "\n</samp></p>\n") if links else ""
    act_block = ("## Recent activity\n\n" + "\n".join(f"- {line} <sub>{day}</sub>" for day, line in activity) + "\n") if activity else ""

    try:
        days = contributions()
    except Exception as e:
        print("contribution calendar unavailable, board kept:", e)
        days = None
    if days:
        write_both("board", lambda c: board_svg(c, days))

    text = README.read_text(encoding="utf-8")
    new = replace_block(text, "PROJECTS", "\n".join(parts))
    new = replace_block(new, "LINKS", link_block)
    new = replace_block(new, "ACTIVITY", act_block)
    if new != text:
        README.write_text(new, encoding="utf-8", newline="\n")
    print(f"public projects: {len(projects)} · activity: {len(activity)} · board days: {len(days or [])}")


if __name__ == "__main__":
    main()
